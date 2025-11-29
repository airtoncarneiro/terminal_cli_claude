#!/bin/bash
set -e

echo "🚀 Configurando LLM Terminal Agent..."

# Verificar Python
if ! command -v python3.11 &> /dev/null; then
    echo "❌ Python 3.11+ não encontrado. Instale primeiro."
    exit 1
fi

echo "✅ Python $(python3 --version) encontrado"

# URL do Ollama no Google Colab via ngrok
OLLAMA_URL="https://worthy-humble-monitor.ngrok-free.app"

# Verificar se Ollama está acessível via ngrok
echo "🔍 Verificando conexão com Ollama no Google Colab..."
if curl -s -m 10 "${OLLAMA_URL}/api/tags" &> /dev/null; then
    echo "✅ Ollama acessível em ${OLLAMA_URL}"
else
    echo "❌ Não foi possível conectar ao Ollama em ${OLLAMA_URL}"
    echo "Verifique se:"
    echo "  1. O Google Colab está rodando"
    echo "  2. O ngrok está ativo"
    echo "  3. A URL está correta"
    exit 1
fi

# Verificar modelos disponíveis no Ollama remoto
echo "📦 Verificando modelos disponíveis..."
MODELS_RESPONSE=$(curl -s "${OLLAMA_URL}/api/tags")
if echo "$MODELS_RESPONSE" | grep -q "llama2"; then
    echo "✅ Modelo llama2 já disponível no servidor remoto"
else
    echo "⚠️  Modelo llama2 não encontrado no servidor remoto"
    echo "Execute no Google Colab: ollama pull llama2"
fi

# Criar estrutura de diretórios
echo "📁 Criando estrutura de diretórios..."
mkdir -p src/llm_terminal_agent
mkdir -p tests
mkdir -p logs

# Copiar .env.example para .env se não existir
if [ ! -f .env ]; then
    echo "📝 Criando arquivo .env..."
    cp .env.example .env
else
    echo "✅ Arquivo .env já existe"
fi

# Instalar dependências
echo "📦 Instalando dependências..."
pip install -e .

# Verificar instalação
if command -v llm-agent &> /dev/null; then
    echo "✅ Instalação concluída com sucesso!"
    echo ""
    echo "Para testar, execute:"
    echo "  llm-agent run \"list files in current directory\""
else
    echo "❌ Erro na instalação"
    exit 1
fi