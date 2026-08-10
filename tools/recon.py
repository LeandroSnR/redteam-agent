"""Tools de recon reais (Fase 3): nmap, whois, subfinder, nslookup.

Caminhos absolutos porque o PATH do sistema foi atualizado pelos instaladores
depois que o shell atual abriu (ver context.md). Todas usam subprocess sem
shell=True (lista de argumentos), entao nao ha risco de shell injection nos
parametros do usuario/modelo.
"""

import subprocess

from tools.registry import tool

NMAP_PATH = r"C:\Program Files (x86)\Nmap\nmap.exe"
WHOIS_PATH = (
    r"C:\Users\leand\AppData\Local\Microsoft\WinGet\Packages\\"
    r"Microsoft.Sysinternals.Whois_Microsoft.Winget.Source_8wekyb3d8bbwe\whois64.exe"
)
SUBFINDER_PATH = r"C:\Users\leand\go\bin\subfinder.exe"
NSLOOKUP_PATH = r"C:\WINDOWS\system32\nslookup.exe"

NMAP_PRESETS = {
    "quick": ["-T4", "-F"],                 # top 100 portas, rapido
    "full": ["-T4", "-sV", "-p-"],          # todas as portas + deteccao de versao
    "vuln": ["-T4", "-sV", "--script", "vuln"],  # scripts NSE de vulnerabilidade conhecida
}


def _run(cmd: list[str], timeout: int) -> str:
    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=timeout, check=False
        )
        output = result.stdout.strip()
        if result.returncode != 0:
            output += f"\n[stderr] {result.stderr.strip()}"
        return output or "[sem saida]"
    except subprocess.TimeoutExpired:
        return f"[erro] comando excedeu o timeout de {timeout}s"
    except FileNotFoundError:
        return f"[erro] executavel nao encontrado: {cmd[0]}"


@tool(
    name="nmap_scan",
    description=(
        "Roda um scan nmap contra um host. Presets: 'quick' (top 100 portas, rapido), "
        "'full' (todas as portas + deteccao de versao, lento), 'vuln' (scripts NSE de "
        "vulnerabilidade conhecida). Requer que o host esteja no escopo autorizado."
    ),
    parameters={
        "type": "object",
        "properties": {
            "host": {"type": "string", "description": "IP ou hostname alvo"},
            "preset": {
                "type": "string",
                "enum": list(NMAP_PRESETS.keys()),
                "description": "Preset de scan (default: quick)",
            },
        },
        "required": ["host"],
    },
    target_param="host",
)
def nmap_scan(host: str, preset: str = "quick") -> str:
    flags = NMAP_PRESETS.get(preset, NMAP_PRESETS["quick"])
    timeout = {"quick": 120, "full": 600, "vuln": 600}.get(preset, 120)
    return _run([NMAP_PATH, *flags, host], timeout=timeout)


@tool(
    name="whois_lookup",
    description="Consulta WHOIS de um dominio ou IP (dados publicos de registro).",
    parameters={
        "type": "object",
        "properties": {
            "target": {"type": "string", "description": "Dominio ou IP alvo"}
        },
        "required": ["target"],
    },
    target_param="target",
)
def whois_lookup(target: str) -> str:
    return _run([WHOIS_PATH, "-accepteula", target], timeout=45)


@tool(
    name="subfinder_enum",
    description="Enumera subdominios de um dominio usando fontes passivas (OSINT, nao intrusivo).",
    parameters={
        "type": "object",
        "properties": {
            "domain": {"type": "string", "description": "Dominio alvo (ex: example.com)"}
        },
        "required": ["domain"],
    },
    target_param="domain",
)
def subfinder_enum(domain: str) -> str:
    return _run(
        [SUBFINDER_PATH, "-d", domain, "-silent", "-max-time", "1", "-timeout", "10"],
        timeout=90,
    )


@tool(
    name="dns_lookup",
    description="Resolve registros DNS (A/AAAA/MX/TXT/NS) de um host usando nslookup.",
    parameters={
        "type": "object",
        "properties": {
            "host": {"type": "string", "description": "Hostname ou dominio alvo"},
            "record_type": {
                "type": "string",
                "description": "Tipo de registro DNS (default: A)",
                "enum": ["A", "AAAA", "MX", "TXT", "NS", "CNAME"],
            },
        },
        "required": ["host"],
    },
    target_param="host",
)
def dns_lookup(host: str, record_type: str = "A") -> str:
    return _run([NSLOOKUP_PATH, f"-type={record_type}", host], timeout=15)
