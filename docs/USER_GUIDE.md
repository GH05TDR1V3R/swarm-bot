# SWARM BOT user guide

This is the longer manual. The short version, badges and diagrams are in the root [README](../README.md).

## 1. What you will have after setup

- A Python virtual environment with the dependencies from `requirements.txt`
- A private `.env` file copied from `.env.example`, with `DRY_RUN=true`
- The closed loop running from `main.py`
- A local dashboard at [http://127.0.0.1:8080](http://127.0.0.1:8080)

You do **not** need Polymarket API keys or a wallet to explore paper mode.

## 2. Install, step by step

### Windows

1. Install [Python 3.10+](https://www.python.org/downloads/) and tick “Add Python to PATH”.
2. Open a terminal in the project folder (or clone it first):

   ```bash
   git clone https://github.com/GH05TDR1V3R/swarm-bot.git
   cd swarm-bot
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   ```

3. Open `.env` in a text editor. Leave secrets empty. Confirm `DRY_RUN=true`.
4. Start the bot with `python main.py` or by double-clicking `INICIAR_SWARM_BOT.bat`.
5. In your browser, open `http://127.0.0.1:8080`.

### Linux or macOS

```bash
git clone https://github.com/GH05TDR1V3R/swarm-bot.git
cd swarm-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python main.py
```

Then open `http://127.0.0.1:8080`.

### Orange Pi 5 / systemd

Copy the tree to the board, then:

```bash
chmod +x deploy/setup_opi5.sh
./deploy/setup_opi5.sh
```

The script creates a virtualenv, copies `.env.example` if needed, and can install `deploy/swarm-bot.service` and `deploy/swarm-dashboard.service`. The generic install path in the unit file is `/opt/swarm-bot`; the setup script rewrites it to the current directory. Keep the dashboard off the public internet unless you add authentication.

## 3. First paper-mode session

1. Start `python main.py` and leave it running.
2. Open the Hive view, then `/cockpit`.
3. Watch traces at `/api/traces`. You should see cycles even when no trade is proposed.
4. When you are done, press Ctrl+C in the terminal. The process handles SIGINT / SIGTERM.

If you want an offline check without the live book:

```bash
python test_closed_loop.py
python deploy/security_strix_audit.py
```

## 4. Configuration in more detail

`config.py` loads `.env`. Groups you will actually touch:

- **Mode:** `DRY_RUN`, `ENVIRONMENT`, `LOG_LEVEL`.
- **Loop:** cycle interval and scalp limits (see the comments in `.env.example`).
- **Hardware:** `OPI5_THERMAL_ZONE`, `OPI5_TEMP_LIMIT_CELSIUS`, semaphore sizes. On a PC you can ignore these.
- **Arbiter:** `ARBITER_ENGINE`, `BFT_QUORUM_THRESHOLD`, `OLLAMA_URL`, `OLLAMA_MODEL`, `GROQ_API_KEY` (your Groq API key).
- **Polymarket (live only):** `POLYMARKET_PRIVATE_KEY` (your Polygon wallet private key), `POLYMARKET_API_KEY`, `POLYMARKET_API_SECRET`, `POLYMARKET_API_PASSPHRASE`, `POLYMARKET_FUNDER_ADDRESS` (your Polygon wallet address).
- **Risk:** `MAX_POSITION_SIZE_USDC`, `MAX_DAILY_DRAWDOWN_USDC`, take-profit / stop-loss / TTL.
- **Modules:** `MIROFISH_ENABLED`, `GRAPHITI_ENABLED`, `DSPY_ENABLED`, `AGENTOPS_ENABLED`.
- **Telegram:** `TELEGRAM_BOT_TOKEN` (your Telegram bot token), `TELEGRAM_CHAT_ID` (your Telegram chat ID).

Never commit a filled `.env`.

## 5. Moving to live trading (optional, high risk)

Only do this if you understand the CLOB adapter, fees, and the risk manager.

1. Keep a backup of a paper-mode `.env`.
2. Fill the Polymarket and wallet fields in a private `.env`.
3. Double-check position and daily-drawdown caps.
4. Set `DRY_RUN=false`.
5. Start with a tiny cap. You can lose money, including the whole wallet.

## 6. Troubleshooting

| Symptom | What to try |
| --- | --- |
| `python` not found | Use `python3`, or reinstall Python and tick PATH on Windows |
| Module not found | Activate `venv` and `pip install -r requirements.txt` |
| Dashboard connection refused | Confirm `main.py` is running; use `127.0.0.1`, not `0.0.0.0` |
| No live orders | Expected when `DRY_RUN=true` |
| Bot slows down on Orange Pi | Check thermal logs and `OPI5_TEMP_LIMIT_CELSIUS` |

## 7. Disclaimer

SWARM BOT is experimental software, provided under the MIT License, as is. It is not financial advice. Paper mode is the default. You are responsible for keys, funds, the law in your jurisdiction, and any configuration you enable.
