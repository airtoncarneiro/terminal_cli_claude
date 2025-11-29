# LLM Terminal Agent

Assistente de terminal inteligente que utiliza LLM (via Ollama) para executar tarefas complexas através de comandos interativos.

## Características

- 🤖 Integração com Ollama para processamento de linguagem natural
- 🔒 Confirmação de segurança antes de executar comandos
- 📝 Logging estruturado de todas as operações
- 🎨 Interface rica com Rich library
- ⚡ Execução iterativa até conclusão da tarefa
- 🛡️ Proteção contra comandos perigosos

## Pré-requisitos

- Python 3.11+
- Ollama instalado e rodando localmente
- Sistema operacional Linux/macOS (ou WSL no Windows)

## Instalação

### 1. Instalar Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### 2. Baixar modelo LLM

```bash
ollama pull llama2
```

### 3. Instalar o LLM Terminal Agent

```bash
# Clone ou extraia os arquivos do projeto
cd llm-terminal-agent

# Instale em modo desenvolvimento
pip install -e .
```

## Uso

### Comando básico

```bash
llm-agent run "instale o spark no docker"
```

### Com aprovação automática (use com cautela)

```bash
llm-agent run "crie um ambiente virtual Python" --auto-approve
```

### Escolher modelo diferente

```bash
llm-agent run "configure nginx" --model codellama
```

### Modo verboso

```bash
llm-agent run "instale postgresql" --verbose
```

## Exemplos

```bash
# Configuração de ambiente
llm-agent run "configure um projeto Python com poetry"

# Instalação de ferramentas
llm-agent run "instale e configure o Docker no Ubuntu"

# Análise de sistema
llm-agent run "verifique o uso de disco e limpe arquivos temporários"

# Deploy
llm-agent run "faça deploy da aplicação no container Docker"
```

## Configuração

Crie um arquivo `.env` na raiz do projeto:

```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama2
MAX_ITERATIONS=20
COMMAND_TIMEOUT=300
LOG_LEVEL=INFO
```

## Segurança

O agente possui proteções contra comandos perigosos:
- `rm -rf /`
- `sudo rm`
- `mkfs`
- `dd if=/dev/zero`
- Entre outros

Para desabilitar (não recomendado):

```bash
llm-agent run "sua tarefa" --disable-safety
```

## Estrutura do Projeto

```
llm-terminal-agent/
├── src/
│   └── llm_terminal_agent/
│       ├── __init__.py
│       ├── cli.py
│       ├── agent.py
│       ├── executor.py
│       ├── llm_client.py
│       ├── parser.py
│       ├── safety.py
│       └── config.py
├── tests/
│   └── test_agent.py
├── pyproject.toml
├── README.md
├── .env.example
└── setup.sh
```

## Desenvolvimento

### Instalar dependências de desenvolvimento

```bash
pip install -e ".[dev]"
```

### Executar testes

```bash
pytest tests/ -v --cov
```

### Formatação de código

```bash
black src/
ruff check src/ --fix
mypy src/
```

## Troubleshooting

### Ollama não está respondendo

```bash
# Verifique se o Ollama está rodando
systemctl status ollama

# Ou inicie manualmente
ollama serve
```

### Modelo não encontrado

```bash
# Liste modelos disponíveis
ollama list

# Baixe o modelo necessário
ollama pull llama2
```

## Licença

MIT License

## Contribuindo

Pull requests são bem-vindos. Para mudanças importantes, abra uma issue primeiro para discutir o que você gostaria de mudar.
