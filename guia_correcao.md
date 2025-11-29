# Guia de Correção - LLM Terminal Agent

## Problema Identificado

O modelo LLM (deepseek-r1:1.5b) estava retornando explicações teóricas ao invés de comandos executáveis, resultando em:
- 0 comandos executados
- Task marcada como "Complete" sem fazer nada

## Correções Aplicadas

### 1. **agent.py** - System Prompt Melhorado

**O que mudou:**
- Prompt mais direto e imperativo
- Ênfase em "MUST provide actual executable shell commands"
- Instruções claras sobre o formato esperado
- Exemplos práticos e objetivos

**Antes:**
```python
SYSTEM_PROMPT = """You are a Linux terminal expert assistant..."""
```

**Depois:**
```python
SYSTEM_PROMPT = """You are a Linux terminal command generator. You MUST provide actual executable shell commands.

CRITICAL RULES:
1. Provide ONLY ONE command at a time
2. ALWAYS use the exact format: COMMAND: <shell_command>
...
"""
```

### 2. **parser.py** - Melhor Extração de Comandos

**O que mudou:**
- Mais padrões de regex para capturar comandos
- Melhor detecção de comandos diretos
- Logging detalhado para debugging
- Validação mais robusta de "task complete"

**Novos padrões adicionados:**
- ````shell` (além de bash e sh)
- Suporte melhor para código em múltiplas linhas
- Verificação linha por linha quando padrões falham

### 3. **Validação de Completion Melhorada**

**Antes:**
```python
def is_complete_message(self, text: str) -> bool:
    has_completion_phrase = any(phrase in text_lower for phrase in completion_phrases)
    return has_completion_phrase
```

**Depois:**
```python
def is_complete_message(self, text: str) -> bool:
    has_completion_phrase = any(phrase in text_lower for phrase in completion_phrases)
    has_command = self.extract_command(text) is not None
    # Só é complete se tem frase de completion E não tem comando
    return has_completion_phrase and not has_command
```

## Como Aplicar as Correções

### Passo 1: Backup dos Arquivos Atuais

```bash
cd llm-terminal-agent
cp src/llm_terminal_agent/agent.py src/llm_terminal_agent/agent.py.backup
cp src/llm_terminal_agent/parser.py src/llm_terminal_agent/parser.py.backup
```

### Passo 2: Substituir os Arquivos

Copie o conteúdo dos artefatos:
1. `agent.py (ATUALIZADO)` → `src/llm_terminal_agent/agent.py`
2. `parser.py (ATUALIZADO)` → `src/llm_terminal_agent/parser.py`

### Passo 3: Executar Script de Teste

```bash
# Copie o arquivo test_llm_response.py para a raiz do projeto
python test_llm_response.py
```

Este script vai:
- Testar os padrões do parser
- Fazer uma chamada real ao LLM
- Validar se o comando foi extraído corretamente

### Passo 4: Testar com o CLI

```bash
# Teste básico
llm-agent run "list files in current directory" --verbose

# Se ainda não funcionar, tente modelo diferente
llm-agent run "list files in current directory" --model llama2:13b --verbose
```

## Troubleshooting

### Se ainda não extrair comandos:

#### Opção 1: Trocar de modelo (RECOMENDADO)

```bash
# Instalar modelo mais robusto
ollama pull llama2:13b

# Usar esse modelo
llm-agent run "list files" --model llama2:13b
```

**Modelos Recomendados:**
- `llama2:13b` - Melhor opção geral
- `codellama` - Bom para comandos técnicos
- `mistral` - Rápido e eficiente

#### Opção 2: Verificar resposta do LLM

Execute com `--verbose` e verifique os logs:

```bash
llm-agent run "echo hello" --verbose 2>&1 | grep -A 20 "LLM response"
```

Procure por:
- "LLM response length: 0" → LLM não está respondendo
- "No command found" → Parser não conseguiu extrair
- "Pattern X matched" → Parser encontrou comando

#### Opção 3: Testar diretamente o Ollama

```bash
curl -X POST http://localhost:11434/api/generate \
  -d '{
    "model": "deepseek-r1:1.5b",
    "prompt": "Task: list files\n\nProvide the first command to accomplish this task.",
    "system": "You are a Linux terminal command generator. Provide ONLY ONE command using format: COMMAND: <command>",
    "stream": false
  }'
```

Analise a resposta JSON para ver o que o modelo está retornando.

## Validação de Sucesso

✅ **Teste passou** se você ver:

```
═══ Iteration 1 ═══

╭─────────── Command ───────────╮
│ ls -lah                       │
╰───────────────────────────────╯

Execute this command? [y/n]: y

✅ Success (exit code: 0)

╭─────────── Output ────────────╮
│ total 48K                     │
│ drwxr-xr-x  8 user user 4.0K │
│ ...                           │
╰───────────────────────────────╯
```

❌ **Teste falhou** se você ver:

```
═══ Iteration 1 ═══

╭──────── Task Complete ────────╮
│ To list files, you would...  │
│ (explicação teórica)          │
╰───────────────────────────────╯

Commands Executed: 0
```

## Próximos Passos Após Correção

1. **Testar com diferentes tarefas:**
   ```bash
   llm-agent run "check disk usage"
   llm-agent run "find python files"
   llm-agent run "show running processes"
   ```

2. **Configurar modelo padrão no .env:**
   ```bash
   echo "OLLAMA_MODEL=llama2:13b" >> .env
   ```

3. **Executar testes automatizados:**
   ```bash
   make test  # ou pytest tests/
   ```

## Dúvidas Comuns

### Q: Por que o deepseek-r1:1.5b não funciona bem?
**R:** Modelos menores (1.5b parâmetros) têm dificuldade em seguir instruções específicas de formatação. Modelos maiores (7b+) são mais confiáveis.

### Q: Preciso sempre usar --verbose?
**R:** Não. Use apenas para debugging. Em produção, use o nível de log configurado no .env.

### Q: As mudanças afetam a segurança?
**R:** Não. O SafetyChecker continua funcionando normalmente, bloqueando comandos perigosos.

### Q: Posso reverter as mudanças?
**R:** Sim. Use os arquivos .backup que você criou no Passo 1.

## Logs de Debug

Se precisar de ajuda, compartilhe estes logs:

```bash
# Log completo da última execução
cat logs/llm_agent.log

# Informações do sistema
llm-agent check

# Modelos disponíveis
ollama list
```

## Contato

Se o problema persistir após seguir este guia:
1. Execute `python test_llm_response.py` e copie a saída
2. Execute `llm-agent check --verbose` e copie a saída
3. Compartilhe os logs e outputs para análise
