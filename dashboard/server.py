"""
Servidor Web Asíncrono para el Dashboard de SWARM_BOT.
Sirve la interfaz web y transmite eventos en vivo vía WebSockets a los navegadores conectados.
"""

import json
import logging
from pathlib import Path
from aiohttp import web

logger = logging.getLogger("DashboardServer")

STATIC_DIR = Path(__file__).resolve().parent
HTML_FILE = STATIC_DIR / "index.html"

LOGO_FILE = STATIC_DIR / "logo.png"
FAVICON_FILE = STATIC_DIR / "favicon.ico"
BEE_3D_FILE = STATIC_DIR / "bee_worker_3d.png"
BEE_SMALL_FILE = STATIC_DIR / "bee_worker_small.png"

# Conexiones WebSocket activas
active_websockets = set()


COCKPIT_FILE = STATIC_DIR / "cockpit.html"


async def handle_index(request):
    """Sirve la página HTML del dashboard principal."""
    if HTML_FILE.exists():
        return web.FileResponse(HTML_FILE)
    return web.Response(text="Dashboard index.html no encontrado.", status=404)


async def handle_cockpit(request):
    """Sirve la página Cockpit 1-Página con el globo 3D en el centro."""
    if COCKPIT_FILE.exists():
        return web.FileResponse(COCKPIT_FILE)
    return web.Response(text="Cockpit cockpit.html no encontrado.", status=404)


async def handle_logo(request):
    """Sirve el logo de la abeja reina robótica."""
    if LOGO_FILE.exists():
        return web.FileResponse(LOGO_FILE)
    return web.Response(status=404)


async def handle_favicon(request):
    """Sirve el favicon del dashboard."""
    if FAVICON_FILE.exists():
        return web.FileResponse(FAVICON_FILE)
    return web.Response(status=404)


async def handle_bee_3d(request):
    """Sirve el sprite 3D de la abeja obrera robótica."""
    if BEE_3D_FILE.exists():
        return web.FileResponse(BEE_3D_FILE)
    return web.Response(status=404)


async def handle_bee_small(request):
    """Sirve el sprite optimizado de la abeja obrera para el radar."""
    if BEE_SMALL_FILE.exists():
        return web.FileResponse(BEE_SMALL_FILE)
    elif BEE_3D_FILE.exists():
        return web.FileResponse(BEE_3D_FILE)
    return web.Response(status=404)


CAPA2_3D_FILE = STATIC_DIR / "capa2_brain_3d.png"
CAPA3_3D_FILE = STATIC_DIR / "capa3_clob_3d.png"
CAPA4_3D_FILE = STATIC_DIR / "capa4_vault_3d.png"


async def handle_capa2_3d(request):
    """Sirve el icono 3D para Capa 2 (Cerebro Cuántico)."""
    if CAPA2_3D_FILE.exists():
        return web.FileResponse(CAPA2_3D_FILE)
    return web.Response(status=404)


async def handle_capa3_3d(request):
    """Sirve el icono 3D para Capa 3 (Cubo CLOB Polymarket)."""
    if CAPA3_3D_FILE.exists():
        return web.FileResponse(CAPA3_3D_FILE)
    return web.Response(status=404)


async def handle_capa4_3d(request):
    """Sirve el icono 3D para Capa 4 (Cofre / Bóveda Cripto)."""
    if CAPA4_3D_FILE.exists():
        return web.FileResponse(CAPA4_3D_FILE)
    return web.Response(status=404)



async def handle_ws(request):
    """Canal WebSocket bidireccional en tiempo real."""
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    active_websockets.add(ws)
    logger.info(f"Nuevo cliente WebSocket conectado. Total clientes: {len(active_websockets)}")

    try:
        async for msg in ws:
            pass  # Listo para recibir comandos desde el navegador si se implementan
    finally:
        active_websockets.discard(ws)
        logger.info(f"Cliente WebSocket desconectado. Total clientes: {len(active_websockets)}")
    return ws


# Últimas posiciones transmitidas
latest_positions = []


async def broadcast_telemetry(payload: dict):
    """Difunde datos de telemetría a todos los navegadores conectados."""
    global latest_positions
    if "positions" in payload:
        latest_positions = payload["positions"]

    if not active_websockets:
        return
    msg = json.dumps(payload)
    dead_sockets = set()
    for ws in list(active_websockets):
        try:
            await ws.send_str(msg)
        except Exception:
            dead_sockets.add(ws)
    active_websockets.difference_update(dead_sockets)


from dashboard.agentops_recorder import flight_recorder
from deploy.security_strix_audit import StrixSecurityAuditor


async def handle_traces(request):
    """API REST para recuperar trazas recientes de AgentOps."""
    traces = flight_recorder.get_recent_traces(limit=30)
    return web.json_response(traces)


async def handle_summary(request):
    """API REST para el resumen de observabilidad y grabador de vuelo."""
    summary = flight_recorder.get_summary()
    return web.json_response(summary)


async def handle_security(request):
    """API REST para la auditoría de seguridad Strix."""
    auditor = StrixSecurityAuditor()
    report = auditor.run_full_security_audit()
    return web.json_response(report)


async def handle_positions(request):
    """API REST para consultar las posiciones abiertas en cartera."""
    return web.json_response({"positions": latest_positions, "count": len(latest_positions)})


def create_dashboard_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/", handle_index)
    app.router.add_get("/cockpit", handle_cockpit)
    app.router.add_get("/cockpit.html", handle_cockpit)
    app.router.add_get("/single", handle_cockpit)
    app.router.add_get("/logo.png", handle_logo)
    app.router.add_get("/favicon.ico", handle_favicon)
    app.router.add_get("/bee_worker_3d.png", handle_bee_3d)
    app.router.add_get("/bee_worker_small.png", handle_bee_small)
    app.router.add_get("/logo-abeja-robot-3d.png", handle_bee_3d)
    app.router.add_get("/capa2_brain_3d.png", handle_capa2_3d)
    app.router.add_get("/capa3_clob_3d.png", handle_capa3_3d)
    app.router.add_get("/capa4_vault_3d.png", handle_capa4_3d)
    app.router.add_get("/ws", handle_ws)
    app.router.add_get("/api/traces", handle_traces)
    app.router.add_get("/api/summary", handle_summary)
    app.router.add_get("/api/security", handle_security)
    app.router.add_get("/api/positions", handle_positions)
    return app


async def start_dashboard_server(host: str = "127.0.0.1", port: int = 8080) -> web.AppRunner:
    """Arranca el servidor web integrado de forma no bloqueante dentro del loop asyncio de main.py."""
    app = create_dashboard_app()
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host, port)
    await site.start()
    logger.info(f"🚀 Dashboard Web disponible en: http://{host}:{port}")
    return runner
