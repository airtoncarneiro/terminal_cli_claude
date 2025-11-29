"""LLM Terminal Agent - AI-powered terminal assistant."""

from .agent import AgentConfig, LLMTerminalAgent
from .config import settings
from .executor import CommandExecutor, ExecutionResult
from .llm_client import OllamaClient
from .parser import CommandParser
from .safety import SafetyChecker

__version__ = "0.1.0"
__all__ = [
    "LLMTerminalAgent",
    "AgentConfig",
    "OllamaClient",
    "CommandExecutor",
    "ExecutionResult",
    "CommandParser",
    "SafetyChecker",
    "settings",
]
