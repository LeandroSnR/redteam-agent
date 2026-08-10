"""Loop principal do agente: prompt -> tool call -> observacao -> repete.

A partir da Fase 2, as tools reais vem do tools/registry.py. Cada modulo
de tools (tools/example.py, tools/recon.py, ...) se registra importando
o decorator @tool; o dispatch la dentro ja aplica o scope guard.
"""

import tools.recon  # noqa: F401  (registra as tools de recon)
from agent.llm import chat, load_system_prompt
from tools.registry import dispatch, get_tool_schemas

MAX_ITERATIONS = 8


def run_agent(user_input: str) -> str:
    messages = [
        {"role": "system", "content": load_system_prompt()},
        {"role": "user", "content": user_input},
    ]

    for _ in range(MAX_ITERATIONS):
        message = chat(messages, tools=get_tool_schemas())
        messages.append(message)

        tool_calls = message.get("tool_calls") or []
        if not tool_calls:
            return message.get("content", "")

        for call in tool_calls:
            fn = call["function"]
            result = dispatch(fn["name"], fn["arguments"])
            messages.append(
                {
                    "role": "tool",
                    "content": result,
                }
            )

    return "[agente atingiu o limite de iteracoes sem resposta final]"


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    prompt = " ".join(sys.argv[1:]) or "Verifique se o host 192.168.56.10 esta ativo."
    print(run_agent(prompt))
