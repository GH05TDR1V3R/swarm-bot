<p align="center">
  <img src="docs/images/banner.jpg" alt="SWARM BOT banner" width="100%">
</p>

<p align="center">
  <img src="docs/images/logo.png" alt="SWARM BOT logo" width="160">
</p>

# SWARM BOT

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Default: paper mode](https://img.shields.io/badge/default-paper%20mode-brightgreen.svg)](#safety)

High-frequency swarm intelligence for [Polymarket](https://polymarket.com) CLOB markets. A three-layer closed loop scans the book, debates each setup, and only then considers an order. **Paper mode is the default** (`DRY_RUN=true`).

A longer, step-by-step walkthrough lives in the [User Guide](docs/USER_GUIDE.md). Architecture notes are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Table of contents

- [Overview](#overview)
- [Features](#features)
- [Screenshots](#screenshots)
- [Architecture](#architecture)
- [How it works](#how-it-works)
- [Agents](#agents)
- [Project structure](#project-structure)
- [Requirements](#requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Dashboard](#dashboard)
- [Safety](#safety)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [Disclaimer](#disclaimer)

## Overview

SWARM BOT is a three-layer, closed-loop trading system. A sensory swarm of 300 agents scans thematic clusters and live order-book microstructure. A cognitive arbiter then debates, votes and vets each setup. Only signals that survive risk and execution gates can become an order.

It runs on ordinary Windows, macOS or Linux machines, and is also tuned for 24/7 use on an Orange Pi 5 (Rockchip RK3588S).

This software is for research and education. It is **not financial advice**. Live trading can lose money, including the entire balance of a funded wallet.

## Features

- Watches Polymarket markets through a public WebSocket market feed (no API key required for sensing).
- Filters weak or stale signals with a noise gate and exponential time decay.
- Reaches a Byzantine-fault-tolerant quorum across independent clusters, then runs a dialectical forecast (MiroFish) and a zero-context adversarial audit.
- Sizes and prices orders with Avellaneda–Stoikov reservation prices, a RUNE hard gate (spread and staleness), daily drawdown limits and a circuit breaker.
- Records every cycle in an AgentOps flight recorder and streams telemetry to a local web dashboard.
- Optional Groq / Ollama / Telegram integrations; all secret fields stay empty in `.env.example`.
- Hardware-aware concurrency on Orange Pi 5 (thermal throttle).

## Screenshots

Existing brand and dashboard artwork is already in the repository. None of these images contain wallets, balances or personal data.

<p align="center">
  <img src="docs/images/logo.png" alt="Queen-bee logo" width="180">
  &nbsp;
  <img src="assets/bee_worker_3d.png" alt="Worker-bee artwork" width="180">
</p>

| Sensory / reasoning | Execution | Vault motif |
| :---: | :---: | :---: |
| <img src="dashboard/capa2_brain_3d.png" alt="Cognitive layer icon" width="200"> | <img src="dashboard/capa3_clob_3d.png" alt="CLOB layer icon" width="200"> | <img src="dashboard/capa4_vault_3d.png" alt="Vault layer icon" width="200"> |

The live dashboard is a local web UI (Hive view and cockpit) at `http://127.0.0.1:8080`. Open it after you start `main.py`.

## Architecture

![How SWARM BOT works](docs/images/architecture.png)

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

A vector version of the original architecture diagram is in [docs/architecture.svg](docs/architecture.svg).

## How it works

![Signal pipeline and safety guards](docs/images/pipeline.png)

1. **Sense** — Layer 1 agents read the public Polymarket book and thematic clusters.
2. **Filter** — A noise gate and time decay drop weak or stale signals.
3. **Vote** — A BFT quorum across clusters must agree.
4. **Forecast** — MiroFish runs a short dialectical forecast.
5. **Audit** — An adversarial validator can veto the setup.
6. **Size** — The risk manager and RUNE gate apply spread, staleness, position and drawdown limits.
7. **Act** — The executor records a paper fill (`DRY_RUN=true`) or, only if you set `DRY_RUN=false`, places a live CLOB order.

## Agents

### Layer 1 — Sensory swarm (300 agents)

Weather (50), microstructure / order-flow imbalance (80), macro / policy (50), legal (40), niche markets (50) and geopolitics (30). They do not place orders.

### Layer 2 — Cognitive arbiter

Ingest and memory (Graphiti), dispute isolation and BFT quorum, MiroFish, an adversarial “devil’s advocate” audit, optional DSPy prompt optimisation, and an optional Grok / Groq / Ollama tie-break.

### Layer 3 — Execution

Avellaneda–Stoikov reservation prices, the RUNE hard gate, the risk manager and circuit breaker, and the CLOB adapter. This is the only layer that can submit an order, and only when paper mode is off.

## Project structure

```text
swarm-bot/
├── main.py                 # Closed-loop entry point
├── config.py               # Loads .env
├── .env.example            # Template — never commit a real .env
├── INICIAR_SWARM.bat
├── INICIAR_SWARM_BOT.bat
├── logo.png                # Queen-bee mark
├── test_closed_loop.py     # Offline tests for the closed loop
├── assets/                 # Brand artwork
├── core/                   # Shared primitives
├── layer1_sensory/
├── layer2_reasoning/
├── layer3_execution/
├── dashboard/              # Web UI, telemetry, AgentOps recorder
├── deploy/                 # systemd units, Orange Pi setup, Strix audit
└── docs/                   # Manual, architecture, infographics
```

## Requirements

- Python **3.10+**
- See [`requirements.txt`](requirements.txt): `aiohttp`, `python-dotenv`, `pydantic`, `psutil`, `rich`, optional `py-clob-client` and `web3` for live execution, optional `openai` for the xAI / Groq-style client.

## Installation

```bash
git clone https://github.com/GH05TDR1V3R/swarm-bot.git
cd swarm-bot
python -m venv venv
# Windows:  venv\Scripts\activate
# Linux / macOS:
# source venv/bin/activate
pip install -r requirements.txt
# Windows:  copy .env.example .env
cp .env.example .env
```

Keep `DRY_RUN=true` and leave secret fields empty until you are ready.

On Windows you can also double-click `INICIAR_SWARM_BOT.bat` from the project folder.

### Optional: Orange Pi 5 (or any systemd Linux host)

```bash
# Copy the project to (your install path) on the device, then:
chmod +x deploy/setup_opi5.sh
./deploy/setup_opi5.sh
```

The installer creates a virtualenv, copies `.env.example` to `.env` if needed, and can install `deploy/swarm-bot.service`. The unit file uses `/opt/swarm-bot` as a generic install path; the setup script rewrites it to the current directory. Do not bind the dashboard to a public interface without adding authentication.

## Configuration

All runtime settings come from environment variables loaded by `config.py`. See [`.env.example`](.env.example) for the full list. The important groups are:

| Group | Examples | Notes |
| --- | --- | --- |
| Mode | `DRY_RUN`, `ENVIRONMENT`, `LOG_LEVEL` | Keep `DRY_RUN=true` for paper trading |
| Hardware | `OPI5_THERMAL_ZONE`, `SWARM_SEMAPHORE_MAX` | Concurrency drops when temperature exceeds the limit |
| Arbiter | `ARBITER_ENGINE`, `OLLAMA_URL`, `GROQ_API_KEY` | `GROQ_API_KEY` is (your Groq API key); leave empty if unused |
| Polymarket | `POLYMARKET_PRIVATE_KEY`, `POLYMARKET_API_KEY`, `POLYMARKET_API_SECRET`, `POLYMARKET_API_PASSPHRASE`, `POLYMARKET_FUNDER_ADDRESS` | (your Polygon wallet private key) and CLOB credentials; leave empty in paper mode |
| Risk | `MAX_POSITION_SIZE_USDC`, `MAX_DAILY_DRAWDOWN_USDC`, scalp limits | Hard caps before any order is sized |
| Modules | `MIROFISH_ENABLED`, `GRAPHITI_ENABLED`, `DSPY_ENABLED`, `AGENTOPS_ENABLED` | Feature toggles |
| Alerts | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | (your Telegram bot token), (your Telegram chat ID) |

Never put real keys, wallet files or a filled `.env` in git.

## Usage

### Quick start

1. Install as above and keep `DRY_RUN=true`.
2. Run `python main.py` (or `INICIAR_SWARM_BOT.bat` on Windows).
3. Open [http://127.0.0.1:8080](http://127.0.0.1:8080).
4. Press Ctrl+C to stop (SIGINT / SIGTERM are handled).

### Command reference

| Command | What it does |
| --- | --- |
| `python main.py` | Starts the paper-trading closed loop and the local dashboard |
| `INICIAR_SWARM_BOT.bat` / `INICIAR_SWARM.bat` | Windows launchers for the same entry point |
| `python test_closed_loop.py` | Offline tests for the closed loop |
| `python deploy/security_strix_audit.py` | Local hardening / Strix-style audit |
| `./deploy/setup_opi5.sh` | Orange Pi / systemd install helper |

## Dashboard

Useful endpoints on the local dashboard (binds localhost by default):

- `http://127.0.0.1:8080/` — main Hive view
- `http://127.0.0.1:8080/cockpit` — single-page cockpit
- `http://127.0.0.1:8080/api/traces` — recent AgentOps traces
- `http://127.0.0.1:8080/api/security` — Strix hardening report

Do not expose the dashboard on a public network without authentication.

## Safety

Paper mode (`DRY_RUN=true`) is the default in both the code and `.env.example`. In paper mode the executor records a simulated fill and does not send a live order to the Polymarket CLOB.

Live mode is `DRY_RUN=false`. That can spend real USDC and requires CLOB credentials plus (your Polygon wallet private key). Read the risk manager and the CLOB adapter first. Daily drawdown limits and a circuit breaker still apply, but they are not a guarantee against losses.

## Troubleshooting

**The dashboard does not open.** Check that `main.py` is still running and visit `http://127.0.0.1:8080`, not a LAN IP, unless you changed the bind address on purpose.

**Import or dependency errors.** Activate the virtualenv and re-run `pip install -r requirements.txt`. Live CLOB libraries are only required for live execution.

**Nothing seems to trade.** That is expected in paper mode: you should see simulated fills and telemetry, not on-chain orders. Confirm `DRY_RUN=true` in `.env`.

**Orange Pi thermal throttle.** The hardware monitor lowers concurrency when the temperature zone exceeds your limit. Check `OPI5_THERMAL_ZONE` and logs.

**I need live trading.** Fill the Polymarket and wallet secrets in a private `.env`, understand the risk caps, then set `DRY_RUN=false`. You can lose money.

More walkthroughs: [User Guide](docs/USER_GUIDE.md).

## Roadmap

Possible next steps, not promises: tighter test coverage around the RUNE gate, a fully headless dashboard mode, and clearer paper-trade reports. Suggestions are welcome in issues or pull requests.

## Contributing

Issues and pull requests are welcome. Please do not commit `.env`, keys, wallets, logs or databases. Keep `DRY_RUN=true` as the default. Run `python test_closed_loop.py` before you open a PR.

## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 GH05TDR1V3R.

## Disclaimer

This project is research and educational software for prediction-market microstructure. It is **not** financial advice and **not** a guaranteed trading system. Paper trading is the default. Live trading can lose money, including the entire balance of the funded wallet. You are solely responsible for keys, funds, compliance and any orders placed by a configuration you enable. The authors and copyright holder accept no liability for losses, damages or misuse.
