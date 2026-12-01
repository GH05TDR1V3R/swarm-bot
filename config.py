"""
Configuración centralizada para SWARM_BOT.
Soporta despliegues en Orange Pi 5 (RK3588S / Linux) y pruebas en Windows/macOS.
100% GRATUITO: Motor bayesiano cuántico local + soporte para Ollama local o Free Tier.
"""

import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

# Cargar .env si existe en el directorio raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
else:
    load_dotenv()


@dataclass(frozen=True)
class HardwareConfig:
    thermal_zone_path: str = os.getenv("OPI5_THERMAL_ZONE", "/sys/class/thermal/thermal_zone0/temp")
    temp_limit_celsius: float = float(os.getenv("OPI5_TEMP_LIMIT_CELSIUS", "72.0"))
    semaphore_max: int = int(os.getenv("SWARM_SEMAPHORE_MAX", "50"))
    semaphore_throttled: int = int(os.getenv("SWARM_SEMAPHORE_THROTTLED", "20"))


@dataclass(frozen=True)
class ArbiterConfig:
    # Modalidad de arbitraje gratuita: "bayesian" (local 0ms), "ollama" (LLM local gratis), o "groq_free"
    engine_type: str = os.getenv("ARBITER_ENGINE", "bayesian").lower()
    quorum_threshold: float = float(os.getenv("BFT_QUORUM_THRESHOLD", "0.50"))
    dispute_threshold: float = float(os.getenv("BFT_DISPUTE_THRESHOLD", "0.75"))
    adversarial_spread_ratio: float = float(os.getenv("MAX_SPREAD_EDGE_RATIO", "1.85"))
    
    # Configuración opcional para Ollama (100% local y gratis en tu PC o en OPi 5)
    ollama_url: str = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
    
    # Configuración opcional para Groq Cloud Free Tier (API gratuita sin coste)
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")


@dataclass(frozen=True)
class PolymarketConfig:
    host: str = os.getenv("POLYMARKET_HOST", "https://clob.polymarket.com")
    chain_id: int = int(os.getenv("POLYMARKET_CHAIN_ID", "137"))
    private_key: str = os.getenv("POLYMARKET_PRIVATE_KEY", "")
    api_key: str = os.getenv("POLYMARKET_API_KEY", "")
    api_secret: str = os.getenv("POLYMARKET_API_SECRET", "")
    api_passphrase: str = os.getenv("POLYMARKET_API_PASSPHRASE", "")
    funder_address: str = os.getenv("POLYMARKET_FUNDER_ADDRESS", "")


@dataclass(frozen=True)
class RiskConfig:
    max_position_size_usdc: float = float(os.getenv("MAX_POSITION_SIZE_USDC", "50.0"))
    max_daily_drawdown_usdc: float = float(os.getenv("MAX_DAILY_DRAWDOWN_USDC", "150.0"))
    avellaneda_gamma: float = float(os.getenv("AVELLANEDA_GAMMA", "0.05"))
    avellaneda_sigma: float = float(os.getenv("AVELLANEDA_SIGMA", "0.15"))
    noise_gate_bias: float = float(os.getenv("NOISE_GATE_BIAS_THRESHOLD", "0.03"))
    noise_gate_confidence: float = float(os.getenv("NOISE_GATE_CONF_THRESHOLD", "0.30"))
    
    # Parámetros de Scalping de Alta Frecuencia (Frenético)
    cycle_interval_seconds: float = float(os.getenv("CYCLE_INTERVAL_SECONDS", "0.35"))
    fast_scalp_mode: bool = os.getenv("FAST_SCALP_MODE", "true").lower() in ("true", "1", "yes")
    take_profit_pct: float = float(os.getenv("TAKE_PROFIT_PCT", "1.5"))
    stop_loss_pct: float = float(os.getenv("STOP_LOSS_PCT", "1.2"))
    scalp_ttl_seconds: float = float(os.getenv("SCALP_TTL_SECONDS", "18.0"))
    max_open_scalps: int = int(os.getenv("MAX_OPEN_SCALPS", "12"))
    order_size_usdc: float = float(os.getenv("SCALP_ORDER_SIZE_USDC", "15.0"))


@dataclass(frozen=True)
class MiroFishConfig:
    enabled: bool = os.getenv("MIROFISH_ENABLED", "true").lower() in ("true", "1", "yes")
    num_rounds: int = int(os.getenv("MIROFISH_ROUNDS", "2"))
    entropy_threshold: float = float(os.getenv("MIROFISH_ENTROPY_THRESHOLD", "0.55"))


@dataclass(frozen=True)
class GraphitiConfig:
    enabled: bool = os.getenv("GRAPHITI_ENABLED", "true").lower() in ("true", "1", "yes")
    max_facts: int = int(os.getenv("GRAPHITI_MAX_FACTS", "500"))
    conflict_threshold: float = float(os.getenv("GRAPHITI_CONFLICT_THRESHOLD", "0.65"))


@dataclass(frozen=True)
class DSPyConfig:
    enabled: bool = os.getenv("DSPY_ENABLED", "true").lower() in ("true", "1", "yes")
    max_exemplars: int = int(os.getenv("DSPY_MAX_EXEMPLARS", "4"))


@dataclass(frozen=True)
class AgentOpsConfig:
    enabled: bool = os.getenv("AGENTOPS_ENABLED", "true").lower() in ("true", "1", "yes")
    max_in_memory: int = int(os.getenv("AGENTOPS_MAX_IN_MEMORY", "150"))
    disk_flush: bool = os.getenv("AGENTOPS_DISK_FLUSH", "true").lower() in ("true", "1", "yes")


@dataclass(frozen=True)
class AppConfig:
    dry_run: bool = os.getenv("DRY_RUN", "true").lower() in ("true", "1", "yes")
    environment: str = os.getenv("ENVIRONMENT", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    telegram_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    telegram_chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "")

    hardware: HardwareConfig = HardwareConfig()
    arbiter: ArbiterConfig = ArbiterConfig()
    polymarket: PolymarketConfig = PolymarketConfig()
    risk: RiskConfig = RiskConfig()
    mirofish: MiroFishConfig = MiroFishConfig()
    graphiti: GraphitiConfig = GraphitiConfig()
    dspy: DSPyConfig = DSPyConfig()
    agentops: AgentOpsConfig = AgentOpsConfig()


# Instancia global de configuración
settings = AppConfig()

