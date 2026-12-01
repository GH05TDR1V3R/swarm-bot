# SWARM_BOT architecture

This document describes how the published source is structured and how a single closed-loop cycle flows through the agents. For a one-page visual summary, see [architecture.svg](architecture.svg).

## Design goals

- Run a high-frequency sensing and decision loop on modest hardware, including an Orange Pi 5.
- Keep secrets out of source code. Credentials are read only from environment variables.
- Prefer a local, zero-cost arbiter (`bayesian`) so the loop can run without a paid LLM.
- Fail closed: if quorum, dialectic, adversarial audit, execution gate or risk checks fail, the action is `PASS`.
- Default to paper trading.

## Process topology

`main.py` starts one process that owns the loop:

1. `HardwareMonitor` reads CPU, RAM and SoC temperature (Linux thermal zone, with a psutil fallback).
2. `PolymarketLiveFeed` connects to the public CLOB market WebSocket and caches top-of-book depth.
3. `Layer1SwarmOrchestrator` runs 300 sensory agents under a concurrency semaphore.
4. `CognitiveSwarmArbiter` turns surviving signals into a `SwarmVerdict`.
5. `PolymarketExecutionEngine` may place or close a scalp, still in simulation unless live credentials and `DRY_RUN=false` are set.
6. `AgentOpsFlightRecorder` stores a forensic trace of the cycle.
7. Console telemetry and the aiohttp dashboard (bound to `127.0.0.1:8080` by default) display the same snapshot.

The live feed and dashboard run in the background for the life of the process. The sensing-reasoning-execution cycle sleeps `CYCLE_INTERVAL_SECONDS` (0.35s in fast-scalp mode, otherwise 2.5s).

## Layer 1 in detail

`layer1_sensory/swarm_orchestrator.py` constructs the swarm once:

- 50 weather agents
- 80 microstructure agents, mapped onto the live book cache
- 50 macro agents
- 40 legal agents
- 50 niche-market agents
- 30 geopolitics agents

Each agent returns a `FastSignal`. Cluster half-lives in `core/signal.py` make microstructure decay in seconds and slower themes last minutes to an hour. `is_actionable()` is the noise gate used by the orchestrator.

Microstructure agents compute order-flow imbalance with `QuantMathEngine.calculate_ofi`. Other clusters currently emit simulated biases so the pipeline can be exercised without external scrapers. Endpoint strings in the orchestrator are generic feed placeholders, not personal services.

## Layer 2 in detail

`layer2_reasoning/swarm_arbiter.py` is the closed-loop brain.

```mermaid
sequenceDiagram
    participant L1 as Sensory swarm
    participant TKG as Temporal knowledge graph
    participant BFT as Dispute engine + BFT quorum
    participant MF as MiroFish sandbox
    participant ADV as Devil's Advocate
    participant INF as Inference engine
    participant L3 as Execution engine

    L1->>TKG: Ingest cluster facts
    L1->>BFT: Actionable signals
    TKG-->>BFT: Causal context
    alt High tension or no quorum
        BFT-->>INF: Veto / PASS
    else Quorum reached
        BFT->>MF: Compressed state
        alt Entropy above threshold
            MF-->>INF: Veto / PASS
        else Converged forecast
            MF->>ADV: Candidate BUY or SELL
            alt Audit fails
                ADV-->>INF: Veto / PASS
            else Audit passes
                ADV->>INF: Confirmed setup
                INF->>L3: Verdict BUY or SELL
            end
        end
    end
```

Supporting modules:

- `core/bft_quorum.py` — dispute isolation and Byzantine quorum.
- `core/temporal_knowledge_graph.py` — facts with validity windows and active invalidation.
- `layer2_reasoning/mirofish_forecaster.py` — six-persona dialectical tournament, emergent probability and dispersion entropy.
- `layer2_reasoning/adversarial_validator.py` — spread friction, depth, slippage, staleness.
- `layer2_reasoning/dspy_optimizer.py` — exemplar bank and compiled system prompt for optional LLM engines.

Inference engines:

| `ARBITER_ENGINE` | Behavior |
| --- | --- |
| `bayesian` (default) | Local probabilistic decision using bias, synergy, quorum and MiroFish |
| `ollama` | Local HTTP call to `OLLAMA_URL` (default `http://127.0.0.1:11434`) |
| `groq_free` | Groq Chat Completions API; requires `GROQ_API_KEY` (your Groq API key) |

## Layer 3 in detail

`layer3_execution/polymarket_clob.py` applies deterministic gates before any fill:

1. Skip `PASS` / `HOLD` verdicts and respect `MAX_OPEN_SCALPS`.
2. Reject stale or wide markets (RUNE hard gate).
3. Compute a reservation price and half-spread (Avellaneda-Stoikov).
4. Ask `RiskManager` for an approved USDC size. A tripped daily-drawdown breaker blocks new risk until the next UTC day.
5. Simulate the fill, or, if live mode is enabled, call the CLOB client hook.
6. On later cycles, `manage_open_scalps()` closes positions on take-profit, stop-loss or TTL.

Live credentials (`POLYMARKET_PRIVATE_KEY` and the CLOB API trio) must come from the environment. Placeholder or empty keys keep the engine in simulation.

## Data and network surface

- Dashboard and WebSocket default to localhost (`127.0.0.1`). Binding to `0.0.0.0` would expose an unauthenticated UI on the local network; the Strix audit flags that configuration.
- AgentOps may append JSONL traces under `dashboard/telemetry_events.jsonl`. That file is gitignored and is not part of a published snapshot.
- No wallet files or session stores are included in this repository.

## Configuration map

`config.py` is the only settings module. It loads `.env` from the project root, then exposes frozen dataclasses for hardware, arbiter, Polymarket, risk, MiroFish, Graphiti, DSPy and AgentOps. Application code should keep reading from `settings` rather than hard-coding hostnames, paths or secrets.

## What is intentionally not in this tree

The published copy excludes local secrets, runtime traces, virtualenvs, caches and internal scratch notes. Thematic HTTP feeds beyond the public Polymarket market channel are stubbed; replacing those stubs with real connectors is left to operators of their own deployments.
