"""
Agente Sensorial individual perteneciente a un cluster temático.
Integra datos en vivo del WebSocket público de Polymarket CLOB para agentes de microestructura.
"""

import asyncio
import random
import aiohttp
from typing import Optional
from core.signal import FastSignal
from core.math_engine import QuantMathEngine
from core.polymarket_live_feed import live_feed


class SensorAgent:
    def __init__(self, agent_id: str, cluster: str, target_endpoint: str):
        self.agent_id: str = agent_id
        self.cluster: str = cluster
        self.endpoint: str = target_endpoint
        self.prev_bid: float = 0.0
        self.prev_ask: float = 0.0
        
        # Extraer índice numérico del ID para mapeo de mercado
        try:
            self.agent_index: int = int(agent_id.split('_')[-1])
        except Exception:
            self.agent_index: int = 0

    async def evaluate(self, session: Optional[aiohttp.ClientSession], semaphore: asyncio.Semaphore) -> FastSignal:
        """
        Ejecuta la lectura sensorial. Protegido por un semáforo asíncrono para limitar la concurrencia.
        Para MICROSTRUCTURE: lee deltas reales del WebSocket público de Polymarket.
        Para otros clusters: evalúa eventos y deriva sesgos probabilísticos.
        """
        async with semaphore:
            try:
                # 1. Cluster de Microestructura (Conectado a Polymarket Live Feed)
                if self.cluster == "MICROSTRUCTURE":
                    depth = live_feed.get_market_depth(self.agent_index)
                    current_bid = depth["bid_vol"]
                    current_ask = depth["ask_vol"]

                    ofi = QuantMathEngine.calculate_ofi(current_bid, current_ask, self.prev_bid, self.prev_ask)
                    self.prev_bid, self.prev_ask = current_bid, current_ask

                    # Si proviene del stream real de WebSocket, mayor confianza
                    confidence = 0.94 if depth.get("is_real_feed") else round(random.uniform(0.72, 0.91), 2)

                    market_id = f"POLY-SCALPER-MKT-{(self.agent_index % 6) + 1}"
                    return FastSignal(
                        agent_id=self.agent_id,
                        cluster=self.cluster,
                        bias=ofi,
                        confidence=confidence,
                        meta={
                            "ofi": ofi,
                            "target_market": market_id,
                            "bid_vol": current_bid,
                            "ask_vol": current_ask,
                            "live_ws": depth.get("is_real_feed", False),
                            "best_bid": depth.get("best_bid", 0.50),
                            "best_ask": depth.get("best_ask", 0.52)
                        }
                    )

                # 2. Clusters Temáticos (MACRO, WEATHER, LEGAL, NICHE, GEOPOLITICS)
                # Simulación ligera no-bloqueante (1-4 ms de I/O)
                await asyncio.sleep(random.uniform(0.001, 0.004))

                # Distribución gaussiana con sesgo direccional
                raw_bias = random.gauss(0.0, 0.24)
                bias = max(-1.0, min(1.0, raw_bias))
                confidence = round(random.uniform(0.40, 0.88), 2)

                return FastSignal(
                    agent_id=self.agent_id,
                    cluster=self.cluster,
                    bias=bias,
                    confidence=confidence,
                    meta={"endpoint": self.endpoint, "status": "active"}
                )

            except Exception as e:
                return FastSignal(
                    agent_id=self.agent_id,
                    cluster=self.cluster,
                    bias=0.0,
                    confidence=0.0,
                    meta={"error": str(e)}
                )
