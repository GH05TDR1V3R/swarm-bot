"""
Orquestador de Capa 1: Enjambre Sensorial de 300 Agentes.
Gestiona el ciclo de vida, la concurrencia dinámica y el Noise Gate.
"""

import asyncio
import time
import logging
from typing import List, Dict, Any, Optional
import aiohttp

from core.signal import FastSignal
from .sensor_agent import SensorAgent

logger = logging.getLogger("SwarmL1")


class Layer1SwarmOrchestrator:
    def __init__(
        self,
        concurrency_limit: int = 50,
        noise_gate_bias: float = 0.20,
        noise_gate_conf: float = 0.50
    ):
        self.concurrency_limit = concurrency_limit
        self.semaphore = asyncio.Semaphore(self.concurrency_limit)
        self.noise_gate_bias = noise_gate_bias
        self.noise_gate_conf = noise_gate_conf
        self.agents: List[SensorAgent] = []
        self._build_swarm()

    def update_concurrency(self, new_limit: int):
        """Ajusta dinámicamente el semáforo si la telemetría térmica lo requiere."""
        if new_limit != self.concurrency_limit:
            self.concurrency_limit = new_limit
            self.semaphore = asyncio.Semaphore(new_limit)
            logger.info(f"Concurrencia del enjambre ajustada a: {new_limit}")

    def _build_swarm(self):
        """Inicializa los 300 agentes sensoriales repartidos en 6 clusters temáticos."""
        self.agents.clear()

        # 1. Clima (50 agentes)
        for i in range(50):
            self.agents.append(SensorAgent(f"WEATHER_{i:02d}", "WEATHER", f"https://api.weather.gov/station_{i}"))

        # 2. Microestructura y Libros de Órdenes (80 agentes)
        for i in range(80):
            self.agents.append(SensorAgent(f"OB_POLY_{i:02d}", "MICROSTRUCTURE", f"wss://ws-clob.polymarket.com/book_{i}"))

        # 3. Macroeconomía y Fed Watch (50 agentes)
        for i in range(50):
            self.agents.append(SensorAgent(f"MACRO_{i:02d}", "MACRO", f"https://fed-watch.com/feed_{i}"))

        # 4. Judicial y Regulatorio (40 agentes)
        for i in range(40):
            self.agents.append(SensorAgent(f"LEGAL_{i:02d}", "LEGAL", f"https://court-scrapers.com/feed_{i}"))

        # 5. Micro-Mercados y Nichos Polymarket (50 agentes)
        for i in range(50):
            self.agents.append(SensorAgent(f"NICHE_{i:02d}", "NICHE", f"https://polymarket.com/niche_{i}"))

        # 6. Geopolítica y Noticias Globales (30 agentes)
        for i in range(30):
            self.agents.append(SensorAgent(f"GEO_{i:02d}", "GEOPOLITICS", f"https://geo-news.com/feed_{i}"))

        logger.info(f"Enjambre inicializado: {len(self.agents)} agentes en 6 clusters temáticos.")

    async def run_sensory_cycle(self, session: Optional[aiohttp.ClientSession] = None) -> Dict[str, Any]:
        """
        Ejecuta una ronda sensorial completa de los 300 agentes y filtra por Noise Gate.
        """
        start_time = time.perf_counter()

        # Si no se suministra una sesión externa, se crea una ligera con timeout
        close_session = False
        if session is None:
            timeout = aiohttp.ClientTimeout(total=4.0)
            session = aiohttp.ClientSession(timeout=timeout)
            close_session = True

        try:
            tasks = [agent.evaluate(session, self.semaphore) for agent in self.agents]
            all_signals: List[FastSignal] = await asyncio.gather(*tasks)
        finally:
            if close_session:
                await session.close()

        # Noise Gate: Filtrar solo señales con sesgo fuerte y confianza alta
        filtered_signals: List[FastSignal] = [
            sig for sig in all_signals
            if sig.is_actionable(min_bias=self.noise_gate_bias, min_conf=self.noise_gate_conf)
        ]

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Resumen por clusters para enviar a Capa 2
        cluster_summary = {}
        for sig in filtered_signals:
            if sig.cluster not in cluster_summary:
                cluster_summary[sig.cluster] = []
            cluster_summary[sig.cluster].append(sig)

        return {
            "total_agents": len(self.agents),
            "signals_passed": len(filtered_signals),
            "elapsed_ms": round(elapsed_ms, 2),
            "active_signals": filtered_signals,
            "cluster_breakdown": {k: len(v) for k, v in cluster_summary.items()}
        }
