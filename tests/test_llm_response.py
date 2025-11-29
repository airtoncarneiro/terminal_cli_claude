#!/usr/bin/env python3
"""Script de teste rápido para validar respostas do LLM."""

from llm_terminal_agent.config import settings
from llm_terminal_agent.parser import CommandParser
from llm_terminal_agent.llm_client import OllamaClient
import sys
import os

# Adiciona o diretório src ao path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


def test_llm_response():
    """Testa a resposta do LLM com o novo system prompt."""

    print("=" * 80)
    print("TESTE DE RESPOSTA DO LLM")
    print("=" * 80)

    # Configuração
    print(f"\n📡 Conectando ao Ollama: {settings.ollama_host}")
    print(f"🤖 Modelo: {settings.ollama_model}\n")

    client = OllamaClient()
    parser = CommandParser()

    # Verifica saúde
    if not client.check_health():
        print("❌ Ollama não está respondendo!")
        return False

    print("✅ Ollama conectado com sucesso\n")

    # System prompt melhorado
    system_prompt = """You are a Linux terminal command generator. You MUST provide actual executable shell commands.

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

IMPORTANT: Your response must contain an actual command to execute, not a description of what would happen."""

    # Teste 1: Comando simples
    print("-" * 80)
    print("TESTE 1: Comando simples")
    print("-" * 80)

    task = "list files in current directory"
    print(f"📝 Task: {task}\n")

    prompt = f"Task: {task}\n\nProvide the first command to accomplish this task."

    print("⏳ Aguardando resposta do LLM...")
    response = client.generate(prompt, system_prompt=system_prompt)

    print("\n📄 RESPOSTA DO LLM:")
    print("-" * 80)
    print(response)
    print("-" * 80)

    # Tenta extrair comando
    command = parser.extract_command(response)

    if command:
        print(f"\n✅ COMANDO EXTRAÍDO: {command}")
        print(f"✅ Tipo: {type(command)}")
        print(f"✅ Tamanho: {len(command)} caracteres")
        return True
    else:
        print("\n❌ NENHUM COMANDO FOI EXTRAÍDO!")
        print("\n🔍 Análise da resposta:")
        print(f"   - Tamanho da resposta: {len(response)} caracteres")
        print(f"   - Contém 'COMMAND:': {'COMMAND:' in response}")
        print(f"   - Contém '```': {'```' in response}")
        print(
            f"   - Primeira linha: {response.split(chr(10))[0] if response else 'N/A'}")
        return False


def test_parser_patterns():
    """Testa diferentes padrões de resposta."""

    print("\n" + "=" * 80)
    print("TESTE DE PADRÕES DO PARSER")
    print("=" * 80 + "\n")

    parser = CommandParser()

    test_cases = [
        ("COMMAND: ls -lah", "ls -lah"),
        ("```bash\nls -lah\n```", "ls -lah"),
        ("`ls -lah`", "ls -lah"),
        ("$ ls -lah", "ls -lah"),
        ("Let me list the files:\nCOMMAND: ls -lah\nThis will show all files.", "ls -lah"),
        ("To list files, run:\n```\nls -lah\n```", "ls -lah"),
    ]

    passed = 0
    failed = 0

    for i, (input_text, expected) in enumerate(test_cases, 1):
        print(f"Teste {i}:")
        print(f"  Input: {input_text[:50]}...")
        result = parser.extract_command(input_text)

        if result == expected:
            print(f"  ✅ Passou - Extraiu: {result}\n")
            passed += 1
        else:
            print(f"  ❌ Falhou - Esperado: {expected}, Obteve: {result}\n")
            failed += 1

    print(
        f"\nResultado: {passed} passou, {failed} falhou de {len(test_cases)} testes")
    return failed == 0


if __name__ == "__main__":
    print("\n🚀 Iniciando testes...\n")

    # Teste de padrões
    parser_ok = test_parser_patterns()

    # Teste de resposta do LLM
    llm_ok = test_llm_response()

    print("\n" + "=" * 80)
    print("RESUMO DOS TESTES")
    print("=" * 80)
    print(f"Parser: {'✅ OK' if parser_ok else '❌ FALHOU'}")
    print(f"LLM Response: {'✅ OK' if llm_ok else '❌ FALHOU'}")
    print("=" * 80 + "\n")

    if parser_ok and llm_ok:
        print("🎉 Todos os testes passaram! O sistema está funcionando corretamente.\n")
        sys.exit(0)
    else:
        print("⚠️  Alguns testes falharam. Verifique a configuração.\n")
        sys.exit(1)
