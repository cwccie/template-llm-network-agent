"""Tests for the agent graph (state machine)."""

from template_llm_network_agent.agent.graph import AgentGraph
from template_llm_network_agent.agent.state import NodeName
from template_llm_network_agent.config.settings import AgentSettings


class TestAgentGraph:
    def test_graph_runs_to_completion(self):
        graph = AgentGraph()
        state = graph.run("show BGP neighbors on rtr-edge-01")
        assert state.is_done
        assert state.current_node == NodeName.DONE
        assert state.final_answer != ""

    def test_graph_uses_tools(self):
        graph = AgentGraph()
        state = graph.run("show interfaces on sw-core-01")
        assert len(state.tool_results) > 0

    def test_graph_respects_max_iterations(self):
        settings = AgentSettings(max_iterations=1)
        graph = AgentGraph(settings=settings)
        state = graph.run("complex multi-step query")
        assert state.iteration <= 2  # allow plan + decide cycle
        assert state.is_done

    def test_graph_blocks_dangerous_command(self):
        graph = AgentGraph()
        # The mock plan won't generate a reload command, but we can test
        # the safety guard integration directly
        check = graph.safety.check_command("reload")
        assert not check.allowed

    def test_graph_with_custom_settings(self):
        settings = AgentSettings(
            llm_provider="anthropic",
            guardrail_mode="warn",
        )
        graph = AgentGraph(settings=settings)
        assert graph.settings.llm_provider == "anthropic"
        assert graph.safety.mode == "warn"
