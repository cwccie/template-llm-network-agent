# template-llm-network-agent

A reference architecture template for building LLM-powered network operations agents.

This project provides a working scaffold that combines agent orchestration (LangGraph-style
state machine), tool integration (MCP-compatible network tools), inventory management
(Nornir-compatible YAML), RAG knowledge retrieval, and safety guardrails into a single,
testable Python package.

It is designed as a **starting point** -- fork it, replace the mock implementations with
real device connections, plug in your LLM provider, and deploy.

## Architecture

```
+-----------------------------------------------------------------+
|                        CLI / API Layer                           |
|  template-llm-network-agent run "check bgp on edge routers"     |
+-----------------------------------------------------------------+
         |                                          |
         v                                          v
+------------------+                    +---------------------+
|   Agent Core     |                    |    FastAPI Wrapper   |
|  (LangGraph FSM) |                    |   POST /v1/query     |
|                  |                    +---------------------+
|  plan -> execute |
|    -> observe    |
|    -> decide     |
+--------+---------+
         |
    +----+----+------------------+
    |         |                  |
    v         v                  v
+--------+ +--------+   +--------------+
| Network| |  RAG   |   |  Guardrails  |
| Tools  | | Tools  |   |              |
|        | |        |   | Pre:  block  |
| show_* | |search_ |   |   dangerous  |
| ping   | |docs    |   |   commands   |
| trace  | |runbooks|   |              |
+---+----+ +---+----+   | Post: strip  |
    |          |         |   secrets,   |
    v          v         |   validate   |
+--------+ +--------+   +--------------+
|Inventory| |Vector |
| (YAML)  | |  DB   |
+---------+ +-------+
```

### Components

| Component | Directory | Purpose |
|-----------|-----------|---------|
| Agent Core | `src/.../agent/` | LangGraph-style state machine (plan/execute/observe/decide) |
| Network Tools | `src/.../tools/network_tools.py` | Device interaction (show commands, ping, traceroute) |
| RAG Tools | `src/.../tools/rag_tools.py` | Knowledge retrieval (docs, runbooks, configs) |
| Tool Registry | `src/.../tools/registry.py` | Maps tool names to callable implementations |
| Guardrails | `src/.../guardrails/` | Pre-execution safety checks, post-execution validators |
| Inventory | `src/.../inventory/` | YAML device registry (Nornir-compatible format) |
| Config | `src/.../config/` | Pydantic settings with sensible defaults |
| CLI | `src/.../cli.py` | Click-based command interface |

## Installation

### From source

```bash
git clone https://github.com/cwccie/template-llm-network-agent.git
cd template-llm-network-agent
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### With Docker

```bash
docker compose up -d
```

## Quickstart

### Run the agent with a query

```bash
template-llm-network-agent run "show me the BGP neighbors on rtr-edge-01"
```

### List device inventory

```bash
template-llm-network-agent inventory list
```

### Show available tools

```bash
template-llm-network-agent tools list
```

### Validate configuration

```bash
template-llm-network-agent validate
```

## Configuration

The agent reads configuration from environment variables or a `config.yaml` file.

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `AGENT_LLM_PROVIDER` | `openai` | LLM provider (openai, anthropic, google) |
| `AGENT_LLM_MODEL` | `gpt-4` | Model identifier |
| `AGENT_LLM_TEMPERATURE` | `0.0` | Sampling temperature |
| `AGENT_MAX_ITERATIONS` | `10` | Maximum agent loop iterations |
| `AGENT_TOOL_TIMEOUT` | `30` | Tool execution timeout in seconds |
| `AGENT_GUARDRAIL_MODE` | `enforce` | Guardrail mode (enforce, warn, disable) |
| `AGENT_INVENTORY_PATH` | `inventory.yaml` | Path to device inventory file |

### config.yaml

```yaml
llm:
  provider: openai
  model: gpt-4
  temperature: 0.0

agent:
  max_iterations: 10
  tool_timeout: 30

guardrails:
  mode: enforce
  blocked_commands:
    - reload
    - write erase
    - debug all

inventory:
  path: inventory.yaml
```

### Inventory Format (Nornir-compatible)

```yaml
devices:
  rtr-edge-01:
    hostname: 10.0.1.1
    platform: cisco_ios
    groups:
      - edge-routers
    connection_options:
      netconf:
        port: 830

  sw-core-01:
    hostname: 10.0.2.1
    platform: cisco_nxos
    groups:
      - core-switches
```

## Docker Compose Architecture

The `docker-compose.yml` defines three services:

- **agent** -- The main LLM network agent, exposing the CLI
- **qdrant** -- Vector database for RAG document retrieval
- **api** -- FastAPI wrapper providing a REST endpoint at `POST /v1/query`

```bash
# Start all services
docker compose up -d

# Query via API
curl -X POST http://localhost:8000/v1/query \
  -H "Content-Type: application/json" \
  -d '{"query": "show interfaces on rtr-edge-01"}'
```

## Development

### Run tests

```bash
pip install pytest ruff
pytest -v
```

### Lint

```bash
ruff check src/ tests/
```

### Project structure

```
src/template_llm_network_agent/
    __init__.py
    cli.py
    agent/
        __init__.py
        graph.py        # LangGraph-style state machine
        state.py        # Agent state dataclass
        prompts.py      # Prompt templates
    tools/
        __init__.py
        network_tools.py
        rag_tools.py
        registry.py
    guardrails/
        __init__.py
        safety.py       # Pre-execution checks
        validators.py   # Post-execution validators
    inventory/
        __init__.py
        devices.py
        loader.py
    config/
        __init__.py
        settings.py
        defaults.py
```

## Extending the Template

1. **Add real device connections** -- Replace mock implementations in `network_tools.py`
   with Netmiko, NAPALM, or Nornir task runners.

2. **Plug in your LLM** -- Implement the LLM call in `graph.py` using LangChain,
   LiteLLM, or direct API calls. The state machine handles orchestration.

3. **Add RAG backends** -- Replace the in-memory mock in `rag_tools.py` with a real
   vector database client (Qdrant, ChromaDB, Pinecone).

4. **Customize guardrails** -- Add organization-specific blocked commands, authorized
   device scopes, and change window policies in `safety.py`.

5. **Build MCP tool servers** -- Wrap the tools in `tools/` as MCP-compliant tool
   servers for cross-agent interoperability.

## License

MIT License. Copyright (c) 2026 Corey Wade. See [LICENSE](LICENSE) for details.
