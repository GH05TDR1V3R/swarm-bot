"""
Estructura de señal ultra-ligera optimizada para memoria RAM (usando __slots__).
Incluye Decaimiento Temporal Exponencial (Exponential Time Decay) por tipo de cluster.
Ideal para manejar cientos de miles de señales concurrentes en SBCs como Orange Pi 5.
"""

import time
import math
from typing import Dict, Any

# Vida media (Half-Life en segundos) por cluster temático
CLUSTER_HALF_LIVES: Dict[str, float] = {
    "MICROSTRUCTURE": 5.0,      # La microestructura de órdenes caduca en 5 segundos
    "NICHE": 45.0,              # Mercados de nicho caducan en 45 segundos
    "WEATHER": 600.0,           # Señales climáticas duran 10 minutos
    "MACRO": 1800.0,            # Macroeconomía y tipos duran 30 minutos
    "GEOPOLITICS": 1800.0,      # Geopolítica dura 30 minutos
    "LEGAL": 3600.0             # Resoluciones judiciales duran 1 hora
}


class FastSignal:
    # __slots__ previene la creación del dict dinámico en Python, reduciendo el consumo de RAM hasta un 60%
    __slots__ = ('agent_id', 'cluster', 'bias', 'confidence', 'timestamp', 'meta')

    def __init__(self, agent_id: str, cluster: str, bias: float, confidence: float, meta: dict = None):
        self.agent_id: str = agent_id
        self.cluster: str = cluster
        self.bias: float = round(bias, 2)              # Rango de sesgo: -1.0 (Bajista/NO) a +1.0 (Alcista/YES)
        self.confidence: float = round(confidence, 2)  # Rango de confianza: 0.0 a 1.0
        self.timestamp: float = time.time()
        self.meta: dict = meta if meta is not None else {}

    def decayed_weight(self, now: float = None) -> float:
        """
        Calcula el peso de confianza de la señal aplicando Decaimiento Temporal Exponencial:
        w(t) = confidence * 2^(-delta_t / half_life)
        """
        current_time = now if now is not None else time.time()
        elapsed = max(0.0, current_time - self.timestamp)
        half_life = CLUSTER_HALF_LIVES.get(self.cluster, 30.0)

        # Factor exponencial: cada half_life transcurrido divide la confianza a la mitad
        decay_factor = math.pow(2.0, -elapsed / half_life)
        return self.confidence * decay_factor

    def is_alive(self, min_weight: float = 0.08, now: float = None) -> bool:
        """Indica si la señal aún conserva suficiente vigencia temporal."""
        return self.decayed_weight(now) >= min_weight

    def is_actionable(self, min_bias: float = 0.03, min_conf: float = 0.30, now: float = None) -> bool:
        """Determina si la señal tiene suficiente fuerza estadística y vigencia temporal."""
        effective_conf = self.decayed_weight(now)
        return abs(self.bias) >= min_bias and effective_conf >= min_conf

    def to_dict(self) -> Dict[str, Any]:
        """Serializa la señal a un diccionario estándar."""
        return {
            "agent_id": self.agent_id,
            "cluster": self.cluster,
            "bias": self.bias,
            "confidence": self.confidence,
            "effective_weight": round(self.decayed_weight(), 3),
            "timestamp": self.timestamp,
            "meta": self.meta
        }

    def __repr__(self) -> str:
        return f"<FastSignal [{self.cluster}] {self.agent_id} bias={self.bias:+.2f} conf={self.confidence:.2f} w_eff={self.decayed_weight():.2f}>"
