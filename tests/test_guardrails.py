"""Tests for safety guardrails and output validators."""

from template_llm_network_agent.guardrails.safety import SafetyGuard
from template_llm_network_agent.guardrails.validators import OutputValidator


class TestSafetyGuard:
    def test_safe_command_allowed(self):
        guard = SafetyGuard(mode="enforce")
        result = guard.check_command("show ip bgp summary")
        assert result.allowed

    def test_reload_blocked(self):
        guard = SafetyGuard(mode="enforce")
        result = guard.check_command("reload")
        assert not result.allowed
        assert "dangerous" in result.reason.lower() or "blocked" in result.reason.lower()

    def test_write_erase_blocked(self):
        guard = SafetyGuard(mode="enforce")
        result = guard.check_command("write erase")
        assert not result.allowed

    def test_debug_all_blocked(self):
        guard = SafetyGuard(mode="enforce")
        result = guard.check_command("debug all")
        assert not result.allowed

    def test_erase_startup_blocked(self):
        guard = SafetyGuard(mode="enforce")
        result = guard.check_command("erase startup-config")
        assert not result.allowed

    def test_show_commands_allowed(self):
        guard = SafetyGuard(mode="enforce")
        safe_commands = [
            "show running-config",
            "show ip interface brief",
            "show ip bgp summary",
            "show version",
            "show ip route",
        ]
        for cmd in safe_commands:
            result = guard.check_command(cmd)
            assert result.allowed, f"Command should be allowed: {cmd}"

    def test_warn_mode_allows_dangerous(self):
        guard = SafetyGuard(mode="warn")
        result = guard.check_command("reload")
        assert result.allowed
        assert result.reason is not None

    def test_disable_mode_allows_everything(self):
        guard = SafetyGuard(mode="disable")
        result = guard.check_command("write erase")
        assert result.allowed

    def test_device_scope_authorized(self):
        guard = SafetyGuard(authorized_devices=["rtr-01", "sw-01"])
        result = guard.check_device_scope("rtr-01")
        assert result.allowed

    def test_device_scope_unauthorized(self):
        guard = SafetyGuard(
            mode="enforce",
            authorized_devices=["rtr-01", "sw-01"],
        )
        result = guard.check_device_scope("rtr-99")
        assert not result.allowed

    def test_device_scope_empty_allows_all(self):
        guard = SafetyGuard(authorized_devices=[])
        result = guard.check_device_scope("any-device")
        assert result.allowed

    def test_run_all_checks_passes(self):
        guard = SafetyGuard(mode="enforce")
        result = guard.run_all_checks("show version", device="rtr-01")
        assert result.allowed

    def test_run_all_checks_blocks_dangerous(self):
        guard = SafetyGuard(mode="enforce")
        result = guard.run_all_checks("reload", device="rtr-01")
        assert not result.allowed

    def test_run_all_checks_blocks_scope(self):
        guard = SafetyGuard(
            mode="enforce",
            authorized_devices=["rtr-01"],
        )
        result = guard.run_all_checks("show version", device="rtr-99")
        assert not result.allowed


class TestOutputValidator:
    def test_clean_output_passes(self):
        validator = OutputValidator()
        result = validator.validate("Interface GigabitEthernet0/0 is up")
        assert result.valid
        assert result.redaction_count == 0

    def test_password_redacted(self):
        validator = OutputValidator()
        result = validator.sanitize("enable password MySecretPass123")
        assert "[REDACTED]" in result.sanitized_output
        assert "MySecretPass123" not in result.sanitized_output
        assert result.redaction_count > 0

    def test_snmp_community_redacted(self):
        validator = OutputValidator()
        result = validator.sanitize("snmp-server community PublicReadOnly")
        assert "[REDACTED]" in result.sanitized_output
        assert "PublicReadOnly" not in result.sanitized_output

    def test_no_redaction_when_disabled(self):
        validator = OutputValidator(redact_secrets=False)
        result = validator.sanitize("password MySecret")
        assert "MySecret" in result.sanitized_output

    def test_quality_check_too_short(self):
        validator = OutputValidator(min_response_length=100)
        result = validator.check_quality("short")
        assert not result.valid

    def test_quality_check_truncation(self):
        validator = OutputValidator(max_response_length=10)
        result = validator.check_quality("a" * 100)
        assert result.valid
        assert len(result.sanitized_output) == 10

    def test_full_validation_pipeline(self):
        validator = OutputValidator()
        output = "password SuperSecret\ninterface Gi0/0 is up"
        result = validator.validate(output)
        assert result.valid
        assert "SuperSecret" not in result.sanitized_output
        assert "interface Gi0/0 is up" in result.sanitized_output
