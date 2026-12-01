"""
==============================================================================
SWARM_BOT • Validador Adversario ("Devil's Advocate" / Contexto Cero)
Inspirado en la verificación cruzada de agentes (0xalfons / silvanrec)
==============================================================================
Regla de oro: "Una red de bots que sabe cuándo no creerle a otro bot".
Cuando el enjambre encuentra un setup con señal fuerte, este agente se inicializa
con CONTEXTO VACÍO con un único objetivo: TUMBAR LA HIPÓTESIS.

Auditorías de descarte:
1. Spread vs Edge Friction: ¿El spread de Polymarket devora la ganancia esperada?
2. Wash Trading & Book Depth: ¿Hay profundidad real o es un espejismo de volumen?
3. Slippage Vulnerability: ¿Nuestra orden alterará el precio de forma perjudicial?
4. Toxic Flow & Staleness: ¿Son datos frescos o corremos riesgo de front-running?
==============================================================================
"""

import time
import logging
from dataclasses import dataclass
from typing import Dict, Any, Optional

logger = logging.getLogger("DevilAdvocate")


@dataclass
class AdversarialAuditResult:
    passed: bool
    veto_code: Optional[str]        # ej. SPREAD_FRICTION, ILLIQUID_DEPTH, TOXIC_STALE, EXCESSIVE_SLIPPAGE
    challenger_name: str           # ej. "RUNE_RISK_AGENT", "ZEPHR_LIQUIDITY_AGENT"
    critique: str
    metrics: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "veto_code": self.veto_code,
            "challenger": self.challenger_name,
            "critique": self.critique,
            "metrics": self.metrics
        }


class AdversarialValidator:
    """
    Agente adversario con contexto cero. Trata cualquier señal entrante como sospechosa
    hasta que supere 4 pruebas cuantitativas duras e independientes.
    """
    def __init__(
        self,
        max_spread_edge_ratio: float = 0.85,   # El spread no puede superar el 85% del edge esperado (adaptado a scalping Polymarket)
        max_staleness_seconds: float = 18.0,   # Datos de mercado deben tener menos de 18 segundos
        max_book_impact_ratio: float = 0.35,   # La orden no debe superar el 35% de la liquidez L1
        min_depth_usdc: float = 100.0          # Mínimo volumen en dólares en el libro
    ):
        self.max_spread_edge_ratio = max_spread_edge_ratio
        self.max_staleness_seconds = max_staleness_seconds
        self.max_book_impact_ratio = max_book_impact_ratio
        self.min_depth_usdc = min_depth_usdc

    def cross_examine_trade(
        self,
        action: str,                   # "BUY" o "SELL"
        bias: float,                   # -1.0 a +1.0
        confidence: float,             # 0.0 a 1.0
        best_bid: float,
        best_ask: float,
        bid_vol: float,
        ask_vol: float,
        data_timestamp: float,
        order_size_usdc: float = 25.0
    ) -> AdversarialAuditResult:
        """
        Interroga la oportunidad de trading sin sesgos previos.
        """
        now = time.time()
        age = max(0.0, now - data_timestamp)
        spread = max(0.001, best_ask - best_bid)
        # Edge cuantitativo total: Alpha direccional + Captura de medio spread (Avellaneda-Stoikov)
        expected_edge = (abs(bias) * 0.15) + (spread * 0.35)

        metrics = {
            "age_seconds": round(age, 2),
            "spread": round(spread, 3),
            "expected_edge": round(expected_edge, 3),
            "spread_edge_ratio": round(spread / max(0.001, expected_edge), 2),
            "available_bid_vol": round(bid_vol, 1),
            "available_ask_vol": round(ask_vol, 1),
            "order_size": order_size_usdc
        }

        # TEST 1: Antigüedad de datos (Toxic Latency / Staleness)
        if age > self.max_staleness_seconds:
            critique = f"Datos del libro desfasados ({age:.1f}s > {self.max_staleness_seconds}s). Riesgo severo de arbitraje tóxico."
            logger.warning(f"[DEVIL'S ADVOCATE VETO] {critique}")
            return AdversarialAuditResult(
                passed=False,
                veto_code="TOXIC_STALE",
                challenger_name="ZEPHR_AUDITOR",
                critique=critique,
                metrics=metrics
            )

        # TEST 2: Fricción Spread vs Edge
        spread_ratio = spread / max(0.001, expected_edge)
        if spread_ratio > self.max_spread_edge_ratio:
            critique = (
                f"Fricción de spread destructiva: Spread (${spread:.3f}) representa el "
                f"{spread_ratio*100:.0f}% del edge (${expected_edge:.3f}). Comisiones y spread anulan el PnL."
            )
            logger.info(f"[DEVIL'S ADVOCATE VETO] {critique}")
            return AdversarialAuditResult(
                passed=False,
                veto_code="SPREAD_FRICTION",
                challenger_name="NORO_VALUATION",
                critique=critique,
                metrics=metrics
            )

        # TEST 3: Profundidad mínima de mercado (Liquidez fantasma / Wash trading)
        target_vol = ask_vol if action == "BUY" else bid_vol
        if target_vol < self.min_depth_usdc:
            critique = (
                f"Libro de órdenes excesivamente estrecho (${target_vol:.1f} < ${self.min_depth_usdc}). "
                f"Alta probabilidad de manipulación o salida bloqueada."
            )
            logger.info(f"[DEVIL'S ADVOCATE VETO] {critique}")
            return AdversarialAuditResult(
                passed=False,
                veto_code="ILLIQUID_DEPTH",
                challenger_name="OKAPI_HEDGER",
                critique=critique,
                metrics=metrics
            )

        # TEST 4: Impacto y Slippage
        impact_ratio = order_size_usdc / max(1.0, target_vol)
        if impact_ratio > self.max_book_impact_ratio:
            critique = (
                f"Orden demasiado grande para la liquidez disponible: Consumiría {impact_ratio*100:.1f}% "
                f"del nivel 1, causando slippage adverso."
            )
            logger.info(f"[DEVIL'S ADVOCATE VETO] {critique}")
            return AdversarialAuditResult(
                passed=False,
                veto_code="EXCESSIVE_SLIPPAGE",
                challenger_name="RUNE_RISK_VETO",
                critique=critique,
                metrics=metrics
            )

        # Si supera todas las pruebas:
        critique = (
            f"Setup validado adversariamente: Spread viable (${spread:.3f} vs edge ${expected_edge:.3f}), "
            f"profundidad sólida (${target_vol:.0f}), latencia fresca ({age:.2f}s)."
        )
        return AdversarialAuditResult(
            passed=True,
            veto_code=None,
            challenger_name="SWARM_CONSENSUS",
            critique=critique,
            metrics=metrics
        )
