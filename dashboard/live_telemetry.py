"""
==============================================================================
Visualizador de Telemetría en Tiempo Real para SWARM_BOT
Soporta visualización enriquecida con 'rich' o fallback a consola estándar.
Incluye Quórum BFT (Byzantine Fault Tolerance) y Validador Adversario.
==============================================================================
"""

from typing import Dict, Any, Optional

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.text import Text
    HAS_RICH = True
except ImportError:
    HAS_RICH = False


class SwarmTelemetryDisplay:
    def __init__(self):
        self.console = Console() if HAS_RICH else None

    def render_cycle(
        self,
        cycle_count: int,
        hardware_stats: Dict[str, Any],
        swarm_stats: Dict[str, Any],
        grok_verdict: Optional[Any],
        trade_result: Optional[Dict[str, Any]],
        risk_stats: Dict[str, Any]
    ):
        """Renderiza el estado completo del ciclo del enjambre en la terminal."""
        if HAS_RICH and self.console:
            try:
                self._render_rich(cycle_count, hardware_stats, swarm_stats, grok_verdict, trade_result, risk_stats)
            except Exception:
                self._render_plain(cycle_count, hardware_stats, swarm_stats, grok_verdict, trade_result, risk_stats)
        else:
            self._render_plain(cycle_count, hardware_stats, swarm_stats, grok_verdict, trade_result, risk_stats)

    def _render_rich(
        self,
        cycle: int,
        hw: Dict[str, Any],
        swarm: Dict[str, Any],
        verdict: Optional[Any],
        trade: Optional[Dict[str, Any]],
        risk: Dict[str, Any]
    ):
        table = Table(
            title=f"👑 THE HIVE QUEEN // SWARM_BOT • Ciclo #{cycle} • 300 Sensory Bees • CLOB Engine",
            show_header=True,
            header_style="bold gold1"
        )
        table.add_column("Módulo / Fase", style="cyan", width=24)
        table.add_column("Telemetría / Juicio Cuantitativo", style="white")

        # 1. Hardware (OPi 5)
        temp = hw.get("temperature_celsius", 0)
        temp_color = "red" if temp >= 70 else "yellow" if temp >= 60 else "green"
        table.add_row(
            "Hardware (RK3588S)",
            f"Temp: [{temp_color}]{temp}°C[/] | CPU: {hw.get('cpu_percent')}% | RAM: {hw.get('ram_used_mb')} MB | Concurrencia: {hw.get('recommended_concurrency')}"
        )

        # 2. Capa 1: Sensory Swarm
        breakdown = ", ".join(f"{k}: {v}" for k, v in swarm.get("cluster_breakdown", {}).items())
        table.add_row(
            "Fase 1: Ingest (300 Ag)",
            f"Filtro Noise Gate: [bold green]{swarm.get('signals_passed')}[/] pasaron | Latencia: {swarm.get('elapsed_ms')} ms\nClusters: {breakdown or 'Sin anomalías'}"
        )

        # 3. Capa 2: Decisión Cognitiva & Quórum BFT
        if verdict:
            v_color = "green" if verdict.action == "BUY" else "red" if verdict.action == "SELL" else "yellow"
            stage = getattr(verdict, "pipeline_stage", "INFERENCE")
            stage_badge = f"[bold white on blue] {stage} [/]" if "PHASE" in stage else f"[bold white on red] {stage} [/]"

            # Datos BFT
            bft = getattr(verdict, "bft_quorum", {})
            bft_str = ""
            if bft:
                bft_ok = bft.get("quorum_reached", False)
                bft_color = "green" if bft_ok else "red"
                bft_str = (
                    f"\n[bold yellow]⚡ BFT Quórum:[/] [{bft_color}]{bft.get('agreement_ratio', 0)*100:.0f}% Consenso "
                    f"({len(bft.get('agreeing', []))}/{bft.get('active_clusters', 0)} clusters)[/] "
                    f"| Tensión: {bft.get('tension_score', 0)*100:.0f}%"
                )

            # Datos Devil's Advocate
            adv = getattr(verdict, "adversarial_audit", {})
            adv_str = ""
            if adv:
                adv_ok = adv.get("passed", False)
                adv_color = "green" if adv_ok else "red"
                adv_str = f"\n[bold magenta]👁️ Devil's Advocate:[/] [{adv_color}]{'APROBADO' if adv_ok else 'VETO'} ({adv.get('challenger', 'N/A')})[/]"

            syn_note = f"\n[bold cyan]🔗 Sinergia Cruzada:[/] {', '.join(verdict.synergy_clusters)}" if getattr(verdict, "synergy_clusters", None) else ""

            table.add_row(
                "Fase 2-5: Reasoning Loop",
                f"{stage_badge} Acción: [{v_color} bold]{verdict.action}[/] ({verdict.target_market})\n"
                f"Confianza: {int(verdict.confidence * 100)}% | Bias: {verdict.suggested_bias:+.2f}\n"
                f"Razón: {verdict.rationale}{syn_note}{bft_str}{adv_str}"
            )
        else:
            table.add_row("Fase 2-5: Reasoning Loop", "[dim]Sin señales suficientes sobre el umbral de ruido[/dim]")

        # 4. Capa 3: Ejecución y Riesgo
        trade_str = "[dim]Neutral / Espera (HOLD)[/dim]"
        if trade:
            st = trade.get("status")
            if st == "FILLED_SIMULATED":
                trade_str = f"[bold green]{trade.get('side')} {trade.get('shares')} shares[/] @ ${trade.get('price'):.3f} (Mid: ${trade.get('mid_price'):.3f} | Total: ${trade.get('total_usdc')} USDC)"
            elif st == "REJECTED_BY_GATE":
                trade_str = f"[bold red]RUNE Gate Veto:[/] {trade.get('reason')}"
            elif st == "REJECTED_BY_RISK":
                trade_str = f"[bold red]Rechazado por Riesgo:[/] {trade.get('reason')}"

        cb_status = "[bold red]ACTIVADO[/]" if risk.get("circuit_breaker") else "[bold green]OK[/]"
        table.add_row(
            "Capa 3: Execution & Gate",
            f"Ejecución: {trade_str}\nPnL Día: {risk.get('daily_pnl', 0.0):+.2f} USDC | Circuit Breaker: {cb_status} | Exp: ${risk.get('exposure', 0.0):.2f}"
        )

        self.console.print("\n")
        self.console.print(table)

    def _render_plain(
        self,
        cycle: int,
        hw: Dict[str, Any],
        swarm: Dict[str, Any],
        verdict: Optional[Any],
        trade: Optional[Dict[str, Any]],
        risk: Dict[str, Any]
    ):
        print(f"\n========================================================")
        print(f"--- SWARM_BOT | Ciclo #{cycle} ---")
        print(f"Hardware OPi5: Temp={hw.get('temperature_celsius')}C, CPU={hw.get('cpu_percent')}%, RAM={hw.get('ram_used_mb')}MB")
        print(f"Capa 1 Ingest: 300 Agentes -> {swarm.get('signals_passed')} activas en {swarm.get('elapsed_ms')}ms")
        if verdict:
            print(f"Capa 2 Loop  : {verdict.pipeline_stage} -> {verdict.action} [{verdict.target_market}] (Conf: {verdict.confidence})")
            print(f"               Razón: {verdict.rationale}")
        if trade:
            print(f"Capa 3 Exec  : Status={trade.get('status')}")
        print(f"Riesgo       : PnL Diario={risk.get('daily_pnl'):+.2f} USDC | CircuitBreaker={risk.get('circuit_breaker')}")
        print(f"========================================================")
