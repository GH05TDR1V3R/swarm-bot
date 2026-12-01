"""
Módulos Core para SWARM_BOT: Señales de memoria optimizada, cálculo cuantitativo,
gestión de riesgo y telemetría de hardware OPi5.
"""

from .signal import FastSignal
from .math_engine import QuantMathEngine
from .risk_manager import RiskManager
from .hardware_monitor import HardwareMonitor

__all__ = [
    "FastSignal",
    "QuantMathEngine",
    "RiskManager",
    "HardwareMonitor",
]
