"""Command executor module for running shell commands."""

import logging
import shlex
import subprocess
from dataclasses import dataclass
from typing import Optional

from .config import settings

logger = logging.getLogger(__name__)


@dataclass
class ExecutionResult:
    """Result of command execution."""

    command: str
    return_code: int
    stdout: str
    stderr: str
    success: bool
    error_message: Optional[str] = None

    def __str__(self) -> str:
        """
        String representation of execution result.

        Returns:
            Formatted result string
        """
        status = "✅ SUCCESS" if self.success else "❌ FAILED"
        output = f"{status}\n"
        output += f"Command: {self.command}\n"
        output += f"Return Code: {self.return_code}\n"

        if self.stdout:
            output += f"\nStdout:\n{self.stdout}\n"

        if self.stderr:
            output += f"\nStderr:\n{self.stderr}\n"

        if self.error_message:
            output += f"\nError: {self.error_message}\n"

        return output


class CommandExecutor:
    """Executor for running shell commands safely."""

    def __init__(
        self,
        shell: Optional[str] = None,
        timeout: Optional[int] = None,
        working_directory: Optional[str] = None
    ) -> None:
        """
        Initialize command executor.

        Args:
            shell: Shell to use for execution
            timeout: Command timeout in seconds
            working_directory: Working directory for commands
        """
        self.shell = shell or settings.shell
        self.timeout = timeout or settings.command_timeout
        self.working_directory = working_directory
        self.execution_history: list[ExecutionResult] = []

    def execute(self, command: str, capture_output: bool = True) -> ExecutionResult:
        """
        Execute shell command.

        Args:
            command: Command to execute
            capture_output: Whether to capture stdout/stderr

        Returns:
            ExecutionResult object with command output and status
        """
        logger.info(f"Executing command: {command}")

        try:
            # Use shell=True for complex commands with pipes, redirects, etc.
            result = subprocess.run(
                command,
                shell=True,
                executable=self.shell,
                capture_output=capture_output,
                text=True,
                timeout=self.timeout,
                cwd=self.working_directory
            )

            execution_result = ExecutionResult(
                command=command,
                return_code=result.returncode,
                stdout=result.stdout.strip() if result.stdout else "",
                stderr=result.stderr.strip() if result.stderr else "",
                success=result.returncode == 0
            )

            logger.info(f"Command completed with return code: {result.returncode}")

            if result.returncode != 0:
                logger.warning(f"Command failed: {command}")
                logger.warning(f"Stderr: {result.stderr}")

            self.execution_history.append(execution_result)
            return execution_result

        except subprocess.TimeoutExpired:
            error_msg = f"Command timed out after {self.timeout} seconds"
            logger.error(f"{error_msg}: {command}")

            execution_result = ExecutionResult(
                command=command,
                return_code=-1,
                stdout="",
                stderr=error_msg,
                success=False,
                error_message=error_msg
            )

            self.execution_history.append(execution_result)
            return execution_result

        except Exception as e:
            error_msg = f"Execution error: {str(e)}"
            logger.error(f"{error_msg} for command: {command}")

            execution_result = ExecutionResult(
                command=command,
                return_code=-1,
                stdout="",
                stderr=str(e),
                success=False,
                error_message=error_msg
            )

            self.execution_history.append(execution_result)
            return execution_result

    def execute_with_validation(
        self,
        command: str,
        expected_return_code: int = 0
    ) -> ExecutionResult:
        """
        Execute command and validate return code.

        Args:
            command: Command to execute
            expected_return_code: Expected return code for success

        Returns:
            ExecutionResult object
        """
        result = self.execute(command)

        if result.return_code != expected_return_code:
            result.success = False
            result.error_message = (
                f"Expected return code {expected_return_code}, "
                f"got {result.return_code}"
            )

        return result

    def test_command(self, command: str) -> bool:
        """
        Test if command exists/is valid without executing.

        Args:
            command: Command to test

        Returns:
            True if command appears valid
        """
        # Extract the base command (first word)
        try:
            parts = shlex.split(command)
            if not parts:
                return False

            base_command = parts[0]

            # Test if command exists using 'which' or 'command -v'
            test_result = subprocess.run(
                ["which", base_command],
                capture_output=True,
                timeout=5
            )

            return test_result.returncode == 0

        except Exception as e:
            logger.warning(f"Failed to test command: {e}")
            return False

    def get_last_result(self) -> Optional[ExecutionResult]:
        """
        Get last execution result.

        Returns:
            Last ExecutionResult or None if no executions
        """
        if self.execution_history:
            return self.execution_history[-1]
        return None

    def clear_history(self) -> None:
        """Clear execution history."""
        self.execution_history.clear()
        logger.debug("Execution history cleared")

    def get_summary(self) -> dict[str, int]:
        """
        Get summary of execution history.

        Returns:
            Dictionary with execution statistics
        """
        total = len(self.execution_history)
        successful = sum(1 for r in self.execution_history if r.success)
        failed = total - successful

        return {
            "total_executions": total,
            "successful": successful,
            "failed": failed,
            "success_rate": (successful / total * 100) if total > 0 else 0
        }
