"""Safety module for detecting dangerous commands."""

import logging
import re
from typing import Optional

from .config import settings

logger = logging.getLogger(__name__)


class SafetyChecker:
    """Checker for identifying potentially dangerous shell commands."""

    def __init__(self, enabled: bool = True) -> None:
        """
        Initialize safety checker.

        Args:
            enabled: Whether safety checks are enabled
        """
        self.enabled = enabled
        self.dangerous_patterns = self._compile_patterns()

    def _compile_patterns(self) -> list[re.Pattern[str]]:
        """
        Compile regex patterns for dangerous commands.

        Returns:
            List of compiled regex patterns
        """
        patterns = []

        # Add configured dangerous commands
        dangerous_cmds = settings.get_dangerous_commands_list()
        for cmd in dangerous_cmds:
            # Escape special regex characters except wildcards
            escaped = re.escape(cmd)
            pattern = re.compile(escaped, re.IGNORECASE)
            patterns.append(pattern)

        # Additional dangerous patterns
        additional = [
            r"rm\s+-rf\s+/",  # Remove root
            r"rm\s+-rf\s+\*",  # Remove everything
            r">\s*/dev/sd[a-z]",  # Write to disk
            r"dd\s+if=/dev/zero",  # Zero out disk
            r"mkfs\.\w+\s+/dev/",  # Format disk
            r":(){ :|:& };:",  # Fork bomb
            r"wget.*\|\s*sh",  # Download and execute
            r"curl.*\|\s*bash",  # Download and execute
            r"chmod\s+777\s+-R\s+/",  # Dangerous permissions on root
        ]

        for pattern_str in additional:
            patterns.append(re.compile(pattern_str, re.IGNORECASE))

        return patterns

    def check_command(self, command: str) -> tuple[bool, Optional[str]]:
        """
        Check if command is potentially dangerous.

        Args:
            command: Shell command to check

        Returns:
            Tuple of (is_safe, warning_message)
            - is_safe: True if command is safe, False if dangerous
            - warning_message: Explanation of danger if unsafe, None if safe
        """
        if not self.enabled:
            logger.debug("Safety checks disabled")
            return True, None

        if not command or not command.strip():
            return True, None

        command_lower = command.lower()

        # Check against patterns
        for pattern in self.dangerous_patterns:
            if pattern.search(command):
                warning = (
                    f"⚠️  DANGEROUS COMMAND DETECTED ⚠️\n"
                    f"Pattern matched: {pattern.pattern}\n"
                    f"Command: {command}\n"
                    f"This command could cause system damage or data loss."
                )
                logger.warning(f"Dangerous command blocked: {command}")
                return False, warning

        # Additional heuristic checks
        if self._has_suspicious_patterns(command_lower):
            warning = (
                f"⚠️  SUSPICIOUS COMMAND DETECTED ⚠️\n"
                f"Command: {command}\n"
                f"This command has suspicious characteristics."
            )
            logger.warning(f"Suspicious command detected: {command}")
            return False, warning

        logger.debug(f"Command passed safety check: {command}")
        return True, None

    def _has_suspicious_patterns(self, command: str) -> bool:
        """
        Check for suspicious command patterns.

        Args:
            command: Command to check (lowercase)

        Returns:
            True if suspicious patterns found
        """
        suspicious = [
            # Multiple pipes to shell
            command.count("|") > 3,
            # Multiple sudo in one command
            command.count("sudo") > 2,
            # Chained rm commands
            "rm" in command and ";" in command and command.count("rm") > 1,
            # Encrypted/encoded content (potential obfuscation)
            bool(re.search(r"base64|xxd|openssl\s+enc", command)),
            # Network + shell execution
            ("wget" in command or "curl" in command) and (
                "sh" in command or "bash" in command),
        ]

        return any(suspicious)

    def get_risk_level(self, command: str) -> str:
        """
        Assess risk level of command.

        Args:
            command: Command to assess

        Returns:
            Risk level: 'low', 'medium', 'high', or 'critical'
        """
        if not self.enabled:
            return "unknown"

        is_safe, warning = self.check_command(command)

        if not is_safe:
            # Critical if matches dangerous patterns
            if any(pattern.search(command) for pattern in self.dangerous_patterns[:5]):
                return "critical"
            return "high"

        # Medium risk indicators
        medium_indicators = [
            "sudo" in command.lower(),
            "chmod" in command.lower(),
            "chown" in command.lower(),
            "|" in command,
            ">" in command or ">>" in command,
        ]

        if any(medium_indicators):
            return "medium"

        return "low"

    def enable(self) -> None:
        """Enable safety checks."""
        self.enabled = True
        logger.info("Safety checks enabled")

    def disable(self) -> None:
        """Disable safety checks (not recommended)."""
        self.enabled = False
        logger.warning(
            "⚠️  Safety checks disabled - use with extreme caution!")
