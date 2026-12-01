@echo off
title THE HIVE // SWARM_BOT - Polymarket Quantitative Engine
cd /d "%~dp0"
cls
echo =====================================================================
echo       [THE HIVE] SWARM_BOT - POLYMARKET SENSORY & CLOB ENGINE
echo =====================================================================
echo  [+] Verificando entorno Python...
echo  [+] Abriendo Dashboard Web en http://127.0.0.1:8080...
start "" http://127.0.0.1:8080
echo  [+] Ejecutando The Hive Swarm Intelligence...
echo =====================================================================
echo.
python main.py
pause
