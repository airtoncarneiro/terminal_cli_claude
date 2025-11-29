"""Agent module for orchestrating LLM-driven terminal automation."""

import logging
from dataclasses import dataclass
from typing import Optional

from .config import settings
from .executor import CommandExecutor, ExecutionResult
from .llm_client import OllamaClient
from .parser import CommandParser
from .safety import SafetyChecker

logger = logging.getLogger(__name__)


@dataclass
class AgentConfig:
    """Configuration for LLM Terminal Agent."""

    model: str = "llama2"
    max_iterations: int = 20
    auto_approve: bool = False
    enable_safety: bool = True
    verbose: bool = False


class LLMTerminalAgent:
    """Agent that uses LLM to execute terminal tasks iteratively."""

    SYSTEM_PROMPT = """You are a Linux terminal expert assistant. Your role is to help users accomplish tasks by providing shell commands.

CRITICAL RULES:
1. Provide ONE command at a time
2. Format your command clearly using: COMMAND: <your_command_here>
3. After each command execution, I will provide you with:
   - Return code
   - Standard output
   - Standard error
4. Based on the results, decide the next command or if the task is complete
5. If the task is complete, respond with "TASK COMPLETE" and a summary
6. Keep commands simple and safe
7. Explain what each command does briefly

Example interaction:
User: "install docker"
You: "COMMAND: sudo apt-get update
This updates the package list before installing Docker."

User provides result...
You: "COMMAND: sudo apt-get install -y docker.io
This installs Docker."

And so on until complete."""

    def __init__(self, config: Optional[AgentConfig] = None) -> None:
        """
        Initialize LLM Terminal Agent.

        Args:
            config: Agent configuration
        """
        self.config = config or AgentConfig()

        self.llm_client = OllamaClient(model=self.config.model)
        self.executor = CommandExecutor()
        self.parser = CommandParser()
        self.safety_checker = SafetyChecker(enabled=self.config.enable_safety)

        self.iteration_count = 0
        self.task_complete = False

    def execute_task(
        self,
        task: str,
        callback: Optional[callable] = None
    ) -> list[ExecutionResult]:
        """
        Execute task using iterative LLM interaction.

        Args:
            task: Task description from user
            callback: Optional callback function called after each iteration
                     Signature: callback(iteration, command, result, llm_response)

        Returns:
            List of ExecutionResult objects for all executed commands
        """
        logger.info(f"Starting task execution: {task}")

        results: list[ExecutionResult] = []
        context = f"Task: {task}\n\nProvide the first command to accomplish this task."

        for iteration in range(1, self.config.max_iterations + 1):
            self.iteration_count = iteration
            logger.info(f"Iteration {iteration}/{self.config.max_iterations}")

            # Get command from LLM
            llm_response = self._query_llm(context)

            if not llm_response:
                logger.error("Empty response from LLM")
                break

            # Check if task is complete
            if self.parser.is_complete_message(llm_response):
                logger.info("LLM indicates task is complete")
                self.task_complete = True
                if callback:
                    callback(iteration, None, None, llm_response)
                break

            # Extract command
            command = self.parser.extract_command(llm_response)

            if not command:
                logger.warning("No command extracted from LLM response")
                if callback:
                    callback(iteration, None, None, llm_response)
                continue

            # Safety check
            is_safe, warning = self.safety_checker.check_command(command)
            if not is_safe:
                logger.error(f"Unsafe command blocked: {command}")
                if callback:
                    callback(iteration, command, None,
                             warning or "Command blocked")
                break

            # Execute command
            result = self.executor.execute(command)
            results.append(result)

            # Update context for next iteration
            context = self._build_context(command, result)

            # Call callback if provided
            if callback:
                callback(iteration, command, result, llm_response)

            # Stop if command failed critically
            if not result.success and result.return_code < 0:
                logger.error(f"Critical failure in command execution")
                break

        logger.info(
            f"Task execution completed after {self.iteration_count} iterations")
        return results

    def _query_llm(self, prompt: str) -> str:
        """
        Query LLM with prompt.

        Args:
            prompt: Prompt text

        Returns:
            LLM response
        """
        try:
            logger.debug(f"Querying LLM with prompt length: {len(prompt)}")
            response = self.llm_client.generate(
                prompt=prompt,
                system_prompt=self.SYSTEM_PROMPT,
                stream=False
            )
            logger.debug(
                f"LLM response length: {len(response) if response else 0}")
            logger.debug(
                f"LLM response preview: {response[:200] if response else 'empty'}...")
            return response
        except Exception as e:
            logger.error(f"LLM query failed: {e}", exc_info=True)
            return ""

    def _build_context(self, command: str, result: ExecutionResult) -> str:
        """
        Build context for next LLM iteration based on execution result.

        Args:
            command: Executed command
            result: Execution result

        Returns:
            Context string for LLM
        """
        context = f"""Previous command executed:
COMMAND: {command}

Results:
Return Code: {result.return_code}
"""

        if result.stdout:
            # Truncate long output
            stdout = result.stdout[:1000] + \
                "..." if len(result.stdout) > 1000 else result.stdout
            context += f"Output:\n{stdout}\n"

        if result.stderr:
            stderr = result.stderr[:1000] + \
                "..." if len(result.stderr) > 1000 else result.stderr
            context += f"Errors:\n{stderr}\n"

        context += "\nProvide the next command or indicate if the task is complete."

        return context

    def get_execution_summary(self) -> dict[str, any]:
        """
        Get summary of agent execution.

        Returns:
            Dictionary with execution statistics
        """
        executor_summary = self.executor.get_summary()

        return {
            "iterations": self.iteration_count,
            "max_iterations": self.config.max_iterations,
            "task_complete": self.task_complete,
            "commands_executed": executor_summary["total_executions"],
            "successful_commands": executor_summary["successful"],
            "failed_commands": executor_summary["failed"],
            "success_rate": executor_summary["success_rate"]
        }

    def reset(self) -> None:
        """Reset agent state for new task."""
        self.iteration_count = 0
        self.task_complete = False
        self.executor.clear_history()
        self.llm_client.clear_history()
        logger.debug("Agent state reset")
