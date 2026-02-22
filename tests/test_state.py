"""Tests for agent state management."""

from template_llm_network_agent.agent.state import AgentState, Message, NodeName


class TestMessage:
    def test_message_creation(self):
        msg = Message(role="user", content="hello")
        assert msg.role == "user"
        assert msg.content == "hello"
        assert msg.tool_name is None

    def test_message_with_tool(self):
        msg = Message(role="tool", content="output", tool_name="ping",
                      tool_args={"target": "8.8.8.8"})
        assert msg.tool_name == "ping"
        assert msg.tool_args["target"] == "8.8.8.8"

    def test_message_to_dict(self):
        msg = Message(role="assistant", content="plan")
        d = msg.to_dict()
        assert d["role"] == "assistant"
        assert d["content"] == "plan"
        assert "tool_name" not in d

    def test_message_to_dict_with_tool(self):
        msg = Message(role="tool", content="result", tool_name="show_config")
        d = msg.to_dict()
        assert d["tool_name"] == "show_config"


class TestAgentState:
    def test_initial_state(self):
        state = AgentState(query="test query")
        assert state.query == "test query"
        assert state.current_node == NodeName.PLAN
        assert state.iteration == 0
        assert not state.is_done

    def test_is_done_when_done_node(self):
        state = AgentState()
        state.current_node = NodeName.DONE
        assert state.is_done

    def test_is_done_when_error_node(self):
        state = AgentState()
        state.current_node = NodeName.ERROR
        assert state.is_done

    def test_is_not_done_during_execution(self):
        state = AgentState()
        state.current_node = NodeName.EXECUTE
        assert not state.is_done

    def test_is_over_limit(self):
        state = AgentState(max_iterations=3)
        assert not state.is_over_limit
        state.iteration = 3
        assert state.is_over_limit

    def test_add_message(self):
        state = AgentState()
        state.add_message("user", "hello")
        assert len(state.messages) == 1
        assert state.messages[0].role == "user"

    def test_add_tool_result(self):
        state = AgentState()
        state.add_tool_result("ping", "success", {"target": "1.1.1.1"})
        assert len(state.tool_results) == 1
        assert state.tool_results[0]["tool"] == "ping"
        assert state.tool_results[0]["args"]["target"] == "1.1.1.1"

    def test_advance_node(self):
        state = AgentState()
        assert state.current_node == NodeName.PLAN
        state.advance(NodeName.EXECUTE)
        assert state.current_node == NodeName.EXECUTE

    def test_increment_iteration(self):
        state = AgentState()
        state.increment_iteration()
        assert state.iteration == 1
        state.increment_iteration()
        assert state.iteration == 2
