@echo off
title SWARM_BOT - The Hive Launcher
color 0E

echo ==============================================================================
echo                 SWARM_BOT // THE HIVE (300 SENSORY BEES)
echo               Polymarket CLOB + Grok Arbiter + Avellaneda-Stoikov
echo ==============================================================================
echo.
echo Iniciando enjambre y servidor web en http://127.0.0.1:8080 ...
echo Presiona Ctrl+C en cualquier momento para detener el bot.
echo.

cd /d "%~dp0"
python main.py

pause

