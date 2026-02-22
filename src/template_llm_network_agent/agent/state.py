"""Agent state management.

Defines the state dataclass that flows through the agent graph, tracking
messages, tool results, plans, and iteration counts.
"""

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class NodeName(str, Enum):
    """Names of nodes in the agent graph."""

    PLAN = "plan"
    EXECUTE = "execute"
    OBSERVE = "observe"
    DECIDE = "decide"
    DONE = "done"
    ERROR = "error"


@dataclass
class Message:
    """A message in the agent conversation."""

    role: str  # "system", "user", "assistant", "tool"
    content: str
    tool_name: Optional[str] = None
    tool_args: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        result: Dict[str, Any] = {"role": self.role, "content": self.content}
        if self.tool_name:
            result["tool_name"] = self.tool_name
        if self.tool_args:
            result["tool_args"] = self.tool_args
        return result


@dataclass
class NodeResult:
    """Result from processing a single graph node."""

    next_node: NodeName
    output: str = ""
    tool_call: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


@dataclass
class AgentState:
    """Mutable state that flows through the agent graph.

    Attributes:
        query: The original user query.
        messages: Conversation history.
        tool_results: Results from tool executions in current iteration.
        plan: Current execution plan (set by plan node).
        current_node: Which node is currently active.
        iteration: Current iteration number.
        max_iterations: Maximum allowed iterations before forced stop.
        final_answer: The agent's final response (set by decide node).
        error: Error message if agent encountered a fatal error.
    """

    query: str = ""
    messages: List[Message] = field(default_factory=list)
    tool_results: List[Dict[str, Any]] = field(default_factory=list)
    plan: str = ""
    current_node: NodeName = NodeName.PLAN
    iteration: int = 0
    max_iterations: int = 10
    final_answer: str = ""
    error: str = ""

    @property
    def is_done(self) -> bool:
        """Check if the agent has finished processing."""
        return self.current_node in (NodeName.DONE, NodeName.ERROR)

    @property
    def is_over_limit(self) -> bool:
        """Check if iteration limit has been reached."""
        return self.iteration >= self.max_iterations

    def add_message(self, role: str, content: str,
                    tool_name: Optional[str] = None,
                    tool_args: Optional[Dict[str, Any]] = None) -> None:
        """Add a message to the conversation history."""
        self.messages.append(Message(
            role=role, content=content,
            tool_name=tool_name, tool_args=tool_args,
        ))

    def add_tool_result(self, tool_name: str, result: str,
                        args: Optional[Dict[str, Any]] = None) -> None:
        """Record a tool execution result."""
        entry: Dict[str, Any] = {
            "tool": tool_name,
            "result": result,
            "iteration": self.iteration,
        }
        if args:
            entry["args"] = args
        self.tool_results.append(entry)

    def advance(self, next_node: NodeName) -> None:
        """Transition to the next node."""
        logger.debug(
            "State transition: %s -> %s (iteration %d)",
            self.current_node.value, next_node.value, self.iteration,
        )
        self.current_node = next_node

    def increment_iteration(self) -> None:
        """Increment the iteration counter."""
        self.iteration += 1
        logger.debug("Iteration incremented to %d", self.iteration)
