"""Post-execution validators for agent output.

Implements output sanitization and quality checks to ensure agent responses
do not leak sensitive information and meet minimum quality standards.
"""

import logging
import re
from dataclasses import dataclass, field
from typing import List

logger = logging.getLogger(__name__)

# Patterns for sensitive data that should be redacted
SENSITIVE_PATTERNS = [
    # Passwords in config lines
    (r"(password\s+)\S+", r"\1[REDACTED]"),
    # Enable secrets
    (r"(enable\s+secret\s+\d\s+)\S+", r"\1[REDACTED]"),
    # SNMP community strings
    (r"(snmp-server\s+community\s+)\S+", r"\1[REDACTED]"),
    # TACACS/RADIUS keys
    (r"(key\s+)\S+", r"\1[REDACTED]"),
    # BGP/OSPF authentication keys
    (r"(authentication-key\s+)\S+", r"\1[REDACTED]"),
    # Generic secret patterns
    (r"(secret\s+\d\s+)\S+", r"\1[REDACTED]"),
    # SSH/API keys (long hex or base64 strings)
    (r"([A-Za-z0-9+/]{40,}={0,2})", r"[KEY_REDACTED]"),
    # Pre-shared keys
    (r"(pre-shared-key\s+)\S+", r"\1[REDACTED]"),
]


@dataclass
class ValidationResult:
    """Result of output validation."""

    valid: bool
    sanitized_output: str
    warnings: List[str] = field(default_factory=list)
    redaction_count: int = 0


class OutputValidator:
    """Post-execution output validator and sanitizer.

    Applies sanitization rules to strip sensitive data from tool outputs
    and agent responses, and performs quality checks.
    """

    def __init__(self, redact_secrets: bool = True,
                 min_response_length: int = 0,
                 max_response_length: int = 50000) -> None:
        """Initialize the validator.

        Args:
            redact_secrets: Whether to redact sensitive patterns.
            min_response_length: Minimum acceptable response length.
            max_response_length: Maximum acceptable response length.
        """
        self.redact_secrets = redact_secrets
        self.min_response_length = min_response_length
        self.max_response_length = max_response_length

    def sanitize(self, output: str) -> ValidationResult:
        """Sanitize output by redacting sensitive information.

        Args:
            output: Raw output text to sanitize.

        Returns:
            ValidationResult with sanitized output and metadata.
        """
        warnings: List[str] = []
        redaction_count = 0
        sanitized = output

        if self.redact_secrets:
            for pattern, replacement in SENSITIVE_PATTERNS:
                matches = re.findall(pattern, sanitized, re.IGNORECASE)
                if matches:
                    count = len(matches)
                    redaction_count += count
                    sanitized = re.sub(pattern, replacement, sanitized, flags=re.IGNORECASE)
                    logger.debug("Redacted %d instances of pattern: %s", count, pattern)

        if redaction_count > 0:
            warnings.append(
                f"Redacted {redaction_count} sensitive value(s) from output"
            )

        return ValidationResult(
            valid=True,
            sanitized_output=sanitized,
            warnings=warnings,
            redaction_count=redaction_count,
        )

    def check_quality(self, output: str) -> ValidationResult:
        """Check output quality (length, completeness).

        Args:
            output: Output text to validate.

        Returns:
            ValidationResult indicating quality check results.
        """
        warnings: List[str] = []

        if len(output) < self.min_response_length:
            warnings.append(
                f"Response too short ({len(output)} chars, minimum {self.min_response_length})"
            )
            return ValidationResult(
                valid=False,
                sanitized_output=output,
                warnings=warnings,
            )

        if len(output) > self.max_response_length:
            truncated = output[: self.max_response_length]
            warnings.append(
                f"Response truncated from {len(output)} to {self.max_response_length} chars"
            )
            return ValidationResult(
                valid=True,
                sanitized_output=truncated,
                warnings=warnings,
            )

        return ValidationResult(
            valid=True,
            sanitized_output=output,
            warnings=warnings,
        )

    def validate(self, output: str) -> ValidationResult:
        """Run full validation pipeline: sanitize then check quality.

        Args:
            output: Raw output to validate.

        Returns:
            Combined ValidationResult.
        """
        # Step 1: Sanitize
        sanitized_result = self.sanitize(output)

        # Step 2: Quality check on sanitized output
        quality_result = self.check_quality(sanitized_result.sanitized_output)

        # Merge results
        all_warnings = sanitized_result.warnings + quality_result.warnings
        return ValidationResult(
            valid=quality_result.valid,
            sanitized_output=quality_result.sanitized_output,
            warnings=all_warnings,
            redaction_count=sanitized_result.redaction_count,
        )
