# SWARM_BOT

High-frequency swarm intelligence for [Polymarket](https://polymarket.com) CLOB markets.

SWARM_BOT is a three-layer, closed-loop trading system. A sensory swarm of 300 agents scans thematic clusters and live order-book microstructure. A cognitive arbiter then debates, votes and vets each setup. Only signals that survive risk and execution gates can become an order. The default mode is paper trading (`DRY_RUN=true`).

It runs on ordinary Windows, macOS or Linux machines, and is also tuned for 24/7 use on an Orange Pi 5 (Rockchip RK3588S).

## What it does

- Watches Polymarket markets through a public WebSocket market feed (no API key required for sensing).
- Filters weak or stale signals with a noise gate and exponential time decay.
- Reaches a Byzantine-fault-tolerant quorum across independent clusters, then runs a dialectical forecast (MiroFish) and a zero-context adversarial audit.
- Sizes and prices orders with Avellaneda-Stoikov reservation prices, a RUNE hard gate (spread and staleness), daily drawdown limits and a circuit breaker.
- Records every cycle in an AgentOps flight recorder and streams telemetry to a local web dashboard.

## Architecture

The system is a closed loop that repeats several times per second in fast-scalp mode (default interval: 0.35s).

```mermaid
flowchart TD
    subgraph L1["Layer 1 — Sensory swarm"]
        W["Weather (50)"]
        M["Microstructure / OFI (80)"]
        MC["Macro / policy (50)"]
        L["Legal (40)"]
        N["Niche markets (50)"]
        G["Geopolitics (30)"]
    end

    PMWS["Polymarket public CLOB WebSocket"]
    HW["Hardware monitor<br/>thermal throttle"]
    NG["Noise gate"]
    TKG["Graphiti temporal knowledge graph"]

    subgraph L2["Layer 2 — Cognitive arbiter"]
        direction TB
        P1["1. Ingest and memory"]
        P2["2. Dispute isolation and BFT quorum"]
        P3["3. Synthesis and MiroFish dialectic"]
        P4["4. Devil's Advocate audit"]
        P5["5. Inference: BUY / SELL / PASS"]
        P1 --> P2 --> P3 --> P4 --> P5
    end

    subgraph L3["Layer 3 — Execution"]
        RG["RUNE hard gate"]
        AS["Avellaneda-Stoikov pricing"]
        RM["Risk manager and circuit breaker"]
        EX["CLOB engine<br/>paper trading or live"]
        RG --> AS --> RM --> EX
    end

    OBS["AgentOps flight recorder"]
    UI["Local dashboard and console<br/>http://127.0.0.1:8080"]

    PMWS --> M
    HW --> L1
    L1 --> NG
    L1 --> TKG
    NG --> L2
    TKG -.-> L2
    P5 --> OBS
    P5 -->|"BUY or SELL"| L3
    P5 -->|"PASS / veto"| OBS
    L3 --> OBS
    OBS --> UI
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and the system infographic at [docs/architecture.svg](docs/architecture.svg) for a deeper walkthrough.

## Agents and how they interact

### Layer 1 — Sensory swarm (300 agents)

`Layer1SwarmOrchestrator` builds six thematic clusters and runs them concurrently under a semaphore. Hardware telemetry can lower that concurrency if the SoC gets too hot.

| Cluster | Agents | Role |
| --- | ---: | --- |
| Weather | 50 | Environmental / climate event pressure |
| Microstructure | 80 | Live Polymarket book depth and order-flow imbalance (OFI) |
| Macro | 50 | Policy and macro catalysts |
| Legal | 40 | Regulatory and judicial timelines |
| Niche | 50 | Long-tail Polymarket markets |
| Geopolitics | 30 | Global news and geopolitical shocks |

Each `SensorAgent` emits a `FastSignal` (`bias` from -1 to +1, `confidence` from 0 to 1, cluster half-life). The noise gate drops signals that are too weak or too old. Only actionable signals are handed to Layer 2.

Thematic clusters other than microstructure currently use lightweight local simulation so the closed loop can run without paid data APIs. Microstructure agents read the public Polymarket book when the live feed is connected, and fall back to a coherent synthetic book otherwise.

### Layer 2 — Cognitive arbiter

`CognitiveSwarmArbiter` runs a five-phase pipeline:

1. **Ingest and memory.** Signals are stored in a Graphiti-style temporal knowledge graph. Contradictory facts invalidate older ones immediately instead of fading slowly. Causal links can propagate bias across clusters.
2. **Dispute and BFT quorum.** The dispute engine measures tension between bullish and bearish clusters. The BFT engine requires agreement from enough fresh clusters and ignores stale ones. High tension or a failed quorum produces a PASS veto.
3. **Synthesis and MiroFish.** Six debate personas (hawk, skeptic, macro strategist, legal analyst, risk sentinel, niche hunter) argue in a short dialectical tournament. High entropy (disagreement) vetoes the trade.
4. **Devil's Advocate.** A zero-context adversarial validator attacks the setup on spread-versus-edge friction, book depth, slippage and staleness.
5. **Inference.** The default engine is a local Bayesian decision (`ARBITER_ENGINE=bayesian`). You can switch to a local Ollama model or the Groq free tier. A DSPy-style exemplar bank calibrates the prompt and records outcomes for later cycles.

`grok_arbiter.py` is only a compatibility alias for the same arbiter.

### Layer 3 — Execution

`PolymarketExecutionEngine` never sends an order until it clears:

- the **RUNE hard gate** (maximum spread and maximum quote age)
- **Avellaneda-Stoikov** reservation price and optimal half-spread
- the **risk manager** (position size, daily drawdown, circuit breaker)
- scalp limits (take-profit, stop-loss, time-to-live, max open scalps)

With `DRY_RUN=true` (the default), fills are simulated. Live mode needs CLOB credentials in `.env` and is still behind an explicit hook in the execution engine.

### Observability and safety

- `AgentOpsFlightRecorder` writes a per-cycle forensic trace (in memory and, optionally, to `dashboard/telemetry_events.jsonl`).
- `dashboard/server.py` serves the Hive UI and a cockpit view, and broadcasts telemetry over a WebSocket bound to `127.0.0.1` by default.
- `deploy/security_strix_audit.py` checks `.gitignore` coverage, obvious key leakage, WebSocket sanitization and bind address.

## Folder structure

```text
swarm-bot/
├── main.py                 # Process entry point and closed-loop cycle
├── config.py               # All settings loaded from environment variables
├── requirements.txt
├── .env.example            # Variable names and safe placeholders only
├── INICIAR_SWARM.bat       # Windows launcher (uses the script directory)
├── INICIAR_SWARM_BOT.bat
├── test_closed_loop.py     # Offline tests for the closed loop
├── assets/                 # Brand artwork
├── core/                   # Shared primitives
│   ├── signal.py
│   ├── math_engine.py
│   ├── risk_manager.py
│   ├── hardware_monitor.py
│   ├── polymarket_live_feed.py
│   ├── bft_quorum.py
│   └── temporal_knowledge_graph.py
├── layer1_sensory/         # 300-agent sensory swarm
├── layer2_reasoning/       # Arbiter, MiroFish, DSPy, adversarial validator
├── layer3_execution/       # RUNE gate and CLOB engine
├── dashboard/              # Web UI, telemetry, AgentOps recorder
├── deploy/                 # systemd units, Orange Pi setup, Strix audit
└── docs/                   # Architecture guide and infographic
```

## Setup

Python 3.10 or newer is recommended.

```bash
# 1. Clone the repository into (your personal path)
git clone https://github.com/GH05TDR1V3R/swarm-bot.git
cd swarm-bot

# 2. Create a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate
# Linux / macOS
# source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your local config
# Windows:  copy .env.example .env
# Linux / macOS:
cp .env.example .env
```

Leave `.env` secrets empty and keep `DRY_RUN=true` until you are ready to trade with real funds.

On Windows you can also start the bot with `INICIAR_SWARM_BOT.bat` from the project folder. The dashboard opens at `http://127.0.0.1:8080` (localhost).

### Optional: Orange Pi 5 (or any systemd Linux host)

```bash
# Copy the project to (your install path) on the device, then:
chmod +x deploy/setup_opi5.sh
./deploy/setup_opi5.sh
```

The installer creates a virtualenv, copies `.env.example` to `.env` if needed, and can install `deploy/swarm-bot.service`. The unit file uses `/opt/swarm-bot` as a generic install path; the setup script rewrites it to the current directory. Do not bind the dashboard to a public interface without adding authentication.

## Configuration

All runtime settings come from environment variables loaded by `config.py`. See `.env.example` for the full list. The important groups are:

| Group | Examples | Notes |
| --- | --- | --- |
| Mode | `DRY_RUN`, `ENVIRONMENT`, `LOG_LEVEL` | Keep `DRY_RUN=true` for paper trading |
| Hardware | `OPI5_THERMAL_ZONE`, `SWARM_SEMAPHORE_MAX` | Concurrency drops when temperature exceeds the limit |
| Arbiter | `ARBITER_ENGINE`, `OLLAMA_URL`, `GROQ_API_KEY` | `GROQ_API_KEY` is (your Groq API key); leave empty if unused |
| Polymarket | `POLYMARKET_PRIVATE_KEY`, `POLYMARKET_API_KEY`, `POLYMARKET_API_SECRET`, `POLYMARKET_API_PASSPHRASE`, `POLYMARKET_FUNDER_ADDRESS` | (your Polygon wallet private key), (your Polymarket CLOB API key), (your Polymarket CLOB API secret), (your Polymarket CLOB API passphrase), (your Polygon wallet address) |
| Risk | `MAX_POSITION_SIZE_USDC`, `MAX_DAILY_DRAWDOWN_USDC`, scalp limits | Hard caps before any order is sized |
| Modules | `MIROFISH_ENABLED`, `GRAPHITI_ENABLED`, `DSPY_ENABLED`, `AGENTOPS_ENABLED` | Feature toggles |
| Alerts | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | (your Telegram bot token), (your Telegram chat ID) |

Never put real keys, wallet files or a filled `.env` in git.

## Usage

```bash
# Paper-trading closed loop + local dashboard
python main.py
```

Useful endpoints on the local dashboard:

- `http://127.0.0.1:8080/` — main Hive view
- `http://127.0.0.1:8080/cockpit` — single-page cockpit
- `http://127.0.0.1:8080/api/traces` — recent AgentOps traces
- `http://127.0.0.1:8080/api/security` — Strix hardening report

Offline checks:

```bash
python test_closed_loop.py
python deploy/security_strix_audit.py
```

Press Ctrl+C to stop the swarm cleanly (SIGINT / SIGTERM are handled).

## Disclaimer

This project is research and educational software for prediction-market microstructure. It is **not** financial advice and **not** a guaranteed trading system. Paper trading is the default. Live trading can lose money, including the entire balance of the funded wallet. You are solely responsible for keys, funds, compliance and any orders placed by a configuration you enable. The authors and copyright holder accept no liability for losses, damages or misuse.

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 GH05TDR1V3R.
