"""Parser module for extracting commands from LLM responses."""

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)


class CommandParser:
    """Parser for extracting shell commands from LLM responses."""

    # Patterns for command extraction (ordered by priority)
    PATTERNS = [
        r"COMMAND:\s*(.+?)(?:\n|$)",  # COMMAND: <cmd>
        r"```bash\s*\n?(.+?)\n?```",  # ```bash ... ```
        r"```sh\s*\n?(.+?)\n?```",  # ```sh ... ```
        r"```shell\s*\n?(.+?)\n?```",  # ```shell ... ```
        r"```\s*\n?(.+?)\n?```",  # ``` ... ```
        r"`([^`\n]+)`",  # `cmd` (single line only)
        r"^\$\s*(.+?)$",  # $ cmd
        r"^>\s*(.+?)$",  # > cmd
        r"^#\s*(.+?)$",  # # cmd (sometimes used in examples)
    ]

    def __init__(self) -> None:
        """Initialize command parser."""
        self.compiled_patterns = [re.compile(pattern, re.MULTILINE | re.DOTALL)
                                  for pattern in self.PATTERNS]

    def extract_command(self, text: str) -> Optional[str]:
        """
        Extract shell command from LLM response text.

        Args:
            text: LLM response text

        Returns:
            Extracted command or None if no command found
        """
        if not text or not text.strip():
            logger.warning("Empty text provided to extract_command")
            return None

        logger.debug(f"Attempting to extract command from text: {text[:300]}")

        # Try each pattern in order
        for i, pattern in enumerate(self.compiled_patterns):
            match = pattern.search(text)
            if match:
                command = match.group(1).strip()
                logger.debug(f"Pattern {i} matched: {pattern.pattern}")
                logger.debug(f"Raw extracted command: {command}")

                cleaned = self._clean_command(command)
                logger.debug(f"Cleaned command: {cleaned}")

                return cleaned

        # If no pattern matches, check if entire text looks like a command
        text_stripped = text.strip()

        # Split by newlines and check each line
        lines = [line.strip()
                 for line in text_stripped.split('\n') if line.strip()]

        for line in lines:
            if self._looks_like_command(line):
                logger.debug(f"Line appears to be a direct command: {line}")
                return self._clean_command(line)

        logger.warning(f"No command found in text: {text[:200]}...")
        logger.debug(f"Full text for debugging:\n{text}")

        return None

    def _clean_command(self, command: str) -> str:
        """
        Clean and normalize extracted command.

        Args:
            command: Raw extracted command

        Returns:
            Cleaned command string
        """
        # Remove extra whitespace
        command = " ".join(command.split())

        # Remove trailing punctuation that isn't part of command
        command = command.rstrip(".,;:")

        # Remove shell prompt indicators
        command = re.sub(r"^[\$#>]\s*", "", command)

        return command

    def _looks_like_command(self, text: str) -> bool:
        """
        Check if text looks like a shell command.

        Args:
            text: Text to check

        Returns:
            True if text appears to be a command
        """
        # Common command indicators
        command_indicators = [
            text.startswith(("sudo", "apt", "yum", "dnf", "pacman")),
            text.startswith(("cd", "ls", "cp", "mv", "rm", "mkdir")),
            text.startswith(("docker", "kubectl", "git", "python", "pip")),
            text.startswith(("wget", "curl", "ssh", "scp", "rsync")),
            text.startswith(("systemctl", "service", "journalctl")),
            text.startswith(("export", "source", "echo", "cat", "grep")),
            text.startswith(("find", "chmod", "chown", "tar", "gzip")),
            text.startswith(("ps", "kill", "top", "htop", "free")),
            "|" in text or ">" in text or "<" in text,  # Pipes and redirects
            "&&" in text or "||" in text,  # Command chaining
        ]

        # Check if relatively short (commands are typically short)
        is_reasonable_length = len(text.split()) <= 50

        return any(command_indicators) and is_reasonable_length

    def is_complete_message(self, text: str) -> bool:
        """
        Check if LLM response indicates task completion.

        Args:
            text: LLM response text

        Returns:
            True if task appears complete
        """
        completion_phrases = [
            "task complete",
            "task is complete",
            "all done",
            "finished",
            "successfully completed",
            "all set",
            "installation complete",
            "configuration complete",
            "no further action",
            "nothing more to do",
            "that's it",
            "we're done",
        ]

        text_lower = text.lower()

        # Check for explicit completion phrases
        has_completion_phrase = any(
            phrase in text_lower for phrase in completion_phrases)

        # Avoid false positives - if there's a command, it's not complete
        has_command = self.extract_command(text) is not None

        # Only return True if completion phrase exists AND no command is present
        return has_completion_phrase and not has_command

    def extract_explanation(self, text: str, command: str) -> str:
        """
        Extract explanation text separate from command.

        Args:
            text: Full LLM response
            command: Extracted command

        Returns:
            Explanation text without the command
        """
        # Remove command from text
        explanation = text
        for pattern in self.compiled_patterns:
            explanation = pattern.sub("", explanation)

        # Also remove the raw command if it appears
        explanation = explanation.replace(command, "")

        # Clean up
        explanation = explanation.strip()
        explanation = re.sub(r"\n{3,}", "\n\n", explanation)  # Max 2 newlines

        return explanation if explanation else "Executing command..."
