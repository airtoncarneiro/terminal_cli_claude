# Guia de Início Rápido

Este guia irá ajudá-lo a configurar e executar o LLM Terminal Agent em poucos minutos.

## Pré-requisitos

Certifique-se de ter instalado:
- Python 3.11 ou superior
- Git

## Instalação Rápida

### 1. Clone ou extraia o projeto

```bash
cd llm-terminal-agent
```

### 2. Execute o script de setup

```bash
chmod +x setup.sh
./setup.sh
```

Este script irá:
- Verificar se Python está instalado
- Instalar Ollama
- Baixar o modelo llama2
- Instalar as dependências Python
- Configurar o ambiente

### 3. Verificar instalação

```bash
llm-agent check
```

## Primeiros Passos

### Exemplo 1: Lista de arquivos

```bash
llm-agent run "liste os arquivos no diretório atual"
```

### Exemplo 2: Verificar status do sistema

```bash
llm-agent run "mostre o uso de memória e disco"
```

### Exemplo 3: Instalar uma ferramenta

```bash
llm-agent run "instale o htop"
```

## Opções Úteis

### Usar modelo diferente

```bash
llm-agent run "sua tarefa" --model codellama
```

### Modo verboso (debug)

```bash
llm-agent run "sua tarefa" --verbose
```

### Auto-aprovar comandos (use com cautela)

```bash
llm-agent run "sua tarefa" --auto-approve
```

## Comandos Disponíveis

```bash
# Executar tarefa
llm-agent run "tarefa"

# Listar modelos disponíveis
llm-agent models

# Verificar saúde do sistema
llm-agent check

# Ajuda
llm-agent --help
```

## Usando com Docker

### Construir e executar

```bash
docker-compose up -d
docker exec -it llm-agent bash
llm-agent run "sua tarefa"
```

### Ou com Docker diretamente

```bash
docker build -t llm-agent .
docker run -it llm-agent
```

## Configuração Personalizada

Edite o arquivo `.env` para personalizar:

```bash
cp .env.example .env
nano .env
```

Principais configurações:
- `OLLAMA_MODEL`: Modelo padrão (llama2, codellama, etc)
- `MAX_ITERATIONS`: Número máximo de iterações
- `COMMAND_TIMEOUT`: Timeout de comandos em segundos
- `LOG_LEVEL`: Nível de log (DEBUG, INFO, WARNING, ERROR)

## Troubleshooting

### Ollama não está respondendo

```bash
# Verificar status
systemctl status ollama

# Iniciar manualmente
ollama serve
```

### Modelo não encontrado

```bash
# Listar modelos
ollama list

# Baixar modelo
ollama pull llama2
```

### Permissões negadas

```bash
# Dar permissão de execução ao setup
chmod +x setup.sh

# Ou instalar manualmente
pip install -e .
```

## Próximos Passos

1. Leia o [README.md](README.md) completo
2. Explore os [exemplos avançados](#exemplos-avançados)
3. Contribua com o projeto

## Exemplos Avançados

### Configuração de ambiente de desenvolvimento

```bash
llm-agent run "configure um ambiente Python com poetry, crie um pyproject.toml e instale pytest"
```

### Análise de logs

```bash
llm-agent run "encontre erros nos logs do sistema dos últimos 7 dias"
```

### Deploy de aplicação

```bash
llm-agent run "crie um Dockerfile para uma aplicação FastAPI"
```

## Suporte

- Issues: [GitHub Issues](https://github.com/seu-usuario/llm-terminal-agent/issues)
- Documentação: [README.md](README.md)

## Segurança

⚠️ **IMPORTANTE**: O agente pode executar comandos no seu sistema. Sempre revise os comandos antes de aprovar (não use `--auto-approve` em produção).
