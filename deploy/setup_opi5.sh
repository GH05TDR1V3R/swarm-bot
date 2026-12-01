#!/bin/bash
# ==============================================================================
# Script de aprovisionamiento de SWARM_BOT en Orange Pi 5 (Armbian / Ubuntu RK3588)
# ==============================================================================

set -e

echo "=== Configurando SWARM_BOT en Orange Pi 5 ==="

# Actualizar paquetes e instalar dependencias básicas de compilación y Python
sudo apt update
sudo apt install -y python3-pip python3-venv git htop lm-sensors build-essential libffi-dev

# Crear entorno virtual
if [ ! -d "venv" ]; then
    echo "Creando entorno virtual Python..."
    python3 -m venv venv
fi

# Instalar dependencias
echo "Instalando paquetes de requirements.txt..."
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

# Configurar archivo .env si no existe
if [ ! -f ".env" ]; then
    echo "Creando .env a partir de .env.example..."
    cp .env.example .env
    echo "[!] Recuerda editar .env con tus credenciales cuando desees operar en vivo."
fi

# Instalar servicio systemd opcionalmente
read -p "¿Deseas instalar SWARM_BOT como servicio del sistema (systemd)? [s/N]: " install_service
if [[ $install_service =~ ^[sSyY]$ ]]; then
    sudo cp deploy/swarm-bot.service /etc/systemd/system/swarm-bot.service
    sudo sed -i "s|/opt/swarm-bot|$(pwd)|g" /etc/systemd/system/swarm-bot.service
    sudo systemctl daemon-reload
    sudo systemctl enable swarm-bot.service
    echo "Servicio instalado y habilitado para arrancar al encender la Orange Pi 5."
    echo "Para iniciarlo ejecuta: sudo systemctl start swarm-bot"
    echo "Para ver logs en vivo ejecuta: sudo journalctl -u swarm-bot -f"
fi

echo "=== Instalación completada con éxito ==="
echo "Puedes probar la ejecución inmediata con: ./venv/bin/python main.py"

