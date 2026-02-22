"""Tool registry that maps tool names to their implementations."""

import logging
from typing import Any, Callable, Dict, List, Optional

from template_llm_network_agent.tools.network_tools import NETWORK_TOOLS
from template_llm_network_agent.tools.rag_tools import RAG_TOOLS

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Central registry for all agent tools.

    Provides lookup, invocation, and introspection of available tools.
    """

    def __init__(self) -> None:
        self._tools: Dict[str, Dict[str, Any]] = {}

    def register(self, name: str, function: Callable[..., str], description: str,
                 parameters: Optional[Dict[str, Any]] = None) -> None:
        """Register a tool.

        Args:
            name: Unique tool name.
            function: Callable that implements the tool.
            description: Human-readable description.
            parameters: Parameter schema (name -> type/required).
        """
        self._tools[name] = {
            "function": function,
            "description": description,
            "parameters": parameters or {},
        }
        logger.debug("Registered tool: %s", name)

    def register_from_dict(self, tools: Dict[str, Dict[str, Any]]) -> None:
        """Register multiple tools from a dictionary (e.g., NETWORK_TOOLS)."""
        for name, spec in tools.items():
            self.register(
                name=name,
                function=spec["function"],
                description=spec["description"],
                parameters=spec.get("parameters", {}),
            )

    def get(self, name: str) -> Optional[Dict[str, Any]]:
        """Get a tool specification by name."""
        return self._tools.get(name)

    def invoke(self, name: str, **kwargs: Any) -> str:
        """Invoke a tool by name with the given arguments.

        Args:
            name: Tool name.
            **kwargs: Tool arguments.

        Returns:
            Tool result string.

        Raises:
            KeyError: If the tool is not registered.
            RuntimeError: If tool execution fails.
        """
        tool = self._tools.get(name)
        if tool is None:
            raise KeyError(f"Tool not found: {name}")
        try:
            return tool["function"](**kwargs)
        except Exception as exc:
            logger.error("Tool %s failed: %s", name, exc)
            raise RuntimeError(f"Tool {name} execution failed: {exc}") from exc

    def list_tools(self) -> List[Dict[str, str]]:
        """Return a list of tool summaries (name + description)."""
        return [
            {"name": name, "description": spec["description"]}
            for name, spec in sorted(self._tools.items())
        ]

    def tool_names(self) -> List[str]:
        """Return sorted list of registered tool names."""
        return sorted(self._tools.keys())

    @property
    def count(self) -> int:
        """Return number of registered tools."""
        return len(self._tools)


def create_default_registry() -> ToolRegistry:
    """Create a registry pre-loaded with all built-in tools."""
    registry = ToolRegistry()
    registry.register_from_dict(NETWORK_TOOLS)
    registry.register_from_dict(RAG_TOOLS)
    logger.info("Default tool registry created with %d tools", registry.count)
    return registry
