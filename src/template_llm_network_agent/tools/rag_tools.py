"""RAG (Retrieval-Augmented Generation) tools with in-memory mock vector store.

In production, replace the mock document store with a real vector database
client (Qdrant, ChromaDB, Pinecone, etc.).
"""

import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

# Mock document store -- in production, this is your vector DB
_MOCK_DOCUMENTS: Dict[str, List[Dict[str, str]]] = {
    "docs": [
        {
            "id": "doc-001",
            "title": "BGP Configuration Guide",
            "content": (
                "BGP (Border Gateway Protocol) is configured using the 'router bgp' "
                "command. Key parameters include router-id, neighbor definitions, "
                "address-family configuration, and route-map policies. Always verify "
                "BGP neighbor state with 'show ip bgp summary'."
            ),
            "source": "network-docs/bgp-guide.md",
        },
        {
            "id": "doc-002",
            "title": "OSPF Troubleshooting",
            "content": (
                "Common OSPF issues include area mismatch, hello/dead timer mismatch, "
                "MTU mismatch, and authentication failures. Use 'show ip ospf neighbor' "
                "to check adjacency state and 'show ip ospf interface' for per-interface "
                "OSPF details."
            ),
            "source": "network-docs/ospf-troubleshoot.md",
        },
        {
            "id": "doc-003",
            "title": "Interface Troubleshooting",
            "content": (
                "When an interface shows 'up/down', check the line protocol. Common "
                "causes: encapsulation mismatch, keepalive failure, clocking issues on "
                "serial links. Use 'show interface' for detailed counters including "
                "CRC errors, input/output drops, and resets."
            ),
            "source": "network-docs/interface-troubleshoot.md",
        },
    ],
    "runbooks": [
        {
            "id": "rb-001",
            "title": "BGP Peer Down Runbook",
            "content": (
                "Step 1: Verify physical connectivity (show interface status).\n"
                "Step 2: Check BGP neighbor state (show ip bgp summary).\n"
                "Step 3: Verify route advertisements (show ip bgp neighbors X advertised-routes).\n"
                "Step 4: Check for prefix-list or route-map filters.\n"
                "Step 5: Review logs for notification messages."
            ),
            "source": "runbooks/bgp-peer-down.md",
        },
        {
            "id": "rb-002",
            "title": "High CPU Runbook",
            "content": (
                "Step 1: Identify top processes (show processes cpu sorted).\n"
                "Step 2: Check for routing protocol instability.\n"
                "Step 3: Look for punt-path traffic (show platform punt statistics).\n"
                "Step 4: Verify control-plane policing is active.\n"
                "Step 5: Capture packet trace if needed."
            ),
            "source": "runbooks/high-cpu.md",
        },
    ],
    "configs": [
        {
            "id": "cfg-001",
            "title": "rtr-edge-01 golden config",
            "content": (
                "hostname rtr-edge-01\n"
                "router bgp 65001\n"
                " bgp router-id 10.255.0.1\n"
                " neighbor 10.0.0.2 remote-as 65002\n"
                " address-family ipv4 unicast\n"
                "  network 10.255.0.1/32\n"
            ),
            "source": "golden-configs/rtr-edge-01.cfg",
        },
        {
            "id": "cfg-002",
            "title": "sw-core-01 golden config",
            "content": (
                "hostname sw-core-01\n"
                "vlan 10\n"
                " name MANAGEMENT\n"
                "vlan 20\n"
                " name SERVERS\n"
                "interface Vlan10\n"
                " ip address 10.0.10.1 255.255.255.0\n"
            ),
            "source": "golden-configs/sw-core-01.cfg",
        },
    ],
}


def _search_collection(collection: str, query: str, top_k: int = 3) -> List[Dict[str, str]]:
    """Search a mock document collection by simple keyword matching.

    In production, replace with vector similarity search.
    """
    documents = _MOCK_DOCUMENTS.get(collection, [])
    query_lower = query.lower()
    scored = []
    for doc in documents:
        text = (doc.get("title", "") + " " + doc.get("content", "")).lower()
        # Simple relevance: count query term occurrences
        score = sum(1 for term in query_lower.split() if term in text)
        if score > 0:
            scored.append((score, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [doc for _, doc in scored[:top_k]]


def search_docs(query: str, top_k: int = 3, **kwargs: Any) -> str:
    """Search technical documentation.

    Args:
        query: Natural language search query.
        top_k: Maximum number of results.

    Returns:
        Formatted search results.
    """
    logger.info("search_docs called with query=%r top_k=%d", query, top_k)
    results = _search_collection("docs", query, top_k)
    if not results:
        return "No relevant documentation found."
    lines = []
    for doc in results:
        lines.append(f"[{doc['id']}] {doc['title']}")
        lines.append(f"  Source: {doc['source']}")
        lines.append(f"  {doc['content'][:200]}")
        lines.append("")
    return "\n".join(lines)


def search_runbooks(query: str, top_k: int = 3, **kwargs: Any) -> str:
    """Search operational runbooks.

    Args:
        query: Natural language search query.
        top_k: Maximum number of results.

    Returns:
        Formatted search results.
    """
    logger.info("search_runbooks called with query=%r top_k=%d", query, top_k)
    results = _search_collection("runbooks", query, top_k)
    if not results:
        return "No relevant runbooks found."
    lines = []
    for doc in results:
        lines.append(f"[{doc['id']}] {doc['title']}")
        lines.append(f"  Source: {doc['source']}")
        lines.append(doc["content"])
        lines.append("")
    return "\n".join(lines)


def search_configs(query: str, top_k: int = 3, **kwargs: Any) -> str:
    """Search golden/reference configurations.

    Args:
        query: Natural language search query.
        top_k: Maximum number of results.

    Returns:
        Formatted search results.
    """
    logger.info("search_configs called with query=%r top_k=%d", query, top_k)
    results = _search_collection("configs", query, top_k)
    if not results:
        return "No relevant configurations found."
    lines = []
    for doc in results:
        lines.append(f"[{doc['id']}] {doc['title']}")
        lines.append(f"  Source: {doc['source']}")
        lines.append(doc["content"])
        lines.append("")
    return "\n".join(lines)


# Map of tool name to (function, description, parameter_schema)
RAG_TOOLS: Dict[str, Dict[str, Any]] = {
    "search_docs": {
        "function": search_docs,
        "description": "Search technical documentation for network topics",
        "parameters": {
            "query": {"type": "string", "required": True},
            "top_k": {"type": "integer", "required": False},
        },
    },
    "search_runbooks": {
        "function": search_runbooks,
        "description": "Search operational runbooks for troubleshooting procedures",
        "parameters": {
            "query": {"type": "string", "required": True},
            "top_k": {"type": "integer", "required": False},
        },
    },
    "search_configs": {
        "function": search_configs,
        "description": "Search golden/reference configurations",
        "parameters": {
            "query": {"type": "string", "required": True},
            "top_k": {"type": "integer", "required": False},
        },
    },
}
