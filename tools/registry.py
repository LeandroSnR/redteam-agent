"""Registro de tools + scope guard.

Toda tool que toca um alvo real deve declarar `target_param` no decorator
`@tool`. O dispatch valida esse alvo contra config/scope.yaml ANTES de
executar a funcao — nenhuma tool decide por conta propria se o alvo esta
autorizado.
"""

import ipaddress
from pathlib import Path

import yaml

SCOPE_PATH = Path(__file__).parent.parent / "config" / "scope.yaml"

_REGISTRY: dict[str, dict] = {}


def tool(name: str | None = None, description: str = "", parameters: dict | None = None,
         target_param: str | None = None):
    """Decorator que registra uma funcao Python como tool do agente.

    target_param: nome do parametro que contem o alvo (host/domain/IP) a ser
    validado contra o scope antes de executar. None se a tool nao toca alvo
    nenhum (ex: leitura de arquivo local).
    """

    def decorator(fn):
        tool_name = name or fn.__name__
        _REGISTRY[tool_name] = {
            "fn": fn,
            "target_param": target_param,
            "schema": {
                "type": "function",
                "function": {
                    "name": tool_name,
                    "description": description,
                    "parameters": parameters or {"type": "object", "properties": {}, "required": []},
                },
            },
        }
        return fn

    return decorator


def load_scope() -> dict:
    if not SCOPE_PATH.exists():
        return {"allowed_targets": [], "allowed_domains": []}
    data = yaml.safe_load(SCOPE_PATH.read_text(encoding="utf-8")) or {}
    return {
        "allowed_targets": data.get("allowed_targets") or [],
        "allowed_domains": data.get("allowed_domains") or [],
    }


def _is_ip(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def is_in_scope(target: str) -> bool:
    scope = load_scope()
    targets = scope["allowed_targets"]
    domains = scope["allowed_domains"]

    if _is_ip(target):
        for entry in targets:
            try:
                if ipaddress.ip_address(target) in ipaddress.ip_network(entry, strict=False):
                    return True
            except ValueError:
                continue
        return False

    if target in targets:
        return True
    for entry in domains:
        if target == entry or target.endswith("." + entry):
            return True
    return False


def get_tool_schemas() -> list[dict]:
    return [entry["schema"] for entry in _REGISTRY.values()]


def dispatch(name: str, arguments: dict) -> str:
    if name not in _REGISTRY:
        return f"erro: tool desconhecida '{name}'"

    entry = _REGISTRY[name]
    target_param = entry["target_param"]

    if target_param:
        target = arguments.get(target_param)
        if not target:
            return f"erro: parametro de alvo '{target_param}' ausente na chamada"
        if not is_in_scope(target):
            return (
                f"BLOQUEADO: alvo '{target}' fora do escopo autorizado "
                f"(veja config/scope.yaml). Acao recusada pelo scope guard."
            )

    try:
        return entry["fn"](**arguments)
    except Exception as e:
        return f"erro ao executar tool '{name}': {e}"
