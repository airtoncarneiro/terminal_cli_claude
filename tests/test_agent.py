"""Tests for LLM Terminal Agent."""

import pytest

from llm_terminal_agent.agent import AgentConfig, LLMTerminalAgent
from llm_terminal_agent.executor import CommandExecutor, ExecutionResult
from llm_terminal_agent.parser import CommandParser
from llm_terminal_agent.safety import SafetyChecker


class TestCommandParser:
    """Tests for CommandParser."""

    def test_extract_command_with_command_prefix(self) -> None:
        """Test extracting command with COMMAND: prefix."""
        parser = CommandParser()
        text = "Let's list files.\nCOMMAND: ls -la"
        command = parser.extract_command(text)
        assert command == "ls -la"

    def test_extract_command_with_bash_block(self) -> None:
        """Test extracting command from bash code block."""
        parser = CommandParser()
        text = "Run this:\n```bash\necho 'hello'\n```"
        command = parser.extract_command(text)
        assert command == "echo 'hello'"

    def test_extract_command_with_backticks(self) -> None:
        """Test extracting command from backticks."""
        parser = CommandParser()
        text = "Execute `pwd` to see current directory"
        command = parser.extract_command(text)
        assert command == "pwd"

    def test_is_complete_message(self) -> None:
        """Test detecting task completion."""
        parser = CommandParser()
        assert parser.is_complete_message("Task complete! All done.")
        assert parser.is_complete_message("Installation finished successfully")
        assert not parser.is_complete_message("Run the next command")


class TestSafetyChecker:
    """Tests for SafetyChecker."""

    def test_dangerous_command_detection(self) -> None:
        """Test detection of dangerous commands."""
        checker = SafetyChecker(enabled=True)

        # Dangerous commands
        is_safe, _ = checker.check_command("rm -rf /")
        assert not is_safe

        is_safe, _ = checker.check_command("dd if=/dev/zero of=/dev/sda")
        assert not is_safe

        # Safe commands
        is_safe, _ = checker.check_command("ls -la")
        assert is_safe

        is_safe, _ = checker.check_command("echo 'hello'")
        assert is_safe

    def test_disabled_safety_checks(self) -> None:
        """Test that disabled checker allows all commands."""
        checker = SafetyChecker(enabled=False)

        is_safe, _ = checker.check_command("rm -rf /")
        assert is_safe  # Should pass when disabled

    def test_risk_level_assessment(self) -> None:
        """Test risk level assessment."""
        checker = SafetyChecker(enabled=True)

        assert checker.get_risk_level("ls") == "low"
        assert checker.get_risk_level("sudo apt install") == "medium"
        assert checker.get_risk_level("rm -rf /") == "critical"


class TestCommandExecutor:
    """Tests for CommandExecutor."""

    def test_execute_simple_command(self) -> None:
        """Test executing a simple command."""
        executor = CommandExecutor()
        result = executor.execute("echo 'test'")

        assert result.success
        assert result.return_code == 0
        assert "test" in result.stdout

    def test_execute_failing_command(self) -> None:
        """Test executing a command that fails."""
        executor = CommandExecutor()
        result = executor.execute("false")

        assert not result.success
        assert result.return_code != 0

    def test_execution_history(self) -> None:
        """Test execution history tracking."""
        executor = CommandExecutor()

        executor.execute("echo 'test1'")
        executor.execute("echo 'test2'")

        assert len(executor.execution_history) == 2
        assert executor.get_last_result().command == "echo 'test2'"

    def test_get_summary(self) -> None:
        """Test execution summary."""
        executor = CommandExecutor()

        executor.execute("true")
        executor.execute("false")

        summary = executor.get_summary()

        assert summary["total_executions"] == 2
        assert summary["successful"] == 1
        assert summary["failed"] == 1
        assert summary["success_rate"] == 50.0


class TestAgentConfig:
    """Tests for AgentConfig."""

    def test_default_config(self) -> None:
        """Test default configuration values."""
        config = AgentConfig()

        assert config.model == "llama2"
        assert config.max_iterations == 20
        assert config.auto_approve is False
        assert config.enable_safety is True
        assert config.verbose is False

    def test_custom_config(self) -> None:
        """Test custom configuration."""
        config = AgentConfig(
            model="codellama",
            max_iterations=10,
            auto_approve=True
        )

        assert config.model == "codellama"
        assert config.max_iterations == 10
        assert config.auto_approve is True


@pytest.mark.integration
class TestLLMTerminalAgent:
    """Integration tests for LLMTerminalAgent."""

    def test_agent_initialization(self) -> None:
        """Test agent initialization."""
        config = AgentConfig(model="llama2")
        agent = LLMTerminalAgent(config)

        assert agent.config.model == "llama2"
        assert agent.iteration_count == 0
        assert agent.task_complete is False

    def test_agent_reset(self) -> None:
        """Test agent reset."""
        agent = LLMTerminalAgent()
        agent.iteration_count = 5
        agent.task_complete = True

        agent.reset()

        assert agent.iteration_count == 0
        assert agent.task_complete is False
