"""Click CLI for the network operations agent.

Provides commands to run the agent, list inventory and tools, and validate
configuration.
"""

import logging
import sys
from pathlib import Path
from typing import Optional

import click
import yaml

from template_llm_network_agent import __version__
from template_llm_network_agent.agent.graph import AgentGraph
from template_llm_network_agent.config.settings import AgentSettings
from template_llm_network_agent.guardrails.safety import SafetyGuard
from template_llm_network_agent.guardrails.validators import OutputValidator
from template_llm_network_agent.inventory.loader import load_inventory
from template_llm_network_agent.tools.registry import create_default_registry

logger = logging.getLogger("template_llm_network_agent")


def _setup_logging(verbose: bool) -> None:
    """Configure logging based on verbosity level."""
    level = logging.DEBUG if verbose else logging.INFO
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger("template_llm_network_agent")
    root.setLevel(level)
    root.addHandler(handler)


def _load_settings(config: Optional[str]) -> AgentSettings:
    """Load settings from config file or environment."""
    if config:
        path = Path(config)
        if path.exists():
            with open(path) as fh:
                data = yaml.safe_load(fh) or {}
            return AgentSettings.from_dict(data)
        click.echo(f"Warning: Config file not found: {config}", err=True)
    return AgentSettings.from_env()


@click.group()
@click.version_option(version=__version__, prog_name="template-llm-network-agent")
@click.option("--verbose", "-v", is_flag=True, help="Enable debug logging.")
@click.option("--config", "-c", type=str, default=None, help="Path to config.yaml.")
@click.pass_context
def cli(ctx: click.Context, verbose: bool, config: Optional[str]) -> None:
    """LLM-powered network operations agent -- reference architecture template."""
    _setup_logging(verbose)
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["config_path"] = config
    ctx.obj["settings"] = _load_settings(config)


@cli.command()
@click.argument("query")
@click.option("--max-iterations", "-m", type=int, default=None,
              help="Override maximum iterations.")
@click.pass_context
def run(ctx: click.Context, query: str, max_iterations: Optional[int]) -> None:
    """Execute the agent with a natural language query."""
    settings = ctx.obj["settings"]
    if max_iterations is not None:
        settings.max_iterations = max_iterations

    registry = create_default_registry()
    safety = SafetyGuard(
        mode=settings.guardrail_mode,
        blocked_commands=settings.blocked_commands,
        authorized_devices=settings.authorized_devices,
    )
    validator = OutputValidator()

    graph = AgentGraph(
        settings=settings,
        registry=registry,
        safety=safety,
        validator=validator,
    )

    click.echo(f"Agent processing query: {query}")
    click.echo(f"Provider: {settings.llm_provider} | Model: {settings.llm_model}")
    click.echo(f"Guardrails: {settings.guardrail_mode}")
    click.echo("---")

    state = graph.run(query)

    if state.error:
        click.echo(f"Agent error: {state.error}", err=True)
        sys.exit(1)

    click.echo(state.final_answer)
    click.echo("---")
    click.echo(
        f"Completed in {state.iteration} iteration(s), "
        f"{len(state.tool_results)} tool call(s)"
    )


@cli.group()
def inventory() -> None:
    """Manage device inventory."""


@inventory.command("list")
@click.option("--inventory-path", "-i", type=str, default=None,
              help="Path to inventory YAML file.")
@click.option("--group", "-g", type=str, default=None,
              help="Filter by device group.")
@click.pass_context
def inventory_list(ctx: click.Context, inventory_path: Optional[str],
                   group: Optional[str]) -> None:
    """List devices in the inventory."""
    settings = ctx.obj["settings"]
    path = inventory_path or settings.inventory_path

    try:
        registry = load_inventory(path)
    except FileNotFoundError:
        click.echo(f"Inventory file not found: {path}")
        click.echo("Create an inventory.yaml file or specify --inventory-path")
        sys.exit(1)

    if group:
        devices = registry.filter_by_group(group)
    else:
        devices = registry.list_devices()

    if not devices:
        click.echo("No devices found.")
        return

    click.echo(f"{'Name':<25} {'Hostname':<20} {'Platform':<15} {'Groups'}")
    click.echo("-" * 80)
    for device in devices:
        groups_str = ", ".join(device.groups) if device.groups else "-"
        click.echo(f"{device.name:<25} {device.hostname:<20} {device.platform:<15} {groups_str}")
    click.echo(f"\nTotal: {len(devices)} device(s)")


@inventory.command("show")
@click.argument("name")
@click.option("--inventory-path", "-i", type=str, default=None,
              help="Path to inventory YAML file.")
@click.pass_context
def inventory_show(ctx: click.Context, name: str, inventory_path: Optional[str]) -> None:
    """Show details of a specific device."""
    settings = ctx.obj["settings"]
    path = inventory_path or settings.inventory_path

    try:
        registry = load_inventory(path)
    except FileNotFoundError:
        click.echo(f"Inventory file not found: {path}")
        sys.exit(1)

    device = registry.get(name)
    if device is None:
        click.echo(f"Device not found: {name}")
        sys.exit(1)

    click.echo(f"Name:     {device.name}")
    click.echo(f"Hostname: {device.hostname}")
    click.echo(f"Platform: {device.platform}")
    click.echo(f"Groups:   {', '.join(device.groups) if device.groups else '-'}")
    if device.connection_options:
        click.echo("Connection Options:")
        for proto, opts in device.connection_options.items():
            click.echo(f"  {proto}: {opts}")
    if device.data:
        click.echo("Data:")
        for key, val in device.data.items():
            click.echo(f"  {key}: {val}")


@cli.group()
def tools() -> None:
    """Manage agent tools."""


@tools.command("list")
def tools_list() -> None:
    """List available agent tools."""
    registry = create_default_registry()
    tool_list = registry.list_tools()

    click.echo(f"{'Tool Name':<20} {'Description'}")
    click.echo("-" * 70)
    for tool in tool_list:
        click.echo(f"{tool['name']:<20} {tool['description']}")
    click.echo(f"\nTotal: {len(tool_list)} tool(s)")


@cli.command()
@click.pass_context
def validate(ctx: click.Context) -> None:
    """Validate agent configuration."""
    settings = ctx.obj["settings"]

    click.echo("Configuration Validation")
    click.echo("========================")
    click.echo(f"LLM Provider:    {settings.llm_provider}")
    click.echo(f"LLM Model:       {settings.llm_model}")
    click.echo(f"Temperature:     {settings.llm_temperature}")
    click.echo(f"Max Iterations:  {settings.max_iterations}")
    click.echo(f"Tool Timeout:    {settings.tool_timeout}s")
    click.echo(f"Guardrail Mode:  {settings.guardrail_mode}")
    click.echo(f"Inventory Path:  {settings.inventory_path}")
    click.echo(f"Blocked Commands: {len(settings.blocked_commands)}")

    error = settings.validate_settings()
    if error:
        click.echo(f"\nVALIDATION FAILED: {error}", err=True)
        sys.exit(1)

    click.echo("\nAll checks passed.")
