"""Client fino em cima do pacote `ollama` para o chat do agente."""

from pathlib import Path

import ollama

MODEL = "qwen3:8b"
SYSTEM_PROMPT_PATH = Path(__file__).parent / "prompts" / "system.md"


def load_system_prompt() -> str:
    return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")


def chat(messages: list[dict], tools: list[dict] | None = None) -> dict:
    """Chama o modelo e retorna a message (dict) de resposta do assistente."""
    response = ollama.chat(
        model=MODEL,
        messages=messages,
        tools=tools or [],
    )
    return response["message"]
