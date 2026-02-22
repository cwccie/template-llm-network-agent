"""LangGraph-style state machine for the network operations agent.

Implements a four-node graph: plan -> execute -> observe -> decide.
The decide node either loops back to plan (for more data) or transitions
to done (with a final answer).

In production, replace the mock LLM calls with actual LLM API invocations
(LangChain, LiteLLM, OpenAI SDK, etc.).
"""

import logging
from typing import Callable, Dict, Optional

from template_llm_network_agent.agent.prompts import (
    DECIDE_PROMPT,
    OBSERVE_PROMPT,
    PLAN_PROMPT,
    SYSTEM_PROMPT,
    format_tool_list,
    format_tool_results,
)
from template_llm_network_agent.agent.state import AgentState, NodeName, NodeResult
from template_llm_network_agent.config.settings import AgentSettings
from template_llm_network_agent.guardrails.safety import SafetyGuard
from template_llm_network_agent.guardrails.validators import OutputValidator
from template_llm_network_agent.tools.registry import ToolRegistry, create_default_registry

logger = logging.getLogger(__name__)


# Type alias for node handler functions
NodeHandler = Callable[[AgentState], NodeResult]


class AgentGraph:
    """LangGraph-style agent graph with plan/execute/observe/decide nodes.

    This is a reference implementation using mock LLM responses. To use with
    a real LLM, override or replace the _llm_call method.
    """

    def __init__(
        self,
        settings: Optional[AgentSettings] = None,
        registry: Optional[ToolRegistry] = None,
        safety: Optional[SafetyGuard] = None,
        validator: Optional[OutputValidator] = None,
    ) -> None:
        self.settings = settings or AgentSettings()
        self.registry = registry or create_default_registry()
        self.safety = safety or SafetyGuard(mode=self.settings.guardrail_mode)
        self.validator = validator or OutputValidator()

        # Node dispatch table
        self._nodes: Dict[NodeName, NodeHandler] = {
            NodeName.PLAN: self._node_plan,
            NodeName.EXECUTE: self._node_execute,
            NodeName.OBSERVE: self._node_observe,
            NodeName.DECIDE: self._node_decide,
        }

    def run(self, query: str) -> AgentState:
        """Execute the agent graph for a given query.

        Args:
            query: Natural language query from the user.

        Returns:
            Final AgentState after processing.
        """
        state = AgentState(
            query=query,
            max_iterations=self.settings.max_iterations,
        )

        # Add system message
        tool_list = format_tool_list(self.registry.list_tools())
        system_msg = SYSTEM_PROMPT.format(tool_list=tool_list)
        state.add_message("system", system_msg)
        state.add_message("user", query)

        logger.info("Agent starting for query: %s", query[:100])

        while not state.is_done:
            if state.is_over_limit:
                logger.warning(
                    "Iteration limit reached (%d). Forcing completion.",
                    state.max_iterations,
                )
                state.final_answer = (
                    f"Reached maximum iterations ({state.max_iterations}). "
                    f"Partial results based on data gathered so far:\n\n"
                    + format_tool_results(state.tool_results)
                )
                state.advance(NodeName.DONE)
                break

            handler = self._nodes.get(state.current_node)
            if handler is None:
                state.error = f"Unknown node: {state.current_node}"
                state.advance(NodeName.ERROR)
                break

            try:
                result = handler(state)
                if result.error:
                    state.error = result.error
                    state.advance(NodeName.ERROR)
                else:
                    state.advance(result.next_node)
            except Exception as exc:
                logger.error("Node %s failed: %s", state.current_node.value, exc)
                state.error = f"Node {state.current_node.value} failed: {exc}"
                state.advance(NodeName.ERROR)

        logger.info(
            "Agent finished. Node=%s, iterations=%d, tools_used=%d",
            state.current_node.value, state.iteration, len(state.tool_results),
        )
        return state

    def _node_plan(self, state: AgentState) -> NodeResult:
        """Plan node: determine what tools to call and in what order."""
        state.increment_iteration()

        PLAN_PROMPT.format(
            query=state.query,
            tool_results=format_tool_results(state.tool_results),
        )

        # Mock LLM response -- in production, call your LLM here
        plan = self._mock_plan(state)
        state.plan = plan
        state.add_message("assistant", f"Plan: {plan}")

        logger.info("Plan (iteration %d): %s", state.iteration, plan[:200])
        return NodeResult(next_node=NodeName.EXECUTE, output=plan)

    def _node_execute(self, state: AgentState) -> NodeResult:
        """Execute node: run the next tool from the plan."""
        # Mock: extract a tool call from the plan
        tool_call = self._mock_extract_tool_call(state)

        if tool_call is None:
            # No more tools to call, move to observe
            return NodeResult(next_node=NodeName.OBSERVE)

        tool_name = tool_call["name"]
        tool_args = tool_call.get("args", {})

        # Safety check
        device = tool_args.get("device", "")
        command = tool_args.get("command", tool_name)
        check = self.safety.run_all_checks(command=command, device=device)
        if not check.allowed:
            state.add_message("tool", f"BLOCKED: {check.reason}", tool_name=tool_name)
            state.add_tool_result(tool_name, f"BLOCKED: {check.reason}", tool_args)
            return NodeResult(next_node=NodeName.OBSERVE)

        # Execute tool
        try:
            result = self.registry.invoke(tool_name, **tool_args)
        except (KeyError, RuntimeError) as exc:
            result = f"Tool error: {exc}"

        # Validate output
        validation = self.validator.validate(result)
        result = validation.sanitized_output

        state.add_message("tool", result, tool_name=tool_name, tool_args=tool_args)
        state.add_tool_result(tool_name, result, tool_args)

        logger.info("Executed tool %s -> %d chars", tool_name, len(result))
        return NodeResult(next_node=NodeName.OBSERVE, output=result)

    def _node_observe(self, state: AgentState) -> NodeResult:
        """Observe node: analyze tool results gathered so far."""
        OBSERVE_PROMPT.format(
            query=state.query,
            tool_results=format_tool_results(state.tool_results),
        )

        # Mock analysis
        analysis = self._mock_observe(state)
        state.add_message("assistant", f"Analysis: {analysis}")

        return NodeResult(next_node=NodeName.DECIDE, output=analysis)

    def _node_decide(self, state: AgentState) -> NodeResult:
        """Decide node: provide final answer or request more data."""
        DECIDE_PROMPT.format(
            query=state.query,
            analysis=state.messages[-1].content if state.messages else "",
            tool_results=format_tool_results(state.tool_results),
            iteration=state.iteration,
            max_iterations=state.max_iterations,
        )

        # Mock decision -- in production, LLM decides whether to loop or finish
        if state.tool_results or state.iteration >= 2:
            # Have results or enough iterations, produce final answer
            final = self._mock_final_answer(state)
            state.final_answer = final
            state.add_message("assistant", final)
            return NodeResult(next_node=NodeName.DONE, output=final)

        # Need more data, loop back to plan
        return NodeResult(next_node=NodeName.PLAN)

    # -- Mock LLM methods (replace with real LLM calls in production) --

    def _mock_plan(self, state: AgentState) -> str:
        """Generate a mock plan based on the query."""
        query_lower = state.query.lower()
        steps = []

        if "bgp" in query_lower or "neighbor" in query_lower:
            steps.append("1. Use show_config to retrieve BGP configuration")
            steps.append("2. Use search_docs for BGP reference material")
        elif "interface" in query_lower:
            steps.append("1. Use show_interfaces to get interface status")
        elif "route" in query_lower or "routing" in query_lower:
            steps.append("1. Use show_routes to retrieve routing table")
        elif "ping" in query_lower or "reachability" in query_lower:
            steps.append("1. Use ping to test connectivity")
        else:
            steps.append("1. Use show_config to gather device information")
            steps.append("2. Use search_docs for relevant documentation")

        return "\n".join(steps) if steps else "Gather general device information"

    def _mock_extract_tool_call(self, state: AgentState) -> Optional[Dict]:
        """Extract the next tool call from the plan (mock implementation)."""
        # If we already have tool results for this iteration, skip
        current_iter_results = [
            r for r in state.tool_results if r.get("iteration") == state.iteration
        ]
        if current_iter_results:
            return None

        query_lower = state.query.lower()

        # Try to extract a device name from the query
        device = "rtr-edge-01"
        for word in state.query.split():
            if word.startswith("rtr-") or word.startswith("sw-"):
                device = word.rstrip(".,;:?")
                break

        if "bgp" in query_lower or "neighbor" in query_lower:
            return {"name": "show_config", "args": {"device": device, "section": "router bgp"}}
        elif "interface" in query_lower:
            return {"name": "show_interfaces", "args": {"device": device}}
        elif "route" in query_lower or "routing" in query_lower:
            return {"name": "show_routes", "args": {"device": device}}
        elif "ping" in query_lower:
            target = "8.8.8.8"
            return {"name": "ping", "args": {"device": device, "target": target}}
        elif "trace" in query_lower:
            target = "8.8.8.8"
            return {"name": "traceroute", "args": {"device": device, "target": target}}
        else:
            return {"name": "show_config", "args": {"device": device}}

    def _mock_observe(self, state: AgentState) -> str:
        """Generate a mock analysis of tool results."""
        if not state.tool_results:
            return "No tool results to analyze yet."
        tool_names = [r["tool"] for r in state.tool_results]
        return (
            f"Gathered data from {len(state.tool_results)} tool call(s): "
            f"{', '.join(tool_names)}. Results contain relevant device information."
        )

    def _mock_final_answer(self, state: AgentState) -> str:
        """Generate a mock final answer."""
        parts = [f"Based on analysis of {state.query}:\n"]
        for result in state.tool_results:
            parts.append(f"[{result['tool']}] output:")
            parts.append(result["result"])
            parts.append("")
        parts.append("(This is a mock response. Connect a real LLM for production use.)")
        return "\n".join(parts)
