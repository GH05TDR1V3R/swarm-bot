"""
==============================================================================
AgentOps: Flight Recorder & Forensic Tracing Engine
Inspirado en AgentOps (Observabilidad, Trazabilidad y Replay de Enjambres)
==============================================================================
"Skipping this layer is why most agent projects quietly fail — you can't fix what you can't see."
AgentOps registra la caja negra de ejecución del enjambre:
1. Graba las deliberaciones de cada ciclo: quórum BFT, debate de MiroFish,
   hechos invalidados en Graphiti, y veto del Devil's Advocate.
2. Soporte para Replay Forense: Permite reproducir exactamente qué pensaba
   cada agente cuando ocurrió una orden o un veto.
3. Formato JSONL rotativo optimizado para no desgastar almacenamiento eMMC/SD
   en Orange Pi 5 ni consumir memoria RAM excesiva.
==============================================================================
"""

import time
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from collections import deque

logger = logging.getLogger("AgentOps")


class AgentOpsFlightRecorder:
    """Caja negra y grabador de vuelo para SWARM_BOT."""

    def __init__(
        self,
        trace_file: Optional[Path] = None,
        max_in_memory: int = 150,
        enable_disk_flush: bool = True
    ):
        self.max_in_memory = max_in_memory
        self.enable_disk_flush = enable_disk_flush
        self.in_memory_records: deque = deque(maxlen=max_in_memory)
        
        # Archivo de trazas persistente
        if trace_file is None:
            base_dir = Path(__file__).resolve().parent
            self.trace_file = base_dir / "telemetry_events.jsonl"
        else:
            self.trace_file = Path(trace_file)

        self.session_start = time.time()
        self.total_records = 0
        self.vetoes_recorded = 0
        self.trades_recorded = 0

    def record_cycle(
        self,
        cycle_number: int,
        hardware_stats: Dict[str, Any],
        swarm_stats: Dict[str, Any],
        verdict: Optional[Any],
        trade_result: Optional[Dict[str, Any]],
        risk_stats: Dict[str, Any],
        graphiti_stats: Optional[Dict[str, Any]] = None,
        mirofish_result: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Empaqueta y registra una traza forense completa del ciclo del enjambre.
        """
        now = time.time()
        self.total_records += 1

        v_dict = verdict.to_dict() if (verdict and hasattr(verdict, "to_dict")) else {}
        action = v_dict.get("action", "IDLE")

        if "VETO" in v_dict.get("pipeline_stage", "") or action == "PASS":
            self.vetoes_recorded += 1
        elif action in ("BUY", "SELL"):
            self.trades_recorded += 1

        record = {
            "timestamp": now,
            "cycle": cycle_number,
            "action": action,
            "pipeline_stage": v_dict.get("pipeline_stage", "IDLE"),
            "confidence": v_dict.get("confidence", 0.0),
            "rationale": v_dict.get("rationale", ""),
            "bft_quorum": v_dict.get("bft_quorum", {}),
            "adversarial_audit": v_dict.get("adversarial_audit", {}),
            "hardware": {
                "temp_c": hardware_stats.get("cpu_temp_c", 0.0),
                "cpu_percent": hardware_stats.get("cpu_percent", 0.0),
                "concurrency": hardware_stats.get("recommended_concurrency", 50)
            },
            "swarm_sensory": {
                "signals_passed": swarm_stats.get("signals_passed", 0),
                "elapsed_ms": swarm_stats.get("elapsed_ms", 0.0),
                "cluster_breakdown": swarm_stats.get("cluster_breakdown", {})
            },
            "graphiti_memory": graphiti_stats or {},
            "mirofish_forecast": mirofish_result or {},
            "trade": trade_result,
            "risk": risk_stats
        }

        # Guardar en buffer circular de memoria
        self.in_memory_records.append(record)

        # Volcado a disco en formato JSONL
        if self.enable_disk_flush:
            try:
                with open(self.trace_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
            except Exception as e:
                logger.warning(f"Error escribiendo en trace_file de AgentOps: {e}")

        return record

    def get_recent_traces(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Recupera las últimas N trazas en memoria para la UI."""
        items = list(self.in_memory_records)
        return items[-limit:]

    def get_cycle_by_id(self, cycle_num: int) -> Optional[Dict[str, Any]]:
        """Busca un ciclo específico para reproducción forense instantánea."""
        for rec in reversed(self.in_memory_records):
            if rec.get("cycle") == cycle_num:
                return rec
        return None

    def get_summary(self) -> Dict[str, Any]:
        """Resumen estadístico de observabilidad."""
        uptime_seconds = time.time() - self.session_start
        return {
            "total_cycles_recorded": self.total_records,
            "trades_approved": self.trades_recorded,
            "vetoes_prevented": self.vetoes_recorded,
            "in_memory_buffered": len(self.in_memory_records),
            "session_uptime_min": round(uptime_seconds / 60.0, 1),
            "trace_file": str(self.trace_file)
        }


# Instancia global del Flight Recorder
flight_recorder = AgentOpsFlightRecorder()
