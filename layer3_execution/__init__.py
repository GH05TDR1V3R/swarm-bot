"""
Capa 3: Ejecución de Órdenes y Conexión con Polymarket CLOB.
Diseñado con interfaz desacoplada para conectar carteras y APIs reales cuando se desee.
"""

from .polymarket_clob import PolymarketExecutionEngine

__all__ = ["PolymarketExecutionEngine"]
