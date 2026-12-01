"""
Monitor de hardware y telemetría optimizado para Orange Pi 5 (SoC Rockchip RK3588S).
Detecta temperatura del SoC y ajusta la concurrencia del enjambre para evitar sobrecalentamiento.
"""

import os
import psutil
import logging
from typing import Dict, Any

logger = logging.getLogger("HardwareMonitor")


class HardwareMonitor:
    def __init__(
        self,
        thermal_path: str = "/sys/class/thermal/thermal_zone0/temp",
        temp_limit: float = 72.0,
        normal_concurrency: int = 50,
        throttled_concurrency: int = 20
    ):
        self.thermal_path = thermal_path
        self.temp_limit = temp_limit
        self.normal_concurrency = normal_concurrency
        self.throttled_concurrency = throttled_concurrency
        self.is_linux = os.name != 'nt'

    def read_soc_temperature(self) -> float:
        """
        Lee la temperatura real del SoC RK3588S en Armbian/Ubuntu para Orange Pi 5.
        Fallback a psutil en otros sistemas operativos o simulaciones.
        """
        if self.is_linux and os.path.exists(self.thermal_path):
            try:
                with open(self.thermal_path, "r") as f:
                    # En Linux suele reportarse en miligrados Celsius (ej. 45000 = 45.0°C)
                    raw_val = float(f.read().strip())
                    return raw_val / 1000.0 if raw_val > 1000 else raw_val
            except Exception as e:
                logger.debug(f"No se pudo leer thermal_zone: {e}")

        # Fallback cross-platform mediante psutil
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for name, entries in temps.items():
                    for entry in entries:
                        if entry.current > 0:
                            return float(entry.current)
        except Exception:
            pass

        return 42.0  # Temperatura de referencia simulada si no hay sensor disponible

    def get_system_metrics(self) -> Dict[str, Any]:
        """Retorna métricas globales de hardware (CPU, RAM, Temperatura)."""
        temp = self.read_soc_temperature()
        cpu_percent = psutil.cpu_percent(interval=None)
        mem = psutil.virtual_memory()

        is_throttling = temp >= self.temp_limit

        return {
            "temperature_celsius": round(temp, 1),
            "cpu_percent": round(cpu_percent, 1),
            "ram_used_mb": round(mem.used / (1024 * 1024), 1),
            "ram_percent": mem.percent,
            "is_throttling": is_throttling,
            "recommended_concurrency": self.throttled_concurrency if is_throttling else self.normal_concurrency
        }
