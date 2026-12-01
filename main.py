"""
==============================================================================
SWARM_BOT - Master Entrypoint
Enjambre Sensorial de 300 Agentes + Árbitro Cognitivo Gratuito + Polymarket
==============================================================================
"""

import asyncio
import signal
import sys
import webbrowser
import logging
from typing import Optional

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from config import settings
from core.risk_manager import RiskManager
from core.hardware_monitor import HardwareMonitor
from core.polymarket_live_feed import live_feed
from layer1_sensory.swarm_orchestrator import Layer1SwarmOrchestrator
from layer2_reasoning.swarm_arbiter import CognitiveSwarmArbiter
from layer3_execution.polymarket_clob import PolymarketExecutionEngine
from dashboard.live_telemetry import SwarmTelemetryDisplay
from dashboard.server import start_dashboard_server, broadcast_telemetry
from dashboard.agentops_recorder import flight_recorder

# Configurar Logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("SWARM_MAIN")


class SwarmBotApplication:
    def __init__(self):
        self.is_running = True
        self.cycle_count = 0
        self.web_runner = None

        # 1. Monitor de Hardware (OPi 5 / PC Local)
        self.hardware_monitor = HardwareMonitor(
            thermal_path=settings.hardware.thermal_zone_path,
            temp_limit=settings.hardware.temp_limit_celsius,
            normal_concurrency=settings.hardware.semaphore_max,
            throttled_concurrency=settings.hardware.semaphore_throttled
        )

        # 2. Gestor de Riesgo Cuantitativo
        self.risk_manager = RiskManager(
            max_position_size=settings.risk.max_position_size_usdc,
            max_daily_drawdown=settings.risk.max_daily_drawdown_usdc
        )

        # 3. Capa 1: Enjambre Sensorial (300 Agentes)
        self.swarm_l1 = Layer1SwarmOrchestrator(
            concurrency_limit=settings.hardware.semaphore_max,
            noise_gate_bias=settings.risk.noise_gate_bias,
            noise_gate_conf=settings.risk.noise_gate_confidence
        )

        # 4. Capa 2: Árbitro de Decisión 100% Gratuito (Bayesiano Local / Ollama / Groq Free)
        self.arbiter_l2 = CognitiveSwarmArbiter(
            engine_type=settings.arbiter.engine_type,
            ollama_url=settings.arbiter.ollama_url,
            ollama_model=settings.arbiter.ollama_model,
            groq_api_key=settings.arbiter.groq_api_key,
            groq_model=settings.arbiter.groq_model,
            quorum_threshold=settings.arbiter.quorum_threshold,
            dispute_threshold=settings.arbiter.dispute_threshold,
            fast_scalp_mode=settings.risk.fast_scalp_mode,
            adversarial_spread_ratio=settings.arbiter.adversarial_spread_ratio
        )

        # 5. Capa 3: Motor de Ejecución en Polymarket CLOB
        self.polymarket_l3 = PolymarketExecutionEngine(
            risk_manager=self.risk_manager,
            dry_run=settings.dry_run,
            private_key=settings.polymarket.private_key,
            api_key=settings.polymarket.api_key,
            api_secret=settings.polymarket.api_secret,
            api_passphrase=settings.polymarket.api_passphrase,
            take_profit_pct=settings.risk.take_profit_pct,
            stop_loss_pct=settings.risk.stop_loss_pct,
            scalp_ttl_seconds=settings.risk.scalp_ttl_seconds,
            max_open_scalps=settings.risk.max_open_scalps,
            order_size_usdc=settings.risk.order_size_usdc
        )

        # 6. Interfaz de Telemetría por Consola
        self.display = SwarmTelemetryDisplay()

    def stop(self):
        """Detiene el ciclo de forma segura."""
        logger.info("Deteniendo el enjambre de forma ordenada...")
        self.is_running = False

    async def run(self, open_browser: bool = True):
        logger.info("Iniciando SWARM_BOT en modo: " + ("SIMULACIÓN" if settings.dry_run else "PRODUCCIÓN REAL"))
        logger.info(f"Motor cognitivo de Capa 2 activo: {settings.arbiter.engine_type.upper()} (100% GRATUITO)")

        # Iniciar WebSocket público de Polymarket para los 80 agentes de microestructura
        try:
            await live_feed.start()
        except Exception as e:
            logger.warning(f"Aviso al iniciar Polymarket Live Feed: {e}")

        # Iniciar Servidor Web del Dashboard en background
        try:
            self.web_runner = await start_dashboard_server("127.0.0.1", 8080)
            if open_browser:
                try:
                    webbrowser.open("http://127.0.0.1:8080")
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"No se pudo iniciar el servidor web del dashboard: {e}")

        while self.is_running:
            try:
                self.cycle_count += 1

                # A. Telemetría de Hardware y Regulación de Concurrencia
                hw_stats = self.hardware_monitor.get_system_metrics()
                self.swarm_l1.update_concurrency(hw_stats["recommended_concurrency"])

                # B. Capa 1: Ciclo Sensorial de 300 Agentes + Noise Gate
                swarm_results = await self.swarm_l1.run_sensory_cycle()

                # C. Capa 2: Decisión con Árbitro Cognitivo (Pipeline Cerrado de 5 Fases)
                verdict = None
                trade_result = None

                # Snapshot en vivo de microestructura para Devil's Advocate y RUNE Gate
                market_depth = live_feed.get_market_depth(0)

                # C.0 Gestión Activa de Salidas de Scalping (Take Profit / Stop Loss / TTL)
                closed_scalps = self.polymarket_l3.manage_open_scalps(market_depth=market_depth)

                active_signals = swarm_results.get("active_signals", [])
                if active_signals:
                    verdict = await self.arbiter_l2.arbitrate(active_signals, market_depth=market_depth)

                    # D. Capa 3: Ejecución de Orden con RUNE Hard Gate y Avellaneda-Stoikov
                    if verdict and verdict.action in ("BUY", "SELL"):
                        trade_result = await self.polymarket_l3.execute_verdict(verdict, market_depth=market_depth)

                # E. Estado de Riesgo
                risk_stats = {
                    "daily_pnl": self.risk_manager.daily_pnl,
                    "exposure": self.risk_manager.current_exposure,
                    "circuit_breaker": self.risk_manager.circuit_breaker_tripped
                }

                # F. AgentOps Flight Recording (Caja Negra Forense)
                graphiti_summary = self.arbiter_l2.knowledge_graph.to_summary()
                mirofish_summary = verdict.mirofish_forecast if (verdict and hasattr(verdict, "mirofish_forecast")) else {}

                flight_recorder.record_cycle(
                    cycle_number=self.cycle_count,
                    hardware_stats=hw_stats,
                    swarm_stats=swarm_results,
                    verdict=verdict,
                    trade_result=trade_result,
                    risk_stats=risk_stats,
                    graphiti_stats=graphiti_summary,
                    mirofish_result=mirofish_summary
                )

                # G. Renderizar Telemetría en Terminal
                self.display.render_cycle(
                    cycle_count=self.cycle_count,
                    hardware_stats=hw_stats,
                    swarm_stats=swarm_results,
                    grok_verdict=verdict,
                    trade_result=trade_result,
                    risk_stats=risk_stats
                )

                # H. Retransmisión WebSocket a los navegadores conectados
                ws_payload = {
                    "cycle": self.cycle_count,
                    "hardware": hw_stats,
                    "swarm": {
                        "signals_passed": swarm_results.get("signals_passed", 0),
                        "elapsed_ms": swarm_results.get("elapsed_ms", 0),
                        "cluster_breakdown": swarm_results.get("cluster_breakdown", {})
                    },
                    "graphiti": graphiti_summary,
                    "mirofish": mirofish_summary,
                    "agentops": flight_recorder.get_summary(),
                    "grok": verdict.to_dict() if verdict else {
                        "action": "PASS",
                        "confidence": 0.0,
                        "rationale": "Sin señales suficientes sobre el umbral de ruido",
                        "target_market": "POLY-SCANNER",
                        "bft_quorum": {},
                        "adversarial_audit": {},
                        "mirofish_forecast": {},
                        "graphiti_context": {},
                        "pipeline_stage": "IDLE"
                    },
                    "market_depth": {
                        "best_bid": market_depth.get("best_bid", 0.50),
                        "best_ask": market_depth.get("best_ask", 0.52),
                        "bid_vol": market_depth.get("bid_vol", 5000),
                        "ask_vol": market_depth.get("ask_vol", 5000),
                        "spread": round(market_depth.get("best_ask", 0.52) - market_depth.get("best_bid", 0.50), 3)
                    },
                    "trade": trade_result,
                    "positions": self.polymarket_l3.get_open_positions(market_depth=market_depth),
                    "risk": risk_stats
                }
                await broadcast_telemetry(ws_payload)

                # Pausa entre rondas de escaneo sensorial (Ciclo acelerado para scalping)
                cycle_delay = settings.risk.cycle_interval_seconds if settings.risk.fast_scalp_mode else 2.5
                await asyncio.sleep(cycle_delay)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error en ciclo #{self.cycle_count}: {e}", exc_info=True)
                await asyncio.sleep(3.0)

        # Cleanup Polymarket live feed y servidor web
        await live_feed.stop()
        if self.web_runner:
            await self.web_runner.cleanup()


def setup_signal_handlers(app: SwarmBotApplication):
    """Manejo de señales de apagado seguro (SIGINT, SIGTERM)."""
    def _handler(sig, frame):
        print("\n[!] Señal de parada recibida. Cerrando el enjambre...")
        app.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, _handler)
    signal.signal(signal.SIGTERM, _handler)


if __name__ == "__main__":
    bot = SwarmBotApplication()
    setup_signal_handlers(bot)
    try:
        asyncio.run(bot.run(open_browser=True))
    except KeyboardInterrupt:
        print("\nSWARM_BOT detenido por el usuario.")
