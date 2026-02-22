"""Tests for tool registry and tool implementations."""

from template_llm_network_agent.tools.network_tools import (
    NETWORK_TOOLS,
    ping,
    show_config,
    show_interfaces,
    show_routes,
    traceroute,
)
from template_llm_network_agent.tools.rag_tools import (
    RAG_TOOLS,
    search_configs,
    search_docs,
    search_runbooks,
)
from template_llm_network_agent.tools.registry import ToolRegistry, create_default_registry


class TestNetworkTools:
    def test_show_config_returns_config(self):
        result = show_config("rtr-edge-01")
        assert "hostname rtr-edge-01" in result
        assert "router bgp" in result

    def test_show_config_with_section(self):
        result = show_config("rtr-01", section="router bgp")
        assert "section router bgp" in result

    def test_show_interfaces_all(self):
        result = show_interfaces("sw-core-01")
        assert "GigabitEthernet0/0" in result
        assert "Loopback0" in result

    def test_show_interfaces_specific(self):
        result = show_interfaces("rtr-01", interface="GigabitEthernet0/0")
        assert "GigabitEthernet0/0 is up" in result

    def test_show_routes(self):
        result = show_routes("rtr-01")
        assert "connected" in result.lower() or "C " in result

    def test_ping_default_count(self):
        result = ping("rtr-01", "8.8.8.8")
        assert "100 percent" in result
        assert "5/5" in result

    def test_ping_custom_count(self):
        result = ping("rtr-01", "1.1.1.1", count=3)
        assert "3/3" in result

    def test_traceroute(self):
        result = traceroute("rtr-01", "192.168.1.1")
        assert "192.168.1.1" in result
        assert "Tracing the route" in result


class TestRagTools:
    def test_search_docs_bgp(self):
        result = search_docs("BGP configuration")
        assert "BGP" in result

    def test_search_docs_no_results(self):
        result = search_docs("quantum computing")
        assert "No relevant documentation found" in result

    def test_search_runbooks_bgp(self):
        result = search_runbooks("BGP peer down")
        assert "BGP" in result

    def test_search_configs(self):
        result = search_configs("edge router config")
        assert "rtr-edge-01" in result or "config" in result.lower()


class TestToolRegistry:
    def test_create_default_registry(self):
        registry = create_default_registry()
        assert registry.count == len(NETWORK_TOOLS) + len(RAG_TOOLS)

    def test_register_custom_tool(self):
        registry = ToolRegistry()

        def my_tool(device: str) -> str:
            return f"result for {device}"

        registry.register("my_tool", my_tool, "A custom tool")
        assert "my_tool" in registry.tool_names()

    def test_invoke_tool(self):
        registry = create_default_registry()
        result = registry.invoke("ping", device="rtr-01", target="8.8.8.8")
        assert "100 percent" in result

    def test_invoke_unknown_tool_raises(self):
        registry = ToolRegistry()
        try:
            registry.invoke("nonexistent")
            assert False, "Should have raised KeyError"
        except KeyError:
            pass

    def test_list_tools(self):
        registry = create_default_registry()
        tool_list = registry.list_tools()
        assert len(tool_list) > 0
        assert all("name" in t and "description" in t for t in tool_list)

    def test_tool_names_sorted(self):
        registry = create_default_registry()
        names = registry.tool_names()
        assert names == sorted(names)

    def test_get_tool(self):
        registry = create_default_registry()
        tool = registry.get("ping")
        assert tool is not None
        assert "function" in tool

    def test_get_nonexistent_returns_none(self):
        registry = ToolRegistry()
        assert registry.get("nope") is None
