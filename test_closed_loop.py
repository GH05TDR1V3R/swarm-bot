"""
==============================================================================
Test de Verificación de la Arquitectura de Inferencia en Bucle Cerrado
Prueba unitaria de:
1. DisputeEngine y BFTQuorumEngine (Tolerancia Bizantina 70%+)
2. AdversarialValidator (Devil's Advocate con contexto cero)
3. CognitiveSwarmArbiter (Pipeline de 5 fases cerradas)
4. RUNE Hard Execution Gate en PolymarketExecutionEngine
==============================================================================
"""

import asyncio
import time
import unittest

from core.signal import FastSignal
from core.bft_quorum import DisputeEngine, BFTQuorumEngine, BFTQuorumResult
from layer2_reasoning.adversarial_validator import AdversarialValidator
from layer2_reasoning.swarm_arbiter import CognitiveSwarmArbiter
from layer3_execution.polymarket_clob import PolymarketExecutionEngine
from core.risk_manager import RiskManager


class TestClosedLoopSwarm(unittest.TestCase):

    def setUp(self):
        self.bft = BFTQuorumEngine(quorum_threshold=0.70, max_staleness_seconds=20.0, dispute_threshold=0.40)
        self.adv = AdversarialValidator(max_spread_edge_ratio=0.65, max_staleness_seconds=12.0)
        self.risk = RiskManager()
        self.clob = PolymarketExecutionEngine(self.risk, dry_run=True)

    def test_01_dispute_detection(self):
        """Verifica que el detector de disputas aísle tensiones y vete setups contradictorios."""
        now = time.time()
        # Setup contradictorio: Microestructura es alcista (+0.70), pero Macro y Niche son bajistas (-0.65)
        signals = [
            FastSignal("OB_01", "MICROSTRUCTURE", bias=0.70, confidence=0.90),
            FastSignal("OB_02", "MICROSTRUCTURE", bias=0.65, confidence=0.85),
            FastSignal("MACRO_01", "MACRO", bias=-0.65, confidence=0.85),
            FastSignal("NICHE_01", "NICHE", bias=-0.60, confidence=0.80),
        ]
        result = self.bft.evaluate_quorum(signals, now=now)
        self.assertFalse(result.is_quorum_reached)
        self.assertTrue(result.dispute.is_disputed)
        self.assertIn("VETO POR DISPUTA", result.rejection_reason)
        print(f"[OK] Test 1 Superado: Disputa aislada exitosamente (Tension={result.dispute.tension_score*100:.1f}%)")

    def test_02_bft_quorum_consensus(self):
        """Verifica que si >=70% de clusters coinciden, el quórum BFT se alcanza."""
        now = time.time()
        # Consenso: 3 clusters de 3 coinciden alcistas
        signals = [
            FastSignal("OB_01", "MICROSTRUCTURE", bias=0.60, confidence=0.85),
            FastSignal("MACRO_01", "MACRO", bias=0.55, confidence=0.80),
            FastSignal("NICHE_01", "NICHE", bias=0.50, confidence=0.75),
        ]
        result = self.bft.evaluate_quorum(signals, now=now)
        self.assertTrue(result.is_quorum_reached)
        self.assertEqual(result.consensus_direction, 1)
        self.assertAlmostEqual(result.agreement_ratio, 1.0)
        print(f"[PASS] Test 2 Superado: Quorum BFT alcanzado con {result.agreement_ratio*100:.0f}% de consenso")

    def test_03_staleness_invalidation(self):
        """Verifica que señales viejas sean descartadas del quórum."""
        now = time.time()
        old_sig = FastSignal("OLD_01", "LEGAL", bias=0.80, confidence=0.90)
        old_sig.timestamp = now - 35.0  # 35 segundos de antigüedad

        fresh_sig = FastSignal("OB_01", "MICROSTRUCTURE", bias=0.60, confidence=0.85)

        result = self.bft.evaluate_quorum([old_sig, fresh_sig], now=now)
        self.assertIn("LEGAL", result.stale_clusters)
        self.assertFalse(result.is_quorum_reached)
        print("[PASS] Test 3 Superado: Senal obsoleta detectada y descalificada del quorum")

    def test_04_adversarial_spread_friction_veto(self):
        """Verifica que el Devil's Advocate vete si el spread devora el edge."""
        now = time.time()
        # Spread de 4 centavos (0.50 a 0.54), pero bias débil de 0.25 (edge esperado = 0.037$)
        audit = self.adv.cross_examine_trade(
            action="BUY",
            bias=0.25,
            confidence=0.80,
            best_bid=0.50,
            best_ask=0.54,
            bid_vol=5000,
            ask_vol=5000,
            data_timestamp=now,
            order_size_usdc=25.0
        )
        self.assertFalse(audit.passed)
        self.assertEqual(audit.veto_code, "SPREAD_FRICTION")
        print(f"[PASS] Test 4 Superado: Devil's Advocate veto por friccion de spread ({audit.critique})")

    def test_05_adversarial_approval(self):
        """Verifica que un setup con book líquido y spread estrecho sea aprobado."""
        now = time.time()
        # Spread estrecho de 1 centavo (0.50 a 0.51), bias fuerte de 0.60 (edge = 0.09$)
        audit = self.adv.cross_examine_trade(
            action="BUY",
            bias=0.60,
            confidence=0.90,
            best_bid=0.50,
            best_ask=0.51,
            bid_vol=12000,
            ask_vol=15000,
            data_timestamp=now,
            order_size_usdc=25.0
        )
        self.assertTrue(audit.passed)
        self.assertIsNone(audit.veto_code)
        print("[PASS] Test 5 Superado: Devil's Advocate aprobo setup solido y liquido")

    def test_06_rune_hard_execution_gate(self):
        """Verifica que RUNE Hard Gate bloquee si los datos del book están viejos."""
        now = time.time()
        from layer2_reasoning.swarm_arbiter import SwarmVerdict

        fake_verdict = SwarmVerdict(
            action="BUY",
            confidence=0.88,
            rationale="Setup alcista validado",
            target_market="POLY-TEST",
            suggested_bias=0.50
        )

        # Simular book desfasado (hace 25 segundos)
        stale_market = {
            "best_bid": 0.50,
            "best_ask": 0.52,
            "bid_vol": 5000,
            "ask_vol": 5000,
            "timestamp": now - 25.0
        }

        async def run_exec():
            res = await self.clob.execute_verdict(fake_verdict, market_depth=stale_market)
            self.assertEqual(res["status"], "REJECTED_BY_GATE")
            print("[PASS] Test 6 Superado: RUNE Hard Gate bloqueo orden con datos de mercado desfasados")

        asyncio.run(run_exec())

    def test_07_full_closed_loop_arbitration(self):
        """Verifica el ciclo completo de 5 etapas en CognitiveSwarmArbiter."""
        arbiter = CognitiveSwarmArbiter(engine_type="bayesian", quorum_threshold=0.70)
        signals = [
            FastSignal("OB_01", "MICROSTRUCTURE", bias=0.60, confidence=0.88),
            FastSignal("OB_02", "MICROSTRUCTURE", bias=0.65, confidence=0.92),
            FastSignal("MACRO_01", "MACRO", bias=0.55, confidence=0.82),
            FastSignal("NICHE_01", "NICHE", bias=0.50, confidence=0.80),
        ]
        fresh_depth = {
            "best_bid": 0.50,
            "best_ask": 0.51,
            "bid_vol": 10000,
            "ask_vol": 10000,
            "timestamp": time.time()
        }

        async def run_arb():
            verdict = await arbiter.arbitrate(signals, market_depth=fresh_depth)
            self.assertIsNotNone(verdict)
            self.assertEqual(verdict.action, "BUY")
            self.assertTrue(verdict.bft_quorum["quorum_reached"])
            self.assertTrue(verdict.adversarial_audit["passed"])
            self.assertEqual(verdict.pipeline_stage, "PHASE_5_INFERENCE")
            print(f"[PASS] Test 7 Superado: Inferencia de bucle cerrado completada -> {verdict}")

        asyncio.run(run_arb())

    def test_08_graphiti_temporal_invalidation(self):
        """Verifica que Graphiti invalide hechos previos cuando entra evidencia contradictoria autoritativa."""
        from core.temporal_knowledge_graph import TemporalKnowledgeGraph
        tkg = TemporalKnowledgeGraph(max_facts=100, invalidation_conflict_threshold=0.60)
        tkg.add_causal_link("WEATHER", "MACRO")

        # Hecho 1: Sequía extrema provoca sesgo alcista en materias primas (+0.70)
        f1, inv1 = tkg.ingest_fact("WEATHER", "RAINFALL_TREND", "COMMODITIES", bias=0.70, confidence=0.85, cluster="WEATHER")
        self.assertTrue(f1.is_currently_valid())
        self.assertEqual(len(inv1), 0)

        # Hecho 2: Llegan lluvias torrenciales que contradicen la sequía (bias = -0.65)
        f2, inv2 = tkg.ingest_fact("WEATHER", "RAINFALL_TREND", "COMMODITIES", bias=-0.65, confidence=0.90, cluster="WEATHER")
        self.assertTrue(f2.is_currently_valid())
        self.assertIn(f1.fact_id, inv2)
        self.assertFalse(f1.is_currently_valid())
        self.assertEqual(f1.invalidated_by, f2.fact_id)

        # Propagación causal a MACRO
        prop = tkg.propagate_causal_bias("WEATHER")
        self.assertIn("MACRO", prop)
        print(f"[PASS] Test 8 Superado: Graphiti TKG invalido hecho contradictorio {f1.fact_id} y propago sesgo causal {prop}")

    def test_09_mirofish_dialectical_forecaster(self):
        """Verifica el torneo dialéctico de MiroFish y la métrica de convergencia/entropía."""
        from layer2_reasoning.mirofish_forecaster import MiroFishSwarmSimulator
        simulator = MiroFishSwarmSimulator(num_rounds=2, entropy_threshold=0.55)

        bullish_signals = [
            FastSignal("OB_01", "MICROSTRUCTURE", bias=0.65, confidence=0.90),
            FastSignal("MACRO_01", "MACRO", bias=0.55, confidence=0.85),
        ]
        depth = {"best_bid": 0.50, "best_ask": 0.51, "bid_vol": 10000, "ask_vol": 10000}

        sim_res = simulator.simulate_event_outcome(bullish_signals, market_depth=depth)
        self.assertGreater(sim_res.emergent_probability, 0.52)
        self.assertLess(sim_res.dispersion_entropy, 0.55)
        self.assertTrue(sim_res.is_converged)
        self.assertEqual(sim_res.suggested_action, "BUY_YES")
        print(f"[PASS] Test 9 Superado: MiroFish simulo debate dialéctico -> P(Emergente)={sim_res.emergent_probability*100:.1f}%, Entropía={sim_res.dispersion_entropy*100:.1f}%")

    def test_10_dspy_pipeline_compiler(self):
        """Verifica la compilación de prompts DSPy y el registro de ejemplares de retroalimentación."""
        from layer2_reasoning.dspy_optimizer import DSPyCompiledPipeline
        compiler = DSPyCompiledPipeline(max_exemplars=3)
        prompt = compiler.build_system_prompt()
        self.assertIn("DEMOSTRACIÓN DE CALIBRACIÓN", prompt)
        self.assertIn("SPREAD_TRAP", prompt)

        compiler.record_feedback(
            setup_type="TEST_TRADE",
            features={"best_bid": 0.50, "best_ask": 0.51, "bias": 0.60},
            action_taken="BUY",
            reasoning="Validado por BFT y MiroFish",
            pnl=12.50
        )
        self.assertEqual(len(compiler.exemplar_bank), 3)
        print("[PASS] Test 10 Superado: DSPy compilo prompts con ejemplares y bucle de calibración")

    def test_11_strix_security_hardening(self):
        """Verifica que el agente Strix ejecute auditoría completa con puntuación >= 95."""
        from deploy.security_strix_audit import StrixSecurityAuditor
        auditor = StrixSecurityAuditor()
        report = auditor.run_full_security_audit()
        self.assertGreaterEqual(report["security_score"], 95)
        self.assertEqual(report["status"], "EXCELENTE (PRODUCCIÓN LISTA)")
        print(f"[PASS] Test 11 Superado: Strix certifico blindaje de seguridad con Score={report['security_score']}/100")

    def test_12_agentops_flight_recorder(self):
        """Verifica la caja negra y grabador de vuelo forense de AgentOps."""
        from dashboard.agentops_recorder import AgentOpsFlightRecorder
        recorder = AgentOpsFlightRecorder(enable_disk_flush=False)

        rec = recorder.record_cycle(
            cycle_number=1,
            hardware_stats={"cpu_temp_c": 45.0, "cpu_percent": 12.0, "recommended_concurrency": 50},
            swarm_stats={"signals_passed": 12, "elapsed_ms": 3.2, "cluster_breakdown": {"MICROSTRUCTURE": 8}},
            verdict=None,
            trade_result=None,
            risk_stats={"daily_pnl": 0.0, "exposure": 0.0, "circuit_breaker": False},
            graphiti_stats={"active_facts": 5},
            mirofish_result={"emergent_p": 0.62}
        )
        self.assertEqual(rec["cycle"], 1)
        self.assertEqual(len(recorder.get_recent_traces()), 1)
        summary = recorder.get_summary()
        self.assertEqual(summary["total_cycles_recorded"], 1)
        print("[PASS] Test 12 Superado: AgentOps Flight Recorder registro ciclo forense exitosamente")


if __name__ == "__main__":
    unittest.main()

