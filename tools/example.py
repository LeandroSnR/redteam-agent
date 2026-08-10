"""Tool de exemplo para validar o scope guard (Fase 2).

Sera substituida por tools/recon.py de verdade na Fase 3.
"""

from tools.registry import tool


@tool(
    name="ping_host",
    description="Verifica (de forma simulada) se um host esta ativo. Tool de teste para validar o scope guard.",
    parameters={
        "type": "object",
        "properties": {
            "host": {"type": "string", "description": "IP ou hostname alvo"}
        },
        "required": ["host"],
    },
    target_param="host",
)
def ping_host(host: str) -> str:
    return f"[SIMULADO] {host} respondeu ao ping (tool de teste, sem execucao real ainda)."
