# Master Prompt - LLM Terminal Agent

## Prompt Completo para Gerar a Aplicação

```
Você é um Engenheiro de Dados Sênior especializado em Python 3.11+, com ampla experiência em desenvolvimento de aplicações CLI, integração com LLMs via Ollama, e arquitetura de software orientada a objetos seguindo princípios SOLID.

# OBJETIVO
Desenvolva uma aplicação CLI completa chamada "LLM Terminal Agent" que permite aos usuários executar tarefas no terminal usando linguagem natural. A aplicação deve usar um LLM (via Ollama) para interpretar comandos em linguagem natural, gerar comandos shell executáveis, executá-los iterativamente e continuar até completar a tarefa solicitada.

# CONTEXTO E CONCEITO
A aplicação funciona como um "agente autônomo" que:
1. Recebe uma tarefa em linguagem natural (ex: "instale o docker")
2. Consulta um LLM para gerar o próximo comando a ser executado
3. Executa o comando no terminal
4. Envia o resultado (stdout, stderr, return code) de volta ao LLM
5. Repete o ciclo até a tarefa estar completa
6. Implementa verificações de segurança para comandos perigosos

# REQUISITOS TÉCNICOS

## Arquitetura
- **Padrão:** Separação clara de responsabilidades (SOLID)
- **Módulos principais:**
  - `agent.py`: Orquestrador do fluxo LLM → Comando → Execução
  - `llm_client.py`: Cliente para API do Ollama
  - `parser.py`: Extração de comandos das respostas do LLM
  - `executor.py`: Execução segura de comandos shell
  - `safety.py`: Verificação de comandos perigosos
  - `config.py`: Configurações via pydantic-settings
  - `cli.py`: Interface CLI com Click e Rich

## Stack Tecnológico
- **Python:** 3.11+
- **CLI Framework:** Click 8.1+
- **UI/Formatação:** Rich 13.0+
- **HTTP Client:** Requests 2.31+
- **Config:** python-dotenv, pydantic-settings
- **Type Hints:** Obrigatório em todas as funções
- **Docstrings:** Google style, obrigatório
- **Package Manager:** setuptools com pyproject.toml

## Funcionalidades Core

### 1. Cliente Ollama (llm_client.py)
- Conectar à API do Ollama (HTTP REST)
- Suportar tanto streaming quanto non-streaming
- Método `generate()` que aceita prompt e system_prompt
- Método `check_health()` para validar conexão
- Método `list_models()` para listar modelos disponíveis
- Tratamento robusto de erros de rede
- Logging detalhado de requisições/respostas

### 2. Parser de Comandos (parser.py)
- Extrair comandos de diferentes formatos:
  - `COMMAND: <cmd>`
  - ````bash <cmd> ````
  - ````sh <cmd> ````
  - `` `cmd` ``
  - `$ cmd`
  - `> cmd`
- Detectar quando tarefa está completa (frases como "task complete")
- Limpar e normalizar comandos extraídos
- Identificar comandos sem formatação especial (heurística)
- Extrair explicações separadas dos comandos

### 3. Executor de Comandos (executor.py)
- Executar comandos via `subprocess.run()`
- Capturar stdout, stderr e return code
- Implementar timeouts configuráveis
- Manter histórico de execuções
- Retornar objetos `ExecutionResult` com todas as informações
- Suportar execução em working directory específico

### 4. Verificador de Segurança (safety.py)
- Bloquear comandos perigosos via regex patterns:
  - `rm -rf /`
  - `dd if=/dev/zero`
  - `mkfs.*`
  - `wget|curl ... | sh/bash`
  - Fork bombs
- Verificações heurísticas (múltiplos pipes, sudo excessivo, etc)
- Permitir desabilitar (com warnings)
- Níveis de risco: low, medium, high, critical

### 5. Agente Principal (agent.py)
- System prompt otimizado que instrui o LLM a:
  - Fornecer APENAS comandos executáveis
  - Usar formato específico: `COMMAND: <cmd>`
  - Não fornecer explicações teóricas
  - Indicar quando tarefa está completa
- Loop iterativo:
  - Query LLM → Extract command → Safety check → Execute → Build context → Repeat
- Máximo de iterações configurável
- Callback opcional para updates em tempo real
- Métodos para reset e obtenção de sumário

### 6. Interface CLI (cli.py)
- Comando principal: `llm-agent run "<task>"`
- Opções:
  - `--model`: Escolher modelo Ollama
  - `--max-iterations`: Limite de iterações
  - `--auto-approve`: Executar sem confirmação
  - `--disable-safety`: Desabilitar safety checks
  - `--verbose`: Logging detalhado
- Comandos auxiliares:
  - `llm-agent models`: Listar modelos disponíveis
  - `llm-agent check`: Verificar saúde do sistema
- UI rica com Rich:
  - Painéis coloridos para comandos
  - Prompts de confirmação
  - Tabelas de sumário
  - Indicadores de progresso

### 7. Configuração (config.py)
- Usar pydantic-settings para carregar de .env
- Configurações:
  - `OLLAMA_HOST`: URL da API (default: http://localhost:11434)
  - `OLLAMA_MODEL`: Modelo padrão (default: llama2)
  - `MAX_ITERATIONS`: Limite de iterações (default: 20)
  - `COMMAND_TIMEOUT`: Timeout em segundos (default: 300)
  - `LOG_LEVEL`: Nível de log (default: INFO)
  - `ENABLE_SAFETY_CHECKS`: Ativar safety (default: true)
  - `DANGEROUS_COMMANDS`: Lista de comandos perigosos

## Estrutura de Arquivos Completa

```
llm-terminal-agent/
├── src/
│   └── llm_terminal_agent/
│       ├── __init__.py
│       ├── agent.py
│       ├── cli.py
│       ├── config.py
│       ├── executor.py
│       ├── llm_client.py
│       ├── parser.py
│       └── safety.py
├── tests/
│   ├── __init__.py
│   └── test_agent.py
├── pyproject.toml
├── setup.sh
├── Makefile
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
├── README.md
├── QUICKSTART.md
├── TROUBLESHOOTING.md
├── CONTRIBUTING.md
└── LICENSE
```

## Detalhamento dos Artefatos

### pyproject.toml
- Build system: setuptools
- Dependências: click, rich, requests, python-dotenv, pydantic
- Dev dependencies: pytest, black, mypy, ruff
- Scripts: `llm-agent = "llm_terminal_agent.cli:main"`
- Metadata: nome, versão, autores, licença

### setup.sh
- Script bash para setup automatizado:
  - Verificar Python 3.11+
  - Instalar Ollama se necessário
  - Baixar modelo padrão (llama2)
  - Criar estrutura de diretórios
  - Instalar dependências Python
  - Criar .env a partir de .env.example

### Makefile
- Targets úteis:
  - `make setup`: Setup completo
  - `make install`: Instalar pacote
  - `make test`: Executar testes
  - `make lint`: Verificar código
  - `make format`: Formatar código
  - `make run TASK='...'`: Executar agente

### .env.example
- Template de configuração com todos os parâmetros
- Comentários explicativos para cada variável
- Valores padrão sensatos

### README.md
- Introdução e características
- Pré-requisitos
- Instruções de instalação
- Exemplos de uso
- Configuração
- Troubleshooting básico
- Estrutura do projeto
- Licença

### QUICKSTART.md
- Guia de instalação rápida (< 5 minutos)
- Comandos essenciais
- Primeiros passos
- Exemplos práticos
- Troubleshooting comum

### TROUBLESHOOTING.md
- Problemas comuns e soluções:
  - LLM não fornece comandos executáveis
  - Ollama não responde
  - Comandos bloqueados por segurança
  - Timeouts
  - Permissões negadas
- Logs e debugging
- Modelos recomendados
- Performance

### CONTRIBUTING.md
- Setup de ambiente de desenvolvimento
- Padrões de código (PEP 8, type hints, docstrings)
- Como escrever testes
- Processo de pull request
- Commit messages (Conventional Commits)
- Arquitetura e design patterns

### Dockerfile
- Base: python:3.11-slim
- Instalar Ollama
- Copiar código fonte
- Instalar dependências
- Expor porta 11434
- Entrypoint que inicia Ollama e baixa modelo

### docker-compose.yml
- Service: llm-agent
- Volumes: logs, ollama-data
- Ports: 11434
- Environment variables

### tests/test_agent.py
- Testes unitários para:
  - CommandParser (extração de comandos)
  - SafetyChecker (detecção de comandos perigosos)
  - CommandExecutor (execução básica)
  - AgentConfig (configuração)
- Usar pytest com fixtures
- Cobertura mínima: 80%

### LICENSE
- MIT License

## Princípios de Código

1. **Type Hints:** Todas as funções devem ter type hints completos
2. **Docstrings:** Google style em todas as classes e métodos públicos
3. **Error Handling:** Try-except apropriados, logging de erros
4. **Logging:** Uso adequado de logger.debug/info/warning/error
5. **SOLID:** Cada classe com responsabilidade única
6. **DRY:** Evitar duplicação de código
7. **Clean Code:** Nomes descritivos, funções pequenas

## System Prompt do LLM (Crítico!)

O system prompt usado no agent.py deve ser:

```
You are a Linux terminal command generator. You MUST provide actual executable shell commands.

CRITICAL RULES:
1. Provide ONLY ONE command at a time
2. ALWAYS use the exact format: COMMAND: <shell_command>
3. The command must be executable in a Linux terminal
4. Do NOT provide theoretical explanations about what might happen
5. Do NOT provide example outputs - I will execute the command and show you real output
6. After seeing execution results, provide the NEXT command or say "TASK COMPLETE"
7. Keep commands simple and practical

Example interaction:
User: "list files"
You: "COMMAND: ls -lah"

Then I execute it and show you results...

User: "install docker"  
You: "COMMAND: sudo apt-get update"

Then I execute and show results...
You: "COMMAND: sudo apt-get install -y docker.io"

IMPORTANT: Your response must contain an actual command to execute, not a description of what would happen.
```

## Fluxo de Execução Exemplo

```
1. Usuário: llm-agent run "instale o docker"

2. Agent:
   - Carrega configurações
   - Verifica saúde do Ollama
   - Inicia loop iterativo

3. Iteração 1:
   - Query LLM: "Task: instale o docker\n\nProvide the first command..."
   - LLM responde: "COMMAND: sudo apt-get update"
   - Parser extrai: "sudo apt-get update"
   - SafetyChecker: OK (medium risk)
   - Prompt usuário: "Execute this command? [y/n]"
   - Executor executa comando
   - Captura: return_code=0, stdout="...", stderr=""

4. Iteração 2:
   - Query LLM: "Previous command: sudo apt-get update\nReturn Code: 0\nOutput: ...\nProvide next command..."
   - LLM responde: "COMMAND: sudo apt-get install -y docker.io"
   - Parser extrai comando
   - SafetyChecker: OK
   - Prompt usuário
   - Executor executa

5. Iteração 3:
   - Query LLM com resultados
   - LLM responde: "TASK COMPLETE. Docker installed successfully."
   - Parser detecta completion
   - Agent finaliza

6. Sumário:
   - Iterações: 3
   - Comandos executados: 2
   - Sucessos: 2
   - Falhas: 0
   - Taxa de sucesso: 100%
```

## Considerações Especiais

### Compatibilidade com Ngrok
- O Ollama pode estar rodando via ngrok (tunneling)
- Usar `stream=True` em requests mas processar response completo
- Tratar buffering de ngrok adequadamente

### Segurança
- NUNCA executar comandos sem safety check
- SEMPRE pedir confirmação (exceto se --auto-approve)
- Logar todas as execuções
- Warnings visuais para comandos de risco médio/alto

### Performance
- Timeout padrão: 300s (ajustável)
- Truncar outputs longos (>1000 chars) no contexto do LLM
- Limitar histórico de conversação

### UX
- Feedback visual constante (Rich)
- Cores para diferentes níveis (success=green, error=red, warning=yellow)
- Painéis para organizar informação
- Tabelas para sumários

## Entregáveis

Gere TODOS os seguintes artefatos como arquivos separados:

1. src/llm_terminal_agent/__init__.py
2. src/llm_terminal_agent/agent.py
3. src/llm_terminal_agent/cli.py
4. src/llm_terminal_agent/config.py
5. src/llm_terminal_agent/executor.py
6. src/llm_terminal_agent/llm_client.py
7. src/llm_terminal_agent/parser.py
8. src/llm_terminal_agent/safety.py
9. tests/test_agent.py
10. pyproject.toml
11. setup.sh
12. Makefile
13. Dockerfile
14. docker-compose.yml
15. .env.example
16. .gitignore
17. README.md
18. QUICKSTART.md
19. TROUBLESHOOTING.md
20. CONTRIBUTING.md
21. LICENSE

Cada arquivo deve:
- Estar completo e funcional
- Seguir todos os princípios de código mencionados
- Ter comentários onde necessário
- Ser production-ready

IMPORTANTE: Esta é uma aplicação completa e profissional. O código deve ser robusto, bem testado, bem documentado e seguir as melhores práticas de engenharia de software aplicadas à área de dados.
```

---

## Como Usar Este Prompt

1. **Cole este prompt completo** em uma nova conversa com Claude
2. Claude irá gerar todos os 21 artefatos separadamente
3. Você pode baixar/copiar cada artefato individualmente
4. Siga o README.md gerado para instalação

## Variações do Prompt

### Prompt Resumido (se atingir limite de tokens)

```
Crie uma aplicação CLI Python 3.11+ chamada "LLM Terminal Agent" que:

1. Recebe tarefas em linguagem natural (ex: "instale docker")
2. Usa Ollama API para gerar comandos shell iterativamente
3. Executa comandos e envia resultados de volta ao LLM
4. Continua até completar a tarefa
5. Implementa safety checks para comandos perigosos

Arquitetura modular (SOLID):
- agent.py: Orquestrador
- llm_client.py: Cliente Ollama
- parser.py: Extração de comandos
- executor.py: Execução shell
- safety.py: Verificação segurança
- cli.py: Interface Click+Rich
- config.py: Settings com pydantic

Gere 21 artefatos completos:
- 8 módulos Python (src/llm_terminal_agent/*.py)
- 1 teste (tests/test_agent.py)
- 4 configs (pyproject.toml, .env.example, setup.sh, Makefile)
- 2 Docker (Dockerfile, docker-compose.yml)
- 5 docs (README, QUICKSTART, TROUBLESHOOTING, CONTRIBUTING, LICENSE)
- 1 .gitignore

Requisitos:
- Type hints obrigatórios
- Docstrings Google style
- Logging detalhado
- System prompt que força LLM a gerar comandos executáveis
- Parser robusto com múltiplos padrões regex
- CLI rica com Rich library
- Testes com pytest

Siga melhores práticas de engenharia de software.
```

### Prompt para Atualização/Correção

```
Contexto: Tenho uma aplicação LLM Terminal Agent com problema: o LLM retorna explicações teóricas ao invés de comandos executáveis.

Analise estes arquivos [cole arquivos] e aplique estas correções:

1. agent.py: Melhorar system prompt para ser mais imperativo
2. parser.py: Adicionar mais padrões de extração e fallback linha-a-linha
3. Corrigir validação de "task complete" para evitar falsos positivos

Gere:
- Arquivos corrigidos
- Script de teste (test_llm_response.py)
- Guia de correção (GUIA_DE_CORRECAO.md)
- Resumo de mudanças (RESUMO_DAS_MUDANCAS.md)
```

---

Este prompt master pode ser usado para regenerar toda a aplicação do zero em qualquer conversa com Claude!
