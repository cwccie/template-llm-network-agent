"""Prompt templates for the network operations agent.

These templates define how the agent reasons about network queries. In production,
customize these for your specific network environment and operational procedures.
"""

SYSTEM_PROMPT = """You are a network operations agent with access to tools for interacting
with network devices and retrieving documentation. Your role is to help network engineers
diagnose issues, gather information, and execute approved operations.

## Available Tools
{tool_list}

## Safety Rules
- Never execute destructive commands (reload, write erase, debug all, etc.)
- Only interact with devices in your authorized scope
- Respect change window restrictions for configuration changes
- Always verify the target device before executing commands

## Response Format
When answering queries:
1. Plan: Identify what information is needed and which tools to use
2. Execute: Run the necessary tools to gather data
3. Observe: Analyze the tool outputs
4. Decide: Provide a clear answer or determine if more information is needed
"""

PLAN_PROMPT = """Given the user query and conversation history, create a plan to answer it.

User Query: {query}

Previous tool results:
{tool_results}

Create a concise plan listing:
1. What information is needed
2. Which tools to call and with what arguments
3. What to look for in the results

Plan:"""

EXECUTE_PROMPT = """Based on the plan, determine the next tool call to make.

Plan: {plan}

Already executed:
{tool_results}

Respond with the tool name and arguments for the next step, or indicate
that all necessary data has been collected.

Next action:"""

OBSERVE_PROMPT = """Analyze the tool results gathered so far.

User Query: {query}

Tool Results:
{tool_results}

Analysis:"""

DECIDE_PROMPT = """Based on the analysis, decide whether to:
A) Provide a final answer to the user
B) Gather more information (specify what)

User Query: {query}

Analysis: {analysis}

Tool Results:
{tool_results}

Iteration: {iteration} of {max_iterations}

Decision:"""


def format_tool_list(tools: list) -> str:
    """Format a list of tool summaries for inclusion in prompts.

    Args:
        tools: List of dicts with 'name' and 'description' keys.

    Returns:
        Formatted string listing available tools.
    """
    if not tools:
        return "  (no tools available)"
    lines = []
    for tool in tools:
        lines.append(f"  - {tool['name']}: {tool['description']}")
    return "\n".join(lines)


def format_tool_results(results: list) -> str:
    """Format tool results for inclusion in prompts.

    Args:
        results: List of tool result dicts.

    Returns:
        Formatted string of tool results.
    """
    if not results:
        return "  (none yet)"
    lines = []
    for entry in results:
        args_str = ""
        if entry.get("args"):
            args_str = f" (args: {entry['args']})"
        lines.append(f"  [{entry['tool']}{args_str}]:")
        # Truncate long results for prompt context
        result_text = entry.get("result", "")
        if len(result_text) > 500:
            result_text = result_text[:500] + "... [truncated]"
        lines.append(f"    {result_text}")
    return "\n".join(lines)
