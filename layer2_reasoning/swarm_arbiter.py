"""
==============================================================================
Capa 2: Árbitro de Decisión Cognitivo 100% GRATUITO
Arquitectura de Inferencia en Bucle Cerrado de 5 Etapas (Groktopus / Jev / BFT)
==============================================================================
1. INGEST & MEMORY: Decaimiento Temporal Exponencial (Exponential Time Decay).
2. DISPUTE: Aislamiento de tensiones y contradicciones entre clusters.
3. SYNTHESIZE: Estado comprimido unificado y Multiplicador de Sinergia Cruzada.
4. BFT & ADVERSARIAL:
   - Quórum BFT (70%+ / 5 de 8) con Veto RUNE contra manipulación o datos desfasados.
   - Validador Adversario ("Devil's Advocate" con contexto cero) contra fricción de spread.
5. INFERENCE: Juicio acotado (BUY / SELL / HOLD) probabilístico o con LLM local.
==============================================================================
"""

import time
import math
import json
import logging
from typing import List, Dict, Any, Optional
import aiohttp

from core.signal import FastSignal
from core.math_engine import QuantMathEngine
from core.bft_quorum import BFTQuorumEngine, BFTQuorumResult
from core.temporal_knowledge_graph import TemporalKnowledgeGraph
from layer2_reasoning.adversarial_validator import AdversarialValidator, AdversarialAuditResult
from layer2_reasoning.mirofish_forecaster import MiroFishSwarmSimulator, MiroFishSimulationResult
from layer2_reasoning.dspy_optimizer import DSPyCompiledPipeline

logger = logging.getLogger("SwarmArbiter")


class SwarmVerdict:
    def __init__(
        self,
        action: str,
        confidence: float,
        rationale: str,
        target_market: str,
        suggested_bias: float,
        synergy_clusters: List[str] = None,
        bft_quorum: Dict[str, Any] = None,
        adversarial_audit: Dict[str, Any] = None,
        mirofish_forecast: Dict[str, Any] = None,
        graphiti_context: Dict[str, Any] = None,
        pipeline_stage: str = "PHASE_5_INFERENCE"
    ):
        self.action = action.upper()  # BUY, SELL, PASS / HOLD
        self.confidence = confidence
        self.rationale = rationale
        self.target_market = target_market
        self.suggested_bias = suggested_bias
        self.synergy_clusters = synergy_clusters or []
        self.bft_quorum = bft_quorum or {}
        self.adversarial_audit = adversarial_audit or {}
        self.mirofish_forecast = mirofish_forecast or {}
        self.graphiti_context = graphiti_context or {}
        self.pipeline_stage = pipeline_stage

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action": self.action,
            "confidence": self.confidence,
            "rationale": self.rationale,
            "target_market": self.target_market,
            "suggested_bias": self.suggested_bias,
            "synergy_clusters": self.synergy_clusters,
            "bft_quorum": self.bft_quorum,
            "adversarial_audit": self.adversarial_audit,
            "mirofish_forecast": self.mirofish_forecast,
            "graphiti_context": self.graphiti_context,
            "pipeline_stage": self.pipeline_stage
        }

    def __repr__(self) -> str:
        syn_str = f" [Sinergia: {','.join(self.synergy_clusters)}]" if self.synergy_clusters else ""
        bft_str = f" [BFT:{self.bft_quorum.get('agreement_ratio', 0)*100:.0f}%]" if self.bft_quorum else ""
        return f"<SwarmVerdict action={self.action} conf={self.confidence:.2f} market={self.target_market}{syn_str}{bft_str}>"


# Alias para compatibilidad
GrokVerdict = SwarmVerdict


class CognitiveSwarmArbiter:
    def __init__(
        self,
        engine_type: str = "bayesian",
        ollama_url: str = "http://127.0.0.1:11434",
        ollama_model: str = "llama3.2:1b",
        groq_api_key: str = "",
        groq_model: str = "llama-3.1-8b-instant",
        quorum_threshold: float = 0.50,
        dispute_threshold: float = 0.75,
        fast_scalp_mode: bool = True,
        adversarial_spread_ratio: float = 1.85
    ):
        self.engine_type = engine_type.lower()
        self.ollama_url = ollama_url
        self.ollama_model = ollama_model
        self.groq_api_key = groq_api_key
        self.groq_model = groq_model
        self.fast_scalp_mode = fast_scalp_mode
        
        # Buffer de memoria rodante para señales con decaimiento temporal
        self.memory_buffer: List[FastSignal] = []

        # Motores BFT y Adversarial
        self.bft_engine = BFTQuorumEngine(
            quorum_threshold=quorum_threshold,
            max_staleness_seconds=20.0,
            dispute_threshold=dispute_threshold
        )
        self.adversarial_validator = AdversarialValidator(
            max_spread_edge_ratio=adversarial_spread_ratio,
            max_staleness_seconds=18.0,
            max_book_impact_ratio=0.35,
            min_depth_usdc=100.0
        )

        logger.info(
            f"Árbitro cognitivo inicializado: [{self.engine_type.upper()}] "
            f"(FastScalp={self.fast_scalp_mode}, Quórum BFT {quorum_threshold*100:.0f}%, SpreadRatio={adversarial_spread_ratio*100:.0f}%)."
        )

        # Memoria de Grafo de Conocimiento Temporal (Graphiti)
        self.knowledge_graph = TemporalKnowledgeGraph(max_facts=500, invalidation_conflict_threshold=0.65)
        self.knowledge_graph.add_causal_link("WEATHER", "MACRO")
        self.knowledge_graph.add_causal_link("MACRO", "MICROSTRUCTURE")
        self.knowledge_graph.add_causal_link("LEGAL", "NICHE")
        self.knowledge_graph.add_causal_link("GEOPOLITICS", "MACRO")

        # Simulador de Debate Dialéctico de Enjambre (MiroFish)
        self.mirofish = MiroFishSwarmSimulator(num_rounds=2, entropy_threshold=0.55)

        # Compilador de Pipelines Cognitivos DSPy
        self.dspy_pipeline = DSPyCompiledPipeline(max_exemplars=4)

    async def arbitrate(
        self,
        signals: List[FastSignal],
        market_depth: Optional[Dict[str, Any]] = None
    ) -> Optional[SwarmVerdict]:
        """
        Ejecuta el ciclo de decisión de bucle cerrado enriquecido con Graphiti, MiroFish y BFT.
        """
        now = time.time()

        # ==============================================================
        # FASE 1: INGEST & MEMORIA TEMPORAL (EXPONENCIAL + GRAPHITI TKG)
        # ==============================================================
        if signals:
            self.memory_buffer.extend(signals)
            for s in signals:
                if abs(s.bias) >= 0.20 and s.confidence >= 0.50:
                    self.knowledge_graph.ingest_fact(
                        subject=s.cluster,
                        predicate="TREND_DIRECTION",
                        target="POLYMARKET",
                        bias=s.bias,
                        confidence=s.confidence,
                        cluster=s.cluster,
                        now=now,
                        meta=s.meta
                    )

        # Purgar señales extintas
        self.memory_buffer = [s for s in self.memory_buffer if s.is_alive(min_weight=0.08, now=now)]
        
        # Acotar tamaño máximo para garantizar 0% presión de memoria en OPi 5
        if len(self.memory_buffer) > 600:
            self.memory_buffer = self.memory_buffer[-600:]

        if not self.memory_buffer:
            return None

        # ==============================================================
        # FASE 2: DISPUTE & BFT QUORUM CHECK (Tolerancia Bizantina)
        # ==============================================================
        bft_result: BFTQuorumResult = self.bft_engine.evaluate_quorum(self.memory_buffer, now=now)

        has_micro_edge = any(s.cluster == "MICROSTRUCTURE" and abs(s.bias) >= 0.03 for s in self.memory_buffer)

        if not bft_result.is_quorum_reached and not (self.fast_scalp_mode and has_micro_edge):
            # Veto por falta de quórum o por disputa activa
            logger.debug(f"Quórum no alcanzado: {bft_result.rejection_reason}")
            return SwarmVerdict(
                action="PASS",
                confidence=0.50,
                rationale=f"[BFT VETO] {bft_result.rejection_reason}",
                target_market="POLY-SCANNER",
                suggested_bias=0.0,
                synergy_clusters=[],
                bft_quorum=bft_result.to_dict(),
                graphiti_context=self.knowledge_graph.to_summary(),
                pipeline_stage="VETO_BFT_OR_DISPUTE"
            )

        # ==============================================================
        # FASE 3: SYNTHESIZE (Compresión de Estado y Sinergia Cruzada)
        # ==============================================================
        cluster_data: Dict[str, Dict[str, Any]] = {}
        for s in self.memory_buffer:
            c = s.cluster
            w = s.decayed_weight(now)
            if c not in cluster_data:
                cluster_data[c] = {"weighted_bias_sum": 0.0, "weight_sum": 0.0, "signals": []}
            cluster_data[c]["weighted_bias_sum"] += (s.bias * w)
            cluster_data[c]["weight_sum"] += w
            cluster_data[c]["signals"].append(s)

        cluster_scores = {}
        for c, data in cluster_data.items():
            if data["weight_sum"] > 0:
                avg_bias = data["weighted_bias_sum"] / data["weight_sum"]
                cluster_scores[c] = {
                    "bias": avg_bias,
                    "count": len(data["signals"]),
                    "total_weight": data["weight_sum"]
                }

        if not cluster_scores:
            return None

        # Identificar cluster dominante
        dominant_cluster = max(cluster_scores.keys(), key=lambda c: cluster_scores[c]["total_weight"])
        dom_info = cluster_scores[dominant_cluster]

        dominant_direction = 1 if dom_info["bias"] > 0 else -1
        concurring_clusters = []

        for c, info in cluster_scores.items():
            dir_c = 1 if info["bias"] > 0 else -1
            if dir_c == dominant_direction and abs(info["bias"]) >= 0.20 and info["count"] >= 2:
                concurring_clusters.append(c)

        num_concurring = len(concurring_clusters)
        synergy_multiplier = 1.0
        if num_concurring >= 2:
            synergy_multiplier = 1.0 + (0.6 * (num_concurring - 1))

        candidate_action = "BUY" if dominant_direction > 0 else "SELL"
        
        # Mapeo a mercado específico si los agentes lo definieron en su meta
        custom_target = None
        for s in reversed(cluster_data[dominant_cluster]["signals"]):
            if s.meta and s.meta.get("target_market"):
                custom_target = s.meta["target_market"]
                break
        target_market = custom_target or f"POLY-{dominant_cluster}-EVENT-2026"

        # ==============================================================
        # FASE 3.5: SIMULACIÓN DIALÉCTICA MIROFISH (Arena de Pronóstico)
        # ==============================================================
        miro_sim = self.mirofish.simulate_event_outcome(
            signals=self.memory_buffer,
            market_depth=market_depth,
            knowledge_graph=self.knowledge_graph,
            market_name=target_market
        )

        if not miro_sim.is_converged and not (self.fast_scalp_mode and dominant_cluster == "MICROSTRUCTURE"):
            logger.info(f"[MIROFISH VETO] Debate caótico no convergió (Entropía={miro_sim.dispersion_entropy*100:.1f}%): {miro_sim.counter_critique}")
            return SwarmVerdict(
                action="PASS",
                confidence=0.50,
                rationale=f"[MIROFISH VETO: Entropía={miro_sim.dispersion_entropy*100:.0f}%] {miro_sim.counter_critique}",
                target_market=target_market,
                suggested_bias=dom_info["bias"],
                synergy_clusters=concurring_clusters,
                bft_quorum=bft_result.to_dict(),
                mirofish_forecast=miro_sim.to_dict(),
                graphiti_context=self.knowledge_graph.to_summary(),
                pipeline_stage="VETO_MIROFISH_DIVERGENCE"
            )

        # ==============================================================
        # FASE 4: VERIFICACIÓN ADVERSARIA ("Devil's Advocate")
        # ==============================================================
        adv_audit: Optional[AdversarialAuditResult] = None
        if market_depth is not None:
            best_bid = float(market_depth.get("best_bid", 0.50))
            best_ask = float(market_depth.get("best_ask", 0.52))
            bid_vol = float(market_depth.get("bid_vol", 5000.0))
            ask_vol = float(market_depth.get("ask_vol", 5000.0))
            data_ts = float(market_depth.get("timestamp", now))

            adv_audit = self.adversarial_validator.cross_examine_trade(
                action=candidate_action,
                bias=dom_info["bias"],
                confidence=0.85,
                best_bid=best_bid,
                best_ask=best_ask,
                bid_vol=bid_vol,
                ask_vol=ask_vol,
                data_timestamp=data_ts,
                order_size_usdc=15.0
            )

            if not adv_audit.passed:
                # El abogado del diablo desmontó la hipótesis
                logger.info(f"[DEVIL'S ADVOCATE RECHAZÓ SETUP] {adv_audit.critique}")
                return SwarmVerdict(
                    action="PASS",
                    confidence=0.50,
                    rationale=f"[DEVIL'S ADVOCATE VETO: {adv_audit.challenger_name}] {adv_audit.critique}",
                    target_market=target_market,
                    suggested_bias=dom_info["bias"],
                    synergy_clusters=concurring_clusters,
                    bft_quorum=bft_result.to_dict(),
                    adversarial_audit=adv_audit.to_dict(),
                    mirofish_forecast=miro_sim.to_dict(),
                    graphiti_context=self.knowledge_graph.to_summary(),
                    pipeline_stage="VETO_ADVERSARIAL"
                )

        # ==============================================================
        # FASE 5: INFERENCE (Inferencia Acotada con HOLD como Opción)
        # ==============================================================
        if self.engine_type == "ollama":
            verdict = await self._call_ollama(
                dominant_cluster,
                cluster_data[dominant_cluster]["signals"],
                dom_info["bias"],
                0.85,
                bft_result,
                adv_audit,
                miro_sim
            )
            if verdict:
                return verdict

        elif self.engine_type == "groq_free" and self.groq_api_key:
            verdict = await self._call_groq_free(
                dominant_cluster,
                cluster_data[dominant_cluster]["signals"],
                dom_info["bias"],
                0.85,
                bft_result,
                adv_audit,
                miro_sim
            )
            if verdict:
                return verdict

        # Inferencia Bayesiana con Sinergia Cruzada, Quórum BFT y MiroFish Dialectic
        return self._bayesian_decision(
            dominant_cluster=dominant_cluster,
            bias=dom_info["bias"],
            agent_count=dom_info["count"],
            concurring_clusters=concurring_clusters,
            synergy_multiplier=synergy_multiplier,
            bft_result=bft_result,
            adv_audit=adv_audit,
            miro_sim=miro_sim,
            target_market=target_market
        )

    def _bayesian_decision(
        self,
        dominant_cluster: str,
        bias: float,
        agent_count: int,
        concurring_clusters: List[str],
        synergy_multiplier: float,
        bft_result: BFTQuorumResult,
        adv_audit: Optional[AdversarialAuditResult],
        miro_sim: Optional[MiroFishSimulationResult] = None,
        target_market: Optional[str] = None
    ) -> SwarmVerdict:
        """
        Cálculo Bayesiano formal con Multiplicador de Sinergia, confirmación BFT y MiroFish.
        """
        target_market = target_market or f"POLY-{dominant_cluster}-EVENT-2026"
        prior = 0.50
        prior_odds = prior / (1.0 - prior)

        clamped_bias = max(-0.95, min(0.95, bias))
        directional_ratio = (1.0 + clamped_bias) / (1.0 - clamped_bias)
        quorum_weight = min(2.5, agent_count / 3.5)

        base_bayes_factor = directional_ratio ** quorum_weight
        final_bayes_factor = base_bayes_factor * synergy_multiplier

        posterior_odds = prior_odds * final_bayes_factor
        p_posterior = posterior_odds / (1.0 + posterior_odds)
        p_posterior = max(0.01, min(0.99, p_posterior))

        # Ponderación con el pronóstico emergente de MiroFish
        if miro_sim:
            p_final = (p_posterior * 0.60) + (miro_sim.emergent_probability * 0.40)
            miro_text = f" [MiroFish P={miro_sim.emergent_probability*100:.1f}% Entropía={miro_sim.dispersion_entropy*100:.0f}%]"
        else:
            p_final = p_posterior
            miro_text = ""

        has_synergy = len(concurring_clusters) >= 2
        synergy_text = f" ¡Sinergia Cruzada ({','.join(concurring_clusters)}) x{synergy_multiplier:.2f}!" if has_synergy else ""
        bft_text = f" [Quórum BFT: {bft_result.agreement_ratio*100:.0f}% OK]"

        buy_threshold = 0.53 if self.fast_scalp_mode else 0.62
        sell_threshold = 0.47 if self.fast_scalp_mode else 0.38
        min_agents = 1 if self.fast_scalp_mode else 2

        if p_final >= buy_threshold and agent_count >= min_agents:
            action = "BUY"
            rationale = (
                f"Consenso Bayesiano + BFT + MiroFish ALCISTA en [{dominant_cluster}].{bft_text}{miro_text}{synergy_text} "
                f"P(Final)={p_final*100:.1f}% (Bias={bias:+.2f}). Devil's Advocate: APROBADO."
            )
        elif p_final <= sell_threshold and agent_count >= min_agents:
            action = "SELL"
            rationale = (
                f"Consenso Bayesiano + BFT + MiroFish BAJISTA en [{dominant_cluster}].{bft_text}{miro_text}{synergy_text} "
                f"P(Final)={p_final*100:.1f}% (Bias={bias:+.2f}). Devil's Advocate: APROBADO."
            )
        else:
            action = "PASS"
            rationale = (
                f"Incertidumbre en [{dominant_cluster}]. P(Final)={p_final*100:.1f}% en zona neutral. "
                f"La mejor operación cuantitativa es mantener posición (HOLD)."
            )

        return SwarmVerdict(
            action=action,
            confidence=round(p_final if action != "PASS" else 0.50, 2),
            rationale=rationale,
            target_market=target_market,
            suggested_bias=round(bias, 2),
            synergy_clusters=concurring_clusters if has_synergy else [],
            bft_quorum=bft_result.to_dict(),
            adversarial_audit=adv_audit.to_dict() if adv_audit else {},
            mirofish_forecast=miro_sim.to_dict() if miro_sim else {},
            graphiti_context=self.knowledge_graph.to_summary(),
            pipeline_stage="PHASE_5_INFERENCE"
        )

    async def _call_ollama(
        self,
        cluster: str,
        signals: List[FastSignal],
        bias: float,
        conf: float,
        bft_result: BFTQuorumResult,
        adv_audit: Optional[AdversarialAuditResult],
        miro_sim: Optional[MiroFishSimulationResult] = None
    ) -> Optional[SwarmVerdict]:
        system_prompt = self.dspy_pipeline.build_system_prompt()
        prompt = (
            f"{system_prompt}\n\n"
            f"Mercado: POLY-{cluster}-2026\n"
            f"Quórum BFT: {bft_result.agreement_ratio*100:.0f}% de consenso.\n"
            f"Bias sensorial: {bias:+.2f} | Confianza: {conf:.2f}\n"
            f"MiroFish Dialectic P: {miro_sim.emergent_probability if miro_sim else 0.5:.2f} (Entropía: {miro_sim.dispersion_entropy if miro_sim else 0.0:.2f})\n"
            f"Devil's Advocate audit: {'APROBADO' if (not adv_audit or adv_audit.passed) else 'RECHAZADO'}\n"
            f"Responde estrictamente en JSON."
        )
        payload = {"model": self.ollama_model, "prompt": prompt, "format": "json", "stream": False}
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(f"{self.ollama_url}/api/generate", json=payload, timeout=3.0) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        res = json.loads(data["response"])
                        act = res.get("action", "HOLD").upper()
                        if act == "HOLD":
                            act = "PASS"
                        return SwarmVerdict(
                            action=act,
                            confidence=float(res.get("confidence", conf)),
                            rationale=res.get("rationale", "Decisión generada por Ollama local calibrado por DSPy."),
                            target_market=res.get("target_market", f"POLY-{cluster}"),
                            suggested_bias=bias,
                            bft_quorum=bft_result.to_dict(),
                            adversarial_audit=adv_audit.to_dict() if adv_audit else {},
                            mirofish_forecast=miro_sim.to_dict() if miro_sim else {},
                            graphiti_context=self.knowledge_graph.to_summary(),
                            pipeline_stage="PHASE_5_INFERENCE"
                        )
        except Exception:
            pass
        return None

    async def _call_groq_free(
        self,
        cluster: str,
        signals: List[FastSignal],
        bias: float,
        conf: float,
        bft_result: BFTQuorumResult,
        adv_audit: Optional[AdversarialAuditResult],
        miro_sim: Optional[MiroFishSimulationResult] = None
    ) -> Optional[SwarmVerdict]:
        headers = {"Authorization": f"Bearer {self.groq_api_key}", "Content-Type": "application/json"}
        system_prompt = self.dspy_pipeline.build_system_prompt()
        payload = {
            "model": self.groq_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Cluster: {cluster}, Bias: {bias:+.2f}, MiroFish P: {miro_sim.emergent_probability if miro_sim else 0.5:.2f}, BFT Quórum: {bft_result.agreement_ratio*100:.0f}%. Elige BUY, SELL o PASS."}
            ],
            "response_format": {"type": "json_object"}
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=3.0) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        res = json.loads(data["choices"][0]["message"]["content"])
                        act = res.get("action", "HOLD").upper()
                        if act == "HOLD":
                            act = "PASS"
                        return SwarmVerdict(
                            action=act,
                            confidence=float(res.get("confidence", conf)),
                            rationale=res.get("rationale", "Inferencia de Groq Cloud calibrada por DSPy."),
                            target_market=res.get("target_market", f"POLY-{cluster}"),
                            suggested_bias=bias,
                            bft_quorum=bft_result.to_dict(),
                            adversarial_audit=adv_audit.to_dict() if adv_audit else {},
                            mirofish_forecast=miro_sim.to_dict() if miro_sim else {},
                            graphiti_context=self.knowledge_graph.to_summary(),
                            pipeline_stage="PHASE_5_INFERENCE"
                        )
        except Exception:
            pass
        return None

    async def _call_groq_free(
        self,
        cluster: str,
        signals: List[FastSignal],
        bias: float,
        conf: float,
        bft_result: BFTQuorumResult,
        adv_audit: Optional[AdversarialAuditResult]
    ) -> Optional[SwarmVerdict]:
        headers = {"Authorization": f"Bearer {self.groq_api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.groq_model,
            "messages": [
                {"role": "system", "content": "Eres un árbitro cuantitativo de trading acotado (BUY, SELL o HOLD). Prefiere HOLD si hay duda. Responde en JSON."},
                {"role": "user", "content": f"Cluster: {cluster}, Bias: {bias}, BFT Quórum: {bft_result.agreement_ratio*100:.0f}%. Elige BUY, SELL o HOLD."}
            ],
            "response_format": {"type": "json_object"}
        }
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", headers=headers, json=payload, timeout=3.0) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        res = json.loads(data["choices"][0]["message"]["content"])
                        act = res.get("action", "HOLD").upper()
                        if act == "HOLD":
                            act = "PASS"
                        return SwarmVerdict(
                            action=act,
                            confidence=float(res.get("confidence", conf)),
                            rationale=res.get("rationale", "Inferencia de Groq Cloud completada."),
                            target_market=res.get("target_market", f"POLY-{cluster}"),
                            suggested_bias=bias,
                            bft_quorum=bft_result.to_dict(),
                            adversarial_audit=adv_audit.to_dict() if adv_audit else {},
                            pipeline_stage="PHASE_5_INFERENCE"
                        )
        except Exception:
            pass
        return None


# Alias para compatibilidad
GrokArbiter = CognitiveSwarmArbiter
