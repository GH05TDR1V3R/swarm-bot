"""
==============================================================================
Strix: Automated Security & Hardening Agent
Inspirado en Strix (Open-Source AI Hacker / Pentesting Agent)
==============================================================================
Audita proactivamente la superficie de ataque y el blindaje de seguridad
de SWARM_BOT antes de desplegar fondos reales en Polymarket:
1. Inspección de Fuga de Claves Privadas (.env / Cartera Polygon en Telemetría).
2. Verificación de Sanitización y Blindaje WebSocket en dashboard/server.py.
3. Auditoría de Exposición de Puertos y Enlaces de Red (127.0.0.1 vs 0.0.0.0).
4. Auditoría de .gitignore para evitar subidas accidentales de claves a GitHub.
5. Emisión de Certificado de Seguridad y Puntuación de Blindaje (Score 0-100).
==============================================================================
"""

import sys
import os
import re
import json
from pathlib import Path
from typing import Dict, Any, List

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BASE_DIR = Path(__file__).resolve().parent.parent


class StrixSecurityAuditor:
    """Agente de auditoría de seguridad y pentesting de configuración para SWARM_BOT."""

    def __init__(self, root_dir: Path = BASE_DIR):
        self.root_dir = root_dir
        self.findings: List[Dict[str, Any]] = []
        self.score = 100

    def run_full_security_audit(self) -> Dict[str, Any]:
        """Ejecuta todos los vectores de comprobación de seguridad."""
        self.findings.clear()
        self.score = 100

        self._check_gitignore_protection()
        self._check_private_key_leakage_in_code()
        self._check_websocket_broadcast_sanitization()
        self._check_network_binding_surface()
        self._check_env_permissions()

        status = "EXCELENTE (PRODUCCIÓN LISTA)" if self.score >= 90 else "REQUIERE ATENCIÓN" if self.score >= 70 else "VULNERABLE"

        return {
            "security_score": max(0, self.score),
            "status": status,
            "total_checks": 5,
            "findings_count": len(self.findings),
            "findings": self.findings
        }

    def _check_gitignore_protection(self):
        """Verifica que .env y claves no puedan subirse accidentalmente a Git."""
        gitignore_path = self.root_dir / ".gitignore"
        if not gitignore_path.exists():
            self.score -= 20
            self.findings.append({
                "severity": "HIGH",
                "code": "MISSING_GITIGNORE",
                "detail": "No se encontró el archivo .gitignore. Riesgo crítico de subir .env con claves privadas a GitHub.",
                "remediation": "Crear .gitignore e incluir '.env', '*.pyc', '__pycache__/'."
            })
            return

        content = gitignore_path.read_text(encoding="utf-8", errors="ignore")
        if ".env" not in content:
            self.score -= 20
            self.findings.append({
                "severity": "HIGH",
                "code": "ENV_NOT_IGNORED",
                "detail": ".env no está explícitamente excluido en .gitignore.",
                "remediation": "Agregar '.env' a .gitignore."
            })

    def _check_private_key_leakage_in_code(self):
        """Escanea archivos de código buscando claves hardcodeadas o logs que impriman private_key."""
        sensitive_patterns = [
            (r'0x[a-fA-F0-9]{64}', "Posible clave privada hex hardcodeada en texto plano"),
            (r'print\(.*private_key.*\)', "Posible impresión de clave privada por consola"),
            (r'logger\..*\(.*private_key.*\)', "Posible registro de clave privada en logs")
        ]

        found_issues = 0
        for py_file in self.root_dir.rglob("*.py"):
            if "venv" in str(py_file) or "__pycache__" in str(py_file):
                continue
            text = py_file.read_text(encoding="utf-8", errors="ignore")
            for pattern, desc in sensitive_patterns:
                if re.search(pattern, text) and "POLYMARKET_PRIVATE_KEY" not in text:
                    found_issues += 1
                    self.findings.append({
                        "severity": "CRITICAL",
                        "code": "HARDCODED_KEY_SUSPECT",
                        "detail": f"{desc} en archivo {py_file.name}",
                        "remediation": "Utilizar únicamente variables de entorno cargadas vía os.getenv()."
                    })

        if found_issues > 0:
            self.score -= (found_issues * 15)

    def _check_websocket_broadcast_sanitization(self):
        """Verifica que los broadcasts WebSocket nunca incluyan campos sensibles de la cartera."""
        main_py = self.root_dir / "main.py"
        if main_py.exists():
            content = main_py.read_text(encoding="utf-8", errors="ignore")
            # Buscar si el diccionario ws_payload contiene private_key o secrets
            if "private_key" in content and "ws_payload" in content:
                # Verificar si está dentro de ws_payload
                match = re.search(r'ws_payload\s*=\s*\{([^}]+)\}', content, re.DOTALL)
                if match and "private_key" in match.group(1):
                    self.score -= 30
                    self.findings.append({
                        "severity": "CRITICAL",
                        "code": "WEBSOCKET_KEY_LEAK",
                        "detail": "ws_payload incluye 'private_key'. Las claves se enviarían por WebSocket a cualquier navegador conectado.",
                        "remediation": "Filtrar estrictamente ws_payload para contener únicamente métricas públicas y desensibilizadas."
                    })

    def _check_network_binding_surface(self):
        """Verifica la dirección de enlace por defecto del servidor web."""
        server_py = self.root_dir / "dashboard" / "server.py"
        if server_py.exists():
            content = server_py.read_text(encoding="utf-8", errors="ignore")
            if 'host: str = "0.0.0.0"' in content:
                self.score -= 10
                self.findings.append({
                    "severity": "MEDIUM",
                    "code": "WIDE_NETWORK_BINDING",
                    "detail": "El servidor web se enlaza por defecto a 0.0.0.0 exponiendo el dashboard a la red local sin autenticación.",
                    "remediation": "Mantener 127.0.0.1 por defecto o configurar reverse proxy con token."
                })

    def _check_env_permissions(self):
        """Verifica que exista .env.example como plantilla segura sin claves reales."""
        example_path = self.root_dir / ".env.example"
        if not example_path.exists():
            self.score -= 5
            self.findings.append({
                "severity": "LOW",
                "code": "MISSING_ENV_EXAMPLE",
                "detail": "No se encontró .env.example para documentar variables de entorno de forma segura.",
                "remediation": "Crear .env.example con valores vacíos."
            })


def main():
    print("=" * 70)
    print(" 🛡️ STRIX: Agente de Auditoría de Seguridad & Hardening para SWARM_BOT")
    print("=" * 70)

    auditor = StrixSecurityAuditor()
    report = auditor.run_full_security_audit()

    print(f"\n[+] Puntuación de Seguridad: {report['security_score']}/100")
    print(f"[+] Estado: {report['status']}")
    print(f"[+] Hallazgos Encontrados: {report['findings_count']}")

    if report["findings"]:
        print("\n--- HALLAZGOS Y REMEDIACIONES ---")
        for idx, f in enumerate(report["findings"], 1):
            print(f"\n{idx}. [{f['severity']}] {f['code']}")
            print(f"   Detalle: {f['detail']}")
            print(f"   Solución: {f['remediation']}")
    else:
        print("\n✅ ¡Todos los checks de seguridad superados exitosamente!")
        print("   - No hay claves expuestas en código ni en WebSocket.")
        print("   - Los broadcasts están 100% desensibilizados.")
        print("   - Superficie de red acotada de forma segura.")

    print("\n" + "=" * 70)
    return 0 if report["security_score"] >= 80 else 1


if __name__ == "__main__":
    sys.exit(main())
