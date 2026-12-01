"""
Motor cuantitativo para microestructura de mercado y modelos de market making.
Implementa el modelo Avellaneda-Stoikov y Order Flow Imbalance (OFI).
"""

import math
from typing import List
from .signal import FastSignal


class QuantMathEngine:
    @staticmethod
    def calculate_reservation_price(
        mid_price: float,
        inventory: int,
        gamma: float = 0.1,
        sigma: float = 0.3,
        time_left: float = 1.0
    ) -> float:
        """
        Calcula el precio de reserva de Avellaneda-Stoikov:
        r(s, q, t) = s - q * gamma * sigma^2 * (T - t)

        :param mid_price: Precio medio del mercado (s) [0.0 - 1.0 en Polymarket]
        :param inventory: Posición actual de inventario (q)
        :param gamma: Parámetro de aversión al riesgo del bot
        :param sigma: Volatilidad del activo
        :param time_left: Tiempo restante normalizado hasta la expiración del mercado
        :return: Precio de reserva ajustado al inventario
        """
        skew = inventory * gamma * (sigma ** 2) * time_left
        reservation_price = mid_price - skew
        # Acotar dentro del rango válido de Polymarket (0.01 a 0.99)
        return max(0.01, min(0.99, reservation_price))

    @staticmethod
    def calculate_optimal_half_spread(
        gamma: float = 0.1,
        sigma: float = 0.3,
        time_left: float = 1.0,
        order_intensity: float = 1.5
    ) -> float:
        """
        Calcula el medio spread óptimo para colocar bids y asks:
        delta = (gamma * sigma^2 * time_left / 2) + (1 / gamma) * ln(1 + gamma / kappa)
        """
        try:
            first_term = (gamma * (sigma ** 2) * time_left) / 2.0
            second_term = (1.0 / gamma) * math.log(1.0 + (gamma / max(0.01, order_intensity)))
            return max(0.01, (first_term + second_term) / 2.0)
        except Exception:
            return 0.02  # Fallback a 2 centavos de spread

    @staticmethod
    def calculate_ofi(
        bid_vol: float,
        ask_vol: float,
        prev_bid_vol: float,
        prev_ask_vol: float
    ) -> float:
        """
        Calcula el Order Flow Imbalance (OFI) y desequilibrio de microestructura normalizado (-1.0 a 1.0).
        delta_bid = bid_vol - prev_bid_vol
        delta_ask = ask_vol - prev_ask_vol
        """
        total_vol = bid_vol + ask_vol
        if total_vol <= 0:
            return 0.0

        delta_bid = bid_vol - prev_bid_vol if prev_bid_vol > 0 else 0.0
        delta_ask = ask_vol - prev_ask_vol if prev_ask_vol > 0 else 0.0
        
        # Desequilibrio estático de profundidad (Static Depth Imbalance)
        static_imb = (bid_vol - ask_vol) / total_vol
        
        # Flujo dinámico (Flow Delta Imbalance) amplificado para scalping de micro-ticks
        delta_sum = abs(delta_bid) + abs(delta_ask)
        if delta_sum > 0:
            dynamic_flow = (delta_bid - delta_ask) / max(100.0, delta_sum)
        else:
            dynamic_flow = 0.0
            
        combined_ofi = (static_imb * 0.4) + (dynamic_flow * 0.6)
        return max(-1.0, min(1.0, round(combined_ofi, 3)))

    @staticmethod
    def aggregate_cluster_signals(signals: List[FastSignal]) -> float:
        """
        Calcula el sesgo promedio ponderado por la confianza de un conjunto de señales.
        """
        if not signals:
            return 0.0
        total_weight = sum(s.confidence for s in signals)
        if total_weight <= 0:
            return 0.0
        weighted_bias = sum(s.bias * s.confidence for s in signals)
        return round(weighted_bias / total_weight, 3)
