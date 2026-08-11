# redteam-agent

Assistente de segurança ofensiva local, no estilo "Claude Code para hacking", rodando 100% na máquina via [Ollama](https://ollama.com). Um loop de agente com acesso a ferramentas (tool calling) que executa reconhecimento e, futuramente, exploração — sempre respeitando um escopo de alvos autorizados definido externamente.

**Uso previsto:** CTFs, pentests autorizados e estudo de segurança ofensiva.

> ⚠️ **Aviso legal:** esta ferramenta só deve ser usada contra alvos que você tem autorização explícita para testar (ambientes próprios, CTFs, ou engajamentos de pentest com escopo formalmente definido). O agente possui um scope guard que bloqueia ações fora da lista configurada, mas a responsabilidade final pelo uso ético e legal é de quem opera a ferramenta.

## Como funciona

O agente roda um loop simples: **prompt → tool call → observação → repete**, usando um LLM local (`qwen3:8b` via Ollama) com suporte a tool calling nativo. Antes de qualquer tool tocar um alvo real, o parâmetro de alvo é validado contra `config/scope.yaml` — se o host/domínio não estiver na lista autorizada, a ação é recusada automaticamente, sem depender do modelo "se lembrar" de checar.

## Estrutura do projeto

```
agent/            Client Ollama (llm.py), loop do agente (core.py), prompt de sistema (prompts/system.md)
tools/            Tool registry + scope guard (registry.py), tools de recon reais (recon.py)
config/           scope.yaml (gitignorado — alvos reais do engajamento), scope.yaml.example (template)
sandbox/          Isolamento de execução (planejado, ainda vazio)
logs/             Logging de engajamento (planejado, ainda vazio)
context.md        Histórico de decisões técnicas e progresso do projeto
```

## Requisitos

- Python 3.11+
- [Ollama](https://ollama.com) instalado e rodando (`ollama serve`)
- Modelo `qwen3:8b` baixado (`ollama pull qwen3:8b`)
- Ferramentas de recon no PATH (ou caminho absoluto configurado em `tools/recon.py`): [nmap](https://nmap.org/), [whois](https://learn.microsoft.com/sysinternals/downloads/whois), [subfinder](https://github.com/projectdiscovery/subfinder), `nslookup`

## Instalação

```bash
git clone <url-do-repo>
cd redteam-agent
pip install -r requirements.txt
```

## Configuração de escopo

Antes de usar qualquer tool contra um alvo real, copie o template e preencha os alvos autorizados do seu engajamento:

```bash
cp config/scope.yaml.example config/scope.yaml
```

```yaml
engagement: "nome do CTF ou engajamento"

allowed_targets:
  - 10.0.0.0/24
  - 192.168.56.10

allowed_domains:
  - example.htb
```

`config/scope.yaml` é gitignorado propositalmente — nunca deve ser versionado, pois contém alvos reais.

## Uso

```bash
python -m agent.core "Verifique se o host 192.168.56.10 está ativo."
```

## Status do projeto

| Fase | Descrição | Status |
|---|---|---|
| 0 | Setup base (estrutura, dependências, modelo) | ✅ |
| 1 | LLM client + loop do agente | ✅ |
| 2 | Tool registry + scope guard | ✅ |
| 3 | Tools de recon (nmap, whois, subfinder, dns) | ✅ |
| 4 | Tools de web (httpx, nuclei, ffuf) | ⬜ |
| 5 | Sandbox (execução isolada via Docker) | ⬜ |
| 6 | Tools de exploração + confirmação humana | ⬜ |
| 7 | CLI + logging + memória de engajamento | ⬜ |

Detalhes de cada fase, decisões técnicas e troubleshooting em [`context.md`](context.md).

## Princípios de segurança do design

1. Nenhuma tool executa contra um alvo fora do `config/scope.yaml` — o scope guard valida antes de despachar, não depende do modelo lembrar de checar.
2. Ações destrutivas ou de exploração exigem confirmação humana explícita (planejado para a Fase 6).
3. Tools rodam via `subprocess` com lista de argumentos (sem `shell=True`), evitando shell injection via parâmetros gerados pelo modelo.
