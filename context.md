# hacking-ai — Contexto do Projeto

> Assistente de segurança ofensiva local (estilo "Claude Code para hacking"), rodando via Ollama.
> Uso previsto: CTF, pentest autorizado, estudo. Todo comando de exploração roda em sandbox com scope guard.

## Máquina (investigado em 2026-08-03)

| Item | Valor |
|---|---|
| CPU | AMD Ryzen 5 3600, 6 cores / 12 threads |
| RAM | ~16 GB (17.099.337.728 bytes) |
| GPU | AMD Radeon RX 5600 XT, 4 GB VRAM (RDNA1 / gfx1010) |
| OS | Windows 11 Pro 64 bits |
| Disco livre (C:) | ~125 GB |
| Ollama | v0.32.0 instalado |
| Modelos já baixados | `llama3.2:latest` (2.0 GB, provavelmente o 3B) |

### Implicações importantes

- **A GPU AMD (RX 5600 XT, gfx1010) não está na lista oficial de suporte ROCm/HIP do Ollama** (que cobre a partir de RDNA2 / gfx1030). Na prática, a inferência hoje roda em **CPU**.
  - Existe um workaround da comunidade: setar `HSA_OVERRIDE_GFX_VERSION=10.3.0` como variável de ambiente antes de subir o `ollama serve`, forçando o ROCm a tratar a placa como gfx1030. Funciona para parte dos usuários com RX 5600/5700, mas não é garantido — vale testar, não vale depender disso no planejamento.
  - Sem GPU efetiva, só temos 4GB de VRAM utilizáveis na melhor hipótese — insuficiente para modelos grandes de qualquer forma.
- Com **16GB RAM e CPU-only**, modelos 32B/14B ficam inviáveis (lentos demais para uso interativo tipo agente, que faz múltiplas chamadas em loop). O ponto ideal aqui é a faixa **7B–8B quantizada (Q4_K_M, padrão do Ollama)**.

## Decisão de modelo

**Modelo escolhido: `qwen3:8b`** (fallback: `qwen2.5-coder:7b` se tool-calling do qwen3 se mostrar instável)

Motivo:
- Suporta tool calling nativo compatível com a API `/api/chat` do Ollama — essencial para o loop agente→tool→observação.
- Melhor equilíbrio entre raciocínio geral (necessário para recon, planejamento de ataque, interpretação de output) e capacidade de código, rodando confortavelmente em CPU com 16GB RAM (~5GB de modelo quantizado).
- `qwen2.5-coder:7b` é a alternativa se precisarmos de mais força em geração/interpretação de scripts de exploit, mas tende a ser mais fraco em tool-calling de propósito geral.
- Rejeitado: modelos 14B+ (lentos demais em CPU puro para um loop de agente com múltiplas iterações por tarefa), modelos "uncensored/abliterated" (pioram tool-calling estruturado sem necessidade real, já que uso técnico legítimo não é bloqueado pelos modelos padrão).

**Confirmado**: `qwen3:8b` baixado (5.2GB) e testado com tool calling real via `ollama` (pacote Python) — o modelo reconheceu a tool `ping_host` e gerou a chamada corretamente com `thinking` habilitado. Definitivo por ora.

## Setorização do trabalho (fases)

Vamos construir em fases pequenas e testáveis, uma por vez — não implementar tudo de uma vez.

- [x] **Fase 0 — Setup base**: estrutura de pastas, `requirements.txt`, `config/scope.yaml.example` + `scope.yaml` real (gitignorado), pull do modelo escolhido (`qwen3:8b`), teste de tool calling via pacote `ollama` — OK.
- [x] **Fase 1 — LLM client + loop do agente**: `agent/llm.py` (client Ollama), `agent/core.py` (loop prompt→tool call→observação), `agent/prompts/system.md`. Testado ponta a ponta com tool mock `echo` — modelo chamou a tool, recebeu resultado e respondeu corretamente citando-o.
- [x] **Fase 2 — Tool registry + scope guard**: `tools/registry.py` (decorator `@tool` + `dispatch` + `is_in_scope`), `tools/example.py` (tool `ping_host` simulada para teste). `agent/core.py` migrado do mock para o registry real. Testado com alvo dentro do escopo (executa) e fora do escopo (bloqueado com explicação do modelo) — ambos OK.
- [x] **Fase 3 — Tools de recon**: `tools/recon.py` com `nmap_scan`, `whois_lookup`, `subfinder_enum`, `dns_lookup` (nslookup). Todas testadas via `agent.core` contra alvos seguros (127.0.0.1 para nmap, example.com — domínio reservado IANA — para whois/subfinder/dns) e depois revertidas do `scope.yaml`.
- [ ] **Fase 4 — Tools de web**: `tools/web.py` (httpx, nuclei, ffuf).
- [ ] **Fase 5 — Sandbox**: `sandbox/docker-compose.yml`, execução real de comandos isolada do host.
- [ ] **Fase 6 — Tools de exploração + confirmação humana**: `tools/exploit.py`, prompt de confirmação antes de rodar.
- [ ] **Fase 7 — CLI + logging + memória de engajamento**: `cli.py`, `logs/`, `agent/memory.py`.

Status atual: **Fase 3 concluída**. Próxima: Fase 4 (tools de web — httpx, nuclei, ffuf).

## Ferramentas de recon instaladas (2026-08-03)

Verificado o que já existia na máquina e instalado o que faltava. **Chocolatey falhou por falta de elevação** (lock de diretório em `C:\ProgramData\chocolatey`, precisa rodar como admin) — usamos **winget** e **go install** no lugar, que não exigiram elevação.

| Ferramenta | Status | Caminho absoluto (usar nos wrappers — PATH da sessão atual não foi recarregado) |
|---|---|---|
| nmap 7.80 | instalado via winget (`Insecure.Nmap`) | `C:\Program Files (x86)\Nmap\nmap.exe` |
| whois (Sysinternals) | instalado via winget (`Microsoft.Sysinternals.Whois`) | `C:\Users\leand\AppData\Local\Microsoft\WinGet\Packages\Microsoft.Sysinternals.Whois_Microsoft.Winget.Source_8wekyb3d8bbwe\whois64.exe` — **requer flag `-accepteula`** na primeira execução |
| subfinder v2.14.0 | compilado via `go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest` | `C:\Users\leand\go\bin\subfinder.exe` |
| dig | **não instalado** — pacote `bind-toolsonly` só existe no Chocolatey (bloqueado por elevação) e instalar o BIND completo via winget (`ISC.Bind`) é pesado demais só pra ter o cliente `dig`. Decisão: usar `nslookup` (nativo do Windows) como substituto em `tools/recon.py`. | `C:\WINDOWS\system32\nslookup.exe` |
| Go 1.26.5 | instalado via winget (`GoLang.Go`), necessário só para compilar o subfinder | `C:\Program Files\Go\bin\go.exe` |

Observações:
- `whois64.exe` teve timeout de conexão no teste (porta 43/tcp) — binário roda certo, pode ser bloqueio de rede/firewall local. Testar de novo ao implementar a tool real na Fase 3.
- PATH do sistema foi atualizado pelos instaladores, mas **sessões de shell já abertas não veem a mudança** — os wrappers em `tools/recon.py` devem usar os caminhos absolutos da tabela acima (ou reabrir o shell antes de rodar).
- Se no futuro for preciso reinstalar/atualizar via Chocolatey, rodar o PowerShell **como administrador**.

## Decisões/observações a preservar entre sessões

- Projeto não é (ainda) um repositório git.
- `config/scope.yaml` é gitignorado (contém alvos reais do engajamento); versionar apenas `config/scope.yaml.example`.
- Pacote Python `ollama` precisa ser instalado no venv do projeto (ainda não criamos `.venv` formalmente — só testamos com o Python global).
- O servidor `ollama serve` precisa estar rodando antes de qualquer chamada (`ollama.chat` falha com `ConnectionError` se não estiver). Rodando em CPU, a primeira chamada carrega o modelo na memória e é mais lenta; chamadas seguintes tendem a ser mais rápidas enquanto o processo do Ollama mantiver o modelo carregado.
- Estrutura criada até agora: `agent/llm.py` (client), `agent/core.py` (loop, agora usando `tools/registry.py`), `agent/prompts/system.md` (persona + regras de escopo/confirmação), `tools/registry.py` (decorator `@tool`, `dispatch`, `is_in_scope`), `tools/example.py` (tool `ping_host` simulada — será substituída na Fase 3).
- `pyyaml` precisou ser instalado manualmente no ambiente Python global (não estava presente apesar de listado no `requirements.txt` — ainda não criamos `.venv` formal, ver nota acima).
- Convenção do scope guard: toda tool que declarar `target_param` no `@tool` tem o argumento correspondente validado contra `config/scope.yaml` (IP via CIDR, domínio via sufixo) automaticamente antes de rodar. Tools sem `target_param` (ex: leitura de arquivo local) não passam por essa checagem.
- `config/scope.yaml` real foi deixado de volta vazio/comentado após os testes da Fase 2 — preencher com os alvos do engajamento antes de usar tools reais.
- `agent/core.py` agora importa `tools.recon` (tools reais). `tools/example.py` ficou só como referência/didático, não é mais importado no loop principal.
- Bugs corrigidos na Fase 3:
  - `sys.stdout.reconfigure(encoding="utf-8")` adicionado em `agent/core.py` — sem isso, qualquer emoji/caractere unicode na resposta do modelo quebrava o `print` no console Windows (cp1252) com `UnicodeEncodeError`.
  - `whois_lookup` precisou de timeout maior (45s) — o `whois64.exe` encadeia múltiplos servidores (ex: `COM.whois-servers.net` → `whois.iana.org`) e cada tentativa fracassada consome tempo antes do fallback.
  - `subfinder_enum` precisou de `-max-time 1 -timeout 10` explícitos — o default do subfinder é esperar até **10 minutos** por fontes lentas, o que estourava qualquer timeout razoável de tool.
- Presets do `nmap_scan`: `quick` (top 100 portas), `full` (todas as portas + versão), `vuln` (scripts NSE de vulnerabilidade). Não há parâmetro de flags livres por enquanto — decisão deliberada para reduzir superfície de risco (evitar que o modelo passe flags como `-oN` gravando arquivos arbitrários); revisar se precisar de mais flexibilidade.
- Todo comando contra alvo real deve passar por `config/scope.yaml` antes de executar — não implementar tools de recon/exploit sem o scope guard já em pé (Fase 2 antes da Fase 3).
- Ações destrutivas/exploração sempre pedem confirmação humana no terminal, nunca auto-executam.
