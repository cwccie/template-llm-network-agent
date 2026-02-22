"""Tests for configuration management."""

import os

from template_llm_network_agent.config.defaults import DEFAULT_SETTINGS
from template_llm_network_agent.config.settings import AgentSettings


class TestDefaults:
    def test_defaults_exist(self):
        assert "llm_provider" in DEFAULT_SETTINGS
        assert "llm_model" in DEFAULT_SETTINGS
        assert "blocked_commands" in DEFAULT_SETTINGS

    def test_default_blocked_commands(self):
        assert "reload" in DEFAULT_SETTINGS["blocked_commands"]
        assert "write erase" in DEFAULT_SETTINGS["blocked_commands"]


class TestAgentSettings:
    def test_default_settings(self):
        settings = AgentSettings()
        assert settings.llm_provider == "openai"
        assert settings.llm_model == "gpt-4"
        assert settings.llm_temperature == 0.0
        assert settings.max_iterations == 10

    def test_custom_settings(self):
        settings = AgentSettings(
            llm_provider="anthropic",
            llm_model="claude-3",
            max_iterations=5,
        )
        assert settings.llm_provider == "anthropic"
        assert settings.max_iterations == 5

    def test_from_env(self):
        os.environ["AGENT_LLM_PROVIDER"] = "google"
        os.environ["AGENT_LLM_MODEL"] = "gemini-pro"
        os.environ["AGENT_MAX_ITERATIONS"] = "20"
        try:
            settings = AgentSettings.from_env()
            assert settings.llm_provider == "google"
            assert settings.llm_model == "gemini-pro"
            assert settings.max_iterations == 20
        finally:
            del os.environ["AGENT_LLM_PROVIDER"]
            del os.environ["AGENT_LLM_MODEL"]
            del os.environ["AGENT_MAX_ITERATIONS"]

    def test_from_dict(self):
        data = {
            "llm": {
                "provider": "ollama",
                "model": "llama3",
                "temperature": 0.5,
            },
            "agent": {
                "max_iterations": 15,
                "tool_timeout": 60,
            },
            "guardrails": {
                "mode": "warn",
            },
        }
        settings = AgentSettings.from_dict(data)
        assert settings.llm_provider == "ollama"
        assert settings.llm_model == "llama3"
        assert settings.llm_temperature == 0.5
        assert settings.max_iterations == 15
        assert settings.tool_timeout == 60
        assert settings.guardrail_mode == "warn"

    def test_validate_valid_settings(self):
        settings = AgentSettings()
        assert settings.validate_settings() is None

    def test_validate_invalid_provider(self):
        settings = AgentSettings(llm_provider="invalid_provider")
        error = settings.validate_settings()
        assert error is not None
        assert "invalid_provider" in error

    def test_validate_invalid_guardrail_mode(self):
        settings = AgentSettings(guardrail_mode="invalid_mode")
        error = settings.validate_settings()
        assert error is not None
        assert "invalid_mode" in error
