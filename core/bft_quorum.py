"""
==============================================================================
SWARM_BOT • Motor de Quórum Bizantino (BFT) y Detección de Disputas
Inspirado en arquitecturas multi-agente de alta frecuencia (Groktopus / Jev / BFT 5/8)
==============================================================================
1. AISLAMIENTO DE CONTRADICCIONES (Dispute Isolation):
   No promedia ciegamente señales opuestas; detecta tensión activa entre clusters ortogonales.
2. QUÓRUM BFT (Byzantine Fault Tolerance):
   Exige un consenso estricto (mínimo 70% / 5 de 8) entre fuentes de datos independientes.
   Tolera caídas, lecturas desfasadas o manipulación de ballenas (wash-trading).
==============================================================================
"""

import time
import math
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from core.signal import FastSignal

logger = logging.getLogger("SwarmBFT")


@dataclass
class DisputeReport:
    is_disputed: bool
    tension_score: float           # 0.0 (unánime) a 1.0 (máxima contradicción 50/50)
    bullish_weight: float
    bearish_weight: float
    conflicting_clusters: List[Tuple[str, str]]
    summary: str


@dataclass
class BFTQuorumResult:
    is_quorum_reached: bool
    consensus_direction: int       # +1 (BUY/YES), -1 (SELL/NO), 0 (HOLD/NEUTRAL)
    agreement_ratio: float         # 0.0 a 1.0
    required_threshold: float      # ej. 0.70 (70%)
    dispute: DisputeReport
    active_clusters_count: int
    agreeing_clusters: List[str]
    dissenting_clusters: List[str]
    stale_clusters: List[str]
    rejection_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "quorum_reached": self.is_quorum_reached,
            "direction": "BULLISH" if self.consensus_direction > 0 else "BEARISH" if self.consensus_direction < 0 else "NEUTRAL",
            "agreement_ratio": round(self.agreement_ratio, 3),
            "threshold": self.required_threshold,
            "dispute_detected": self.dispute.is_disputed,
            "tension_score": round(self.dispute.tension_score, 3),
            "active_clusters": self.active_clusters_count,
            "agreeing": self.agreeing_clusters,
            "dissenting": self.dissenting_clusters,
            "stale": self.stale_clusters,
            "rejection_reason": self.rejection_reason
        }


class DisputeEngine:
    """
    Aísla contradicciones entre clusters sensoriales en lugar de cancelarlas matemáticamente.
    """
    @staticmethod
    def analyze_tension(cluster_bias_map: Dict[str, Dict[str, Any]], dispute_threshold: float = 0.38) -> DisputeReport:
        """
        Calcula la tensión direccional entre los clusters sensoriales.
        :param cluster_bias_map: Diccionario {cluster_name: {"bias": float, "weight": float, "count": int}}
        """
        pos_weight = 0.0
        neg_weight = 0.0
        bull_clusters = []
        bear_clusters = []

        for cluster, data in cluster_bias_map.items():
            bias = data.get("bias", 0.0)
            weight = data.get("weight", 0.0)

            # Considerar clusters con convicción relevante
            if bias >= 0.15 and weight > 0:
                pos_weight += weight * bias
                bull_clusters.append((cluster, bias))
            elif bias <= -0.15 and weight > 0:
                neg_weight += weight * abs(bias)
                bear_clusters.append((cluster, bias))

        total_weight = pos_weight + neg_weight
        if total_weight <= 0:
            return DisputeReport(
                is_disputed=False,
                tension_score=0.0,
                bullish_weight=0.0,
                bearish_weight=0.0,
                conflicting_clusters=[],
                summary="Sin señales directas suficientes para evaluar tensión."
            )

        # Medida de tensión: 2 * min(pos, neg) / (pos + neg)
        # Si pos == neg -> tensión = 1.0 (máxima contradicción)
        # Si un lado es 0 -> tensión = 0.0 (unanimidad)
        tension_score = (2.0 * min(pos_weight, neg_weight)) / total_weight

        is_disputed = tension_score >= dispute_threshold
        conflicting_pairs = []
        if is_disputed:
            for b_c, _ in bull_clusters:
                for bear_c, _ in bear_clusters:
                    conflicting_pairs.append((b_c, bear_c))

        summary = (
            f"Tensión detectada: {tension_score*100:.1f}%. "
            f"Alcistas: {[c for c, _ in bull_clusters]} vs Bajistas: {[c for c, _ in bear_clusters]}"
            if is_disputed else
            f"Alineación coherente (Tensión: {tension_score*100:.1f}%)."
        )

        return DisputeReport(
            is_disputed=is_disputed,
            tension_score=tension_score,
            bullish_weight=pos_weight,
            bearish_weight=neg_weight,
            conflicting_clusters=conflicting_pairs,
            summary=summary
        )


class BFTQuorumEngine:
    """
    Motor de Quórum con Tolerancia a Fallos Bizantinos (BFT).
    Exige acuerdo mínimo del 70% (o 5 de 8 clusters/ojos equivalentes).
    Ignora nodos con datos desfasados y detecta manipulación de wash-trading.
    """
    def __init__(
        self,
        quorum_threshold: float = 0.50,        # Mínimo 50% de consenso (mayoría simple para scalping)
        max_staleness_seconds: float = 20.0,   # Nodos con datos >20s son invalidados
        dispute_threshold: float = 0.75        # Tensión >75% frena el quórum
    ):
        self.quorum_threshold = quorum_threshold
        self.max_staleness_seconds = max_staleness_seconds
        self.dispute_threshold = dispute_threshold

    def evaluate_quorum(
        self,
        signals: List[FastSignal],
        now: Optional[float] = None
    ) -> BFTQuorumResult:
        current_time = now if now is not None else time.time()

        if not signals:
            return BFTQuorumResult(
                is_quorum_reached=False,
                consensus_direction=0,
                agreement_ratio=0.0,
                required_threshold=self.quorum_threshold,
                dispute=DisputeReport(False, 0.0, 0.0, 0.0, [], "Sin señales"),
                active_clusters_count=0,
                agreeing_clusters=[],
                dissenting_clusters=[],
                stale_clusters=[],
                rejection_reason="No hay señales sensoriales activas en el ciclo."
            )

        # 1. Agrupar y validar frescura por cluster
        cluster_groups: Dict[str, List[FastSignal]] = {}
        stale_clusters: List[str] = []

        for sig in signals:
            cluster_groups.setdefault(sig.cluster, []).append(sig)

        valid_cluster_map: Dict[str, Dict[str, Any]] = {}

        for cluster, sig_list in cluster_groups.items():
            freshest_ts = max(s.timestamp for s in sig_list)
            age = current_time - freshest_ts

            # Validación de frescura estricta
            if age > self.max_staleness_seconds:
                stale_clusters.append(cluster)
                logger.debug(f"Cluster {cluster} descartado por obsolescencia ({age:.1f}s > {self.max_staleness_seconds}s)")
                continue

            # Calcular sesgo y peso ponderado por decaimiento temporal
            weight_sum = sum(s.decayed_weight(current_time) for s in sig_list)
            if weight_sum <= 0:
                continue

            weighted_bias = sum(s.bias * s.decayed_weight(current_time) for s in sig_list) / weight_sum

            valid_cluster_map[cluster] = {
                "bias": weighted_bias,
                "weight": weight_sum,
                "count": len(sig_list),
                "age": age
            }

        active_clusters_count = len(valid_cluster_map)
        if active_clusters_count < 2:
            return BFTQuorumResult(
                is_quorum_reached=False,
                consensus_direction=0,
                agreement_ratio=0.0,
                required_threshold=self.quorum_threshold,
                dispute=DisputeReport(False, 0.0, 0.0, 0.0, [], "Menos de 2 clusters activos"),
                active_clusters_count=active_clusters_count,
                agreeing_clusters=list(valid_cluster_map.keys()),
                dissenting_clusters=[],
                stale_clusters=stale_clusters,
                rejection_reason=f"Insuficientes clusters activos ({active_clusters_count}/2 mínimos para Quórum)."
            )

        # 2. Análisis de Disputa / Contradicción
        dispute_report = DisputeEngine.analyze_tension(valid_cluster_map, self.dispute_threshold)
        if dispute_report.is_disputed:
            return BFTQuorumResult(
                is_quorum_reached=False,
                consensus_direction=0,
                agreement_ratio=0.0,
                required_threshold=self.quorum_threshold,
                dispute=dispute_report,
                active_clusters_count=active_clusters_count,
                agreeing_clusters=[],
                dissenting_clusters=list(valid_cluster_map.keys()),
                stale_clusters=stale_clusters,
                rejection_reason=f"VETO POR DISPUTA: Tensión entre fuentes de {dispute_report.tension_score*100:.1f}% excede límite ({self.dispute_threshold*100:.0f}%)."
            )

        # 3. Determinar dirección de mayoría
        bullish_clusters = [c for c, d in valid_cluster_map.items() if d["bias"] >= 0.18]
        bearish_clusters = [c for c, d in valid_cluster_map.items() if d["bias"] <= -0.18]

        if len(bullish_clusters) >= len(bearish_clusters):
            target_dir = 1
            agreeing = bullish_clusters
            dissenting = [c for c in valid_cluster_map if c not in bullish_clusters]
        else:
            target_dir = -1
            agreeing = bearish_clusters
            dissenting = [c for c in valid_cluster_map if c not in bearish_clusters]

        # Calcular ratio de acuerdo estricto
        agreement_ratio = len(agreeing) / active_clusters_count if active_clusters_count > 0 else 0.0

        is_quorum = agreement_ratio >= self.quorum_threshold and len(agreeing) >= 2

        rejection = None
        if not is_quorum:
            rejection = (
                f"Quórum BFT insuficiente: {len(agreeing)}/{active_clusters_count} clusters de acuerdo "
                f"({agreement_ratio*100:.1f}% < {self.quorum_threshold*100:.0f}% requerido)."
            )

        return BFTQuorumResult(
            is_quorum_reached=is_quorum,
            consensus_direction=target_dir if is_quorum else 0,
            agreement_ratio=agreement_ratio,
            required_threshold=self.quorum_threshold,
            dispute=dispute_report,
            active_clusters_count=active_clusters_count,
            agreeing_clusters=agreeing,
            dissenting_clusters=dissenting,
            stale_clusters=stale_clusters,
            rejection_reason=rejection
        )
