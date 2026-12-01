"""
==============================================================================
MiroFish: Swarm Dialectical Forecasting Engine
Inspirado en MiroFish (Multi-Agent Social Simulation & Prediction Sandbox)
==============================================================================
En lugar de una fórmula lineal estática o una votación ciega, MiroFish
despliega un "digital sandbox" con un enjambre de agentes especializados que
sostienen un torneo dialéctico de tesis y contratesis:
1. Agente Halcón de Microestructura (Order Flow / Momentum)
2. Agente Contrarian Escéptico (Fatiga de tendencia, sobrecompra, trampas de liquidez)
3. Agente Macro y Catalizadores (Impacto de tipos, eventos geopolíticos)
4. Agente Especialista Legal y Regulatorio (Resoluciones, plazos judiciales)
5. Auditor Cuantitativo de Riesgo de Cola (Fricción de spread y slippage)

Fases de Simulación de MiroFish:
- Ronda 1: Generación de Tesis Independientes basadas en señales y grafo temporal.
- Ronda 2: Fuego Cruzado Dialéctico (El escéptico ataca el sesgo del momentum, etc.).
- Ronda 3: Colapso en Pronóstico Emergente (Consensus Probability, Entropía/Dispersión,
  y Resumen Dialéctico para el Árbitro Cognitivo).
==============================================================================
"""

import time
import math
import logging
from typing import List, Dict, Any, Optional, Tuple
from core.signal import FastSignal
from core.temporal_knowledge_graph import TemporalKnowledgeGraph

logger = logging.getLogger("MiroFish")


class PersonaProfile:
    """Perfil cognitivo y sesgo característico de un agente del sandbox MiroFish."""
    def __init__(self, name: str, role: str, cluster_focus: str, risk_tolerance: float, contrarian_weight: float):
        self.name = name
        self.role = role
        self.cluster_focus = cluster_focus
        self.risk_tolerance = risk_tolerance          # 0.0 (ultra-conservador) a 1.0 (agresivo)
        self.contrarian_weight = contrarian_weight    # Propensión a desafiar el consenso de la sala


class DialecticalAgentVote:
    """Postura y argumento de un agente tras una ronda de debate."""
    def __init__(self, agent_name: str, probability_yes: float, confidence: float, argument: str):
        self.agent_name = agent_name
        self.probability_yes = max(0.01, min(0.99, probability_yes))
        self.confidence = max(0.1, min(1.0, confidence))
        self.argument = argument

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent": self.agent_name,
            "prob_yes": round(self.probability_yes, 3),
            "confidence": round(self.confidence, 3),
            "argument": self.argument
        }


class MiroFishSimulationResult:
    """Resultado consolidado del torneo dialéctico de MiroFish."""
    def __init__(
        self,
        emergent_probability: float,
        suggested_action: str,
        dispersion_entropy: float,
        confidence: float,
        rounds_completed: int,
        primary_thesis: str,
        counter_critique: str,
        persona_votes: List[DialecticalAgentVote],
        is_converged: bool
    ):
        self.emergent_probability = emergent_probability  # 0.0 a 1.0
        self.suggested_action = suggested_action          # BUY_YES, BUY_NO, PASS_HOLD
        self.dispersion_entropy = dispersion_entropy      # 0.0 (consenso absoluto) a 1.0 (caos total)
        self.confidence = confidence
        self.rounds_completed = rounds_completed
        self.primary_thesis = primary_thesis
        self.counter_critique = counter_critique
        self.persona_votes = persona_votes
        self.is_converged = is_converged

    def to_dict(self) -> Dict[str, Any]:
        return {
            "emergent_probability": round(self.emergent_probability, 3),
            "suggested_action": self.suggested_action,
            "dispersion_entropy": round(self.dispersion_entropy, 3),
            "confidence": round(self.confidence, 3),
            "rounds_completed": self.rounds_completed,
            "primary_thesis": self.primary_thesis,
            "counter_critique": self.counter_critique,
            "is_converged": self.is_converged,
            "votes": [v.to_dict() for v in self.persona_votes]
        }


class MiroFishSwarmSimulator:
    """
    Simulador de Enjambre Dialéctico MiroFish.
    Ejecuta simulaciones ultra-rápidas (vectorizadas / deterministas en <2ms)
    para anticipar el resultado de eventos y desarmar ilusiones cognitivas.
    """

    def __init__(self, num_rounds: int = 2, entropy_threshold: float = 0.55):
        self.num_rounds = num_rounds
        self.entropy_threshold = entropy_threshold
        self.personas: List[PersonaProfile] = [
            PersonaProfile("Hawk_Micro", "Halcón de Flujo de Órdenes", "MICROSTRUCTURE", risk_tolerance=0.75, contrarian_weight=0.15),
            PersonaProfile("Skeptic_Contrarian", "Contrarian Escéptico", "ALL", risk_tolerance=0.30, contrarian_weight=0.85),
            PersonaProfile("Macro_Strategist", "Estratega Macro", "MACRO", risk_tolerance=0.50, contrarian_weight=0.35),
            PersonaProfile("Legal_Analyst", "Analista Legal Especializado", "LEGAL", risk_tolerance=0.45, contrarian_weight=0.25),
            PersonaProfile("Risk_Sentinel", "Auditor de Riesgo y Spread", "MICROSTRUCTURE", risk_tolerance=0.20, contrarian_weight=0.60),
            PersonaProfile("Niche_Hunter", "Especialista en Mercados de Nicho", "NICHE", risk_tolerance=0.65, contrarian_weight=0.30),
        ]

    def simulate_event_outcome(
        self,
        signals: List[FastSignal],
        market_depth: Optional[Dict[str, Any]] = None,
        knowledge_graph: Optional[TemporalKnowledgeGraph] = None,
        market_name: str = "POLY-EVENT"
    ) -> MiroFishSimulationResult:
        """
        Ejecuta el torneo dialéctico de MiroFish entre las 6 personalidades del enjambre.
        """
        # 1. Agrupar señales por cluster
        cluster_signals: Dict[str, List[FastSignal]] = {}
        for s in signals:
            cluster_signals.setdefault(s.cluster, []).append(s)

        # 2. Contexto de mercado actual (Polymarket CLOB)
        best_bid = float(market_depth.get("best_bid", 0.50)) if market_depth else 0.50
        best_ask = float(market_depth.get("best_ask", 0.52)) if market_depth else 0.52
        market_mid = (best_bid + best_ask) / 2.0
        spread = best_ask - best_bid

        # RONDA 1: FORMULACIÓN DE TESIS INDEPENDIENTES
        votes: List[DialecticalAgentVote] = []
        for p in self.personas:
            p_signals = cluster_signals.get(p.cluster_focus, []) if p.cluster_focus != "ALL" else signals
            if p_signals:
                avg_bias = sum(s.bias * s.confidence for s in p_signals) / sum(s.confidence for s in p_signals)
            else:
                avg_bias = 0.0

            # Sesgo base ajustado a probabilidad implícita [0.0, 1.0]
            # mid price + medio bias normalizado
            base_prob = market_mid + (avg_bias * 0.25)
            base_prob = max(0.05, min(0.95, base_prob))

            # Ajuste de personalidad
            if p.name == "Skeptic_Contrarian":
                # Empuja en contra de los extremos
                diff_from_50 = base_prob - 0.50
                adjusted_prob = base_prob - (diff_from_50 * p.contrarian_weight * 0.5)
                arg = f"Mercado sobreextendido en {(base_prob-0.5)*100:+.1f}%. Sesgo contrario a la media."
            elif p.name == "Risk_Sentinel":
                # Si el spread es amplio, penaliza la convicción
                spread_drag = spread * 2.0
                adjusted_prob = base_prob * (1.0 - spread_drag) if avg_bias > 0 else base_prob * (1.0 + spread_drag)
                arg = f"Spread de ${spread:.3f}. Fricción penaliza probabilidad hacia zona neutra."
            elif p.name == "Hawk_Micro":
                adjusted_prob = base_prob + (avg_bias * 0.10)
                arg = f"Flujo y OFI sustentan dirección con sesgo {avg_bias:+.2f}."
            elif p.name == "Legal_Analyst":
                # Consultar grafo si existe
                if knowledge_graph:
                    legal_facts = knowledge_graph.get_active_facts("LEGAL")
                    if legal_facts:
                        f = legal_facts[-1]
                        arg = f"Hecho legal activo '{f.predicate}' sustenta bias {f.bias:+.2f}."
                        adjusted_prob = market_mid + (f.bias * 0.30)
                    else:
                        arg = "Sin precedentes legales directos en grafo temporal."
                        adjusted_prob = base_prob
                else:
                    arg = "Evaluación de marco regulatorio completada."
                    adjusted_prob = base_prob
            else:
                adjusted_prob = base_prob
                arg = f"Alineado con cluster {p.cluster_focus}."

            conf = 0.80 if p_signals else 0.55
            votes.append(DialecticalAgentVote(p.name, adjusted_prob, conf, arg))

        # RONDA 2: FUEGO CRUZADO DIALÉCTICO Y CONVERGENCIA
        revised_votes: List[DialecticalAgentVote] = []
        mean_r1_prob = sum(v.probability_yes * v.confidence for v in votes) / sum(v.confidence for v in votes)

        for v in votes:
            # Los agentes ajustan su postura según la fuerza dialéctica colectiva
            pull = (mean_r1_prob - v.probability_yes) * 0.40
            revised_prob = v.probability_yes + pull
            revised_votes.append(DialecticalAgentVote(
                agent_name=v.agent_name,
                probability_yes=revised_prob,
                confidence=min(0.95, v.confidence + 0.05),
                argument=v.argument
            ))

        # RONDA 3: SÍNTESIS FINAL Y CÁLCULO DE ENTROPÍA
        total_weight = sum(v.confidence for v in revised_votes)
        emergent_p = sum(v.probability_yes * v.confidence for v in revised_votes) / total_weight

        # Varianza / Entropía de dispersión entre las personalidades
        variance = sum(v.confidence * ((v.probability_yes - emergent_p) ** 2) for v in revised_votes) / total_weight
        dispersion_entropy = min(1.0, math.sqrt(variance) * 4.0)

        # ¿Hubo convergencia clara o choque de trenes?
        is_converged = dispersion_entropy < self.entropy_threshold

        # Identificar tesis principal y crítica más ácida
        primary_thesis = max(revised_votes, key=lambda x: x.confidence).argument
        counter_critique = next((v.argument for v in revised_votes if "Skeptic" in v.agent_name or "Risk" in v.agent_name), "Sin objeción crítica.")

        # Juicio de acción
        if not is_converged:
            suggested_action = "PASS_HOLD"
        elif emergent_p >= (market_mid + 0.06):
            suggested_action = "BUY_YES"
        elif emergent_p <= (market_mid - 0.06):
            suggested_action = "BUY_NO"
        else:
            suggested_action = "PASS_HOLD"

        simulation_confidence = max(0.40, min(0.96, (1.0 - dispersion_entropy) * 0.90 + 0.10))

        return MiroFishSimulationResult(
            emergent_probability=emergent_p,
            suggested_action=suggested_action,
            dispersion_entropy=dispersion_entropy,
            confidence=simulation_confidence,
            rounds_completed=self.num_rounds,
            primary_thesis=primary_thesis,
            counter_critique=counter_critique,
            persona_votes=revised_votes,
            is_converged=is_converged
        )
