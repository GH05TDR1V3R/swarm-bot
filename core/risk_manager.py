"""
Módulo de Gestión de Riesgo (Risk Guardrails) para SWARM_BOT.
Protege el capital contra rachas de pérdidas, caídas de mercado y errores de ejecución.
"""

import time
import logging
from typing import Tuple

logger = logging.getLogger("SwarmRisk")


class RiskManager:
    def __init__(self, max_position_size: float = 50.0, max_daily_drawdown: float = 150.0):
        self.max_position_size: float = max_position_size
        self.max_daily_drawdown: float = max_daily_drawdown
        self.daily_pnl: float = 0.0
        self.current_exposure: float = 0.0
        self.last_reset_day: int = time.gmtime().tm_yday
        self.circuit_breaker_tripped: bool = False

    def _check_daily_reset(self):
        """Reinicia el contador de PnL diario al cambiar de día UTC."""
        current_day = time.gmtime().tm_yday
        if current_day != self.last_reset_day:
            logger.info("Nuevo día UTC detectado. Reiniciando contador de drawdown diario.")
            self.daily_pnl = 0.0
            self.last_reset_day = current_day
            self.circuit_breaker_tripped = False

    def evaluate_order(self, requested_size_usdc: float, confidence: float) -> Tuple[bool, float, str]:
        """
        Evalúa si una orden solicitada cumple las reglas de riesgo.

        :param requested_size_usdc: Tamaño solicitado en dólares/USDC
        :param confidence: Confianza de la señal (0.0 a 1.0)
        :return: (aprobado: bool, tamaño_ajustado: float, motivo: str)
        """
        self._check_daily_reset()

        if self.circuit_breaker_tripped:
            return False, 0.0, "Circuit Breaker activo: Drawdown diario superado."

        # Verificar drawdown diario acumulado
        if self.daily_pnl <= -abs(self.max_daily_drawdown):
            self.circuit_breaker_tripped = True
            logger.critical(f"¡CIRCUIT BREAKER ACTIVADO! Pérdida diaria ({self.daily_pnl:.2f} USDC) excede límite ({self.max_daily_drawdown} USDC)")
            return False, 0.0, "Pérdida diaria máxima alcanzada."

        # Ajuste dinámico de tamaño según la confianza de la señal
        # A mayor confianza, más porcentaje del límite máximo
        adjusted_size = min(requested_size_usdc, self.max_position_size * max(0.2, confidence))
        adjusted_size = round(adjusted_size, 2)

        if adjusted_size < 1.0:
            return False, 0.0, "Tamaño de orden inferior al mínimo operativo (1.0 USDC)"

        return True, adjusted_size, "Aprobado por el gestor de riesgo."

    def register_trade_result(self, pnl: float, size: float):
        """Registra el resultado de un trade para actualizar el estado de riesgo."""
        self.daily_pnl += pnl
        self.current_exposure = max(0.0, self.current_exposure + size if pnl == 0 else self.current_exposure - size)
        logger.info(f"Trade registrado. PnL: {pnl:+.2f} USDC | PnL Día: {self.daily_pnl:+.2f} USDC")

        if self.daily_pnl <= -abs(self.max_daily_drawdown):
            self.circuit_breaker_tripped = True
