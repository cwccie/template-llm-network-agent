"""Pre-execution safety checks for the network agent.

Implements three layers of protection:
1. Dangerous command blocking -- prevents destructive commands from executing
2. Device scope validation -- ensures operations target authorized devices only
3. Change window enforcement -- restricts write operations to approved time windows
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional

logger = logging.getLogger(__name__)

# Default list of dangerous command patterns (case-insensitive regex)
DEFAULT_DANGEROUS_PATTERNS: List[str] = [
    r"\breload\b",
    r"\bwrite\s+erase\b",
    r"\berase\s+startup-config\b",
    r"\bdebug\s+all\b",
    r"\bformat\b",
    r"\bdelete\s+/force\b",
    r"\bno\s+shutdown\b.*\ball\b",
    r"\bshutdown\b(?!.*\bshow\b)",
    r"\bclear\s+counters\s+all\b",
    r"\bconfig\s+replace\b",
]


@dataclass
class SafetyCheckResult:
    """Result of a safety check."""

    allowed: bool
    reason: Optional[str] = None
    check_name: str = ""


@dataclass
class SafetyGuard:
    """Pre-execution safety gate for agent tool calls.

    Attributes:
        mode: One of 'enforce' (block), 'warn' (log but allow), 'disable' (skip all checks).
        blocked_patterns: Regex patterns for dangerous commands.
        authorized_devices: If non-empty, only these devices can be targeted.
        change_window_enabled: Whether to enforce change windows.
        change_window_start: Hour (0-23) when changes are allowed.
        change_window_end: Hour (0-23) when changes stop being allowed.
        change_window_tz: Timezone name for change window evaluation.
    """

    mode: str = "enforce"
    blocked_patterns: List[str] = field(default_factory=lambda: list(DEFAULT_DANGEROUS_PATTERNS))
    authorized_devices: List[str] = field(default_factory=list)
    change_window_enabled: bool = False
    change_window_start: int = 22
    change_window_end: int = 6
    change_window_tz: str = "UTC"

    def check_command(self, command: str) -> SafetyCheckResult:
        """Check if a command string contains dangerous patterns.

        Args:
            command: The CLI command to validate.

        Returns:
            SafetyCheckResult indicating whether the command is allowed.
        """
        if self.mode == "disable":
            return SafetyCheckResult(allowed=True, check_name="command_safety")

        command_lower = command.lower().strip()
        for pattern in self.blocked_patterns:
            if re.search(pattern, command_lower, re.IGNORECASE):
                result = SafetyCheckResult(
                    allowed=False,
                    reason=f"Blocked dangerous command matching pattern: {pattern}",
                    check_name="command_safety",
                )
                if self.mode == "warn":
                    logger.warning(
                        "SAFETY WARNING (non-blocking): %s -- command: %s",
                        result.reason, command,
                    )
                    return SafetyCheckResult(allowed=True, reason=result.reason,
                                             check_name="command_safety")
                logger.warning("SAFETY BLOCK: %s -- command: %s", result.reason, command)
                return result

        return SafetyCheckResult(allowed=True, check_name="command_safety")

    def check_device_scope(self, device: str) -> SafetyCheckResult:
        """Check if a device is within the authorized scope.

        Args:
            device: Device name to validate.

        Returns:
            SafetyCheckResult indicating whether the device is authorized.
        """
        if self.mode == "disable":
            return SafetyCheckResult(allowed=True, check_name="device_scope")

        if not self.authorized_devices:
            # Empty list means all devices are authorized
            return SafetyCheckResult(allowed=True, check_name="device_scope")

        if device in self.authorized_devices:
            return SafetyCheckResult(allowed=True, check_name="device_scope")

        result = SafetyCheckResult(
            allowed=False,
            reason=f"Device '{device}' is not in the authorized device list",
            check_name="device_scope",
        )
        if self.mode == "warn":
            logger.warning("SCOPE WARNING (non-blocking): %s", result.reason)
            return SafetyCheckResult(allowed=True, reason=result.reason,
                                     check_name="device_scope")
        logger.warning("SCOPE BLOCK: %s", result.reason)
        return result

    def check_change_window(self) -> SafetyCheckResult:
        """Check if the current time is within the approved change window.

        Returns:
            SafetyCheckResult indicating whether changes are currently allowed.
        """
        if self.mode == "disable" or not self.change_window_enabled:
            return SafetyCheckResult(allowed=True, check_name="change_window")

        now = datetime.now(tz=timezone.utc)
        current_hour = now.hour

        # Handle windows that cross midnight (e.g., 22:00 - 06:00)
        if self.change_window_start <= self.change_window_end:
            in_window = self.change_window_start <= current_hour < self.change_window_end
        else:
            in_window = (
                current_hour >= self.change_window_start
                or current_hour < self.change_window_end
            )

        if in_window:
            return SafetyCheckResult(allowed=True, check_name="change_window")

        result = SafetyCheckResult(
            allowed=False,
            reason=(
                f"Outside change window "
                f"({self.change_window_start:02d}:00-{self.change_window_end:02d}:00 "
                f"{self.change_window_tz}). Current hour: {current_hour:02d}:00 UTC"
            ),
            check_name="change_window",
        )
        if self.mode == "warn":
            logger.warning("WINDOW WARNING (non-blocking): %s", result.reason)
            return SafetyCheckResult(allowed=True, reason=result.reason,
                                     check_name="change_window")
        logger.warning("WINDOW BLOCK: %s", result.reason)
        return result

    def run_all_checks(self, command: str, device: Optional[str] = None,
                       is_write: bool = False) -> SafetyCheckResult:
        """Run all applicable safety checks.

        Args:
            command: The command to validate.
            device: Optional device name to scope-check.
            is_write: Whether this is a write/config operation (triggers change window check).

        Returns:
            First failing SafetyCheckResult, or a passing result if all checks pass.
        """
        # Check 1: Dangerous command
        result = self.check_command(command)
        if not result.allowed:
            return result

        # Check 2: Device scope
        if device:
            result = self.check_device_scope(device)
            if not result.allowed:
                return result

        # Check 3: Change window (only for write operations)
        if is_write:
            result = self.check_change_window()
            if not result.allowed:
                return result

        return SafetyCheckResult(allowed=True, check_name="all")
