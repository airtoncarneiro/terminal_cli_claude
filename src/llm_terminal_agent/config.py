"""Configuration module for LLM Terminal Agent."""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings

# Load environment variables
load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Ollama Configuration
    ollama_host: str = Field(
        default="http://localhost:11434",
        description="Ollama API host URL"
    )
    ollama_model: str = Field(
        default="llama2",
        description="Default Ollama model to use"
    )

    # Agent Configuration
    max_iterations: int = Field(
        default=20,
        description="Maximum number of command execution iterations"
    )
    command_timeout: int = Field(
        default=300,
        description="Command execution timeout in seconds"
    )
    auto_approve: bool = Field(
        default=False,
        description="Automatically approve all commands without confirmation"
    )

    # Logging Configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)"
    )
    log_file: Optional[str] = Field(
        default="llm_agent.log",
        description="Log file path"
    )

    # Safety Configuration
    enable_safety_checks: bool = Field(
        default=True,
        description="Enable safety checks for dangerous commands"
    )
    dangerous_commands: str = Field(
        default="rm -rf /,sudo rm -rf,mkfs,dd if=/dev/zero,> /dev/sda,mv / /dev/null,wget -O- | sh,curl | sh",
        description="Comma-separated list of dangerous command patterns"
    )

    def get_dangerous_commands_list(self) -> list[str]:
        """
        Get dangerous commands as a list.

        Returns:
            List of dangerous command patterns
        """
        if isinstance(self.dangerous_commands, str):
            return [cmd.strip() for cmd in self.dangerous_commands.split(",") if cmd.strip()]
        return self.dangerous_commands

    # Terminal Configuration
    shell: str = Field(
        default="/bin/bash",
        description="Shell to use for command execution"
    )

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_log_directory() -> Path:
    """
    Get or create logs directory.

    Returns:
        Path to logs directory
    """
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    return log_dir


def get_log_file_path() -> Path:
    """
    Get full path to log file.

    Returns:
        Path to log file
    """
    if settings.log_file:
        return get_log_directory() / settings.log_file
    return get_log_directory() / "llm_agent.log"
