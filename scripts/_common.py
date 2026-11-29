from __future__ import annotations

import re

REGISTRY_TEMPLATE = """# Agent Execution Registry

This registry tracks per-agent execution logs. The central change log at
`docs/code-base-ai-update-logs.md` remains mandatory for every AI-written code
change.

## Registered Agents

| Agent | ID | Log file | Notes |
| --- | --- | --- | --- |
"""


CENTRAL_LOG_TEMPLATE = """# Codebase AI update logs

Running log of AI-assisted changes to this repository. Append new entries here
instead of creating one-off markdown files.

<!-- Entry Template

## YYYY-MM-DD — Short Title

**What changed:** 1-3 short sentences.

**Files touched:**
- `path/to/file` — what changed
- `path/to/other` — what changed

**Follow-ups:** optional

-->
"""

DEFAULT_CENTRAL = "docs/code-base-ai-update-logs.md"
DEFAULT_REGISTRY = "docs/agent-execution-registry.md"
DEFAULT_LOG_DIR = "docs/agent-logs"

_AGENT_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def one_line(value: str) -> str:
    """Collapse all whitespace runs, including newlines, to single spaces.

    Every field lands inside a single markdown line (heading, bullet, table
    cell); an embedded newline would let one value start a new heading or row.
    """
    return " ".join(value.split())


def table_cell(value: str) -> str:
    return one_line(value).replace("|", r"\|")


def split_table_row(line: str) -> list[str]:
    """Cells of a markdown table row, treating `\\|` as a literal pipe."""
    return [
        cell.strip()
        for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))
    ]


def invalid_agent_id_reason(agent_id: str) -> str | None:
    """Why agent_id cannot be used as a log filename, or None if it can."""
    if _AGENT_ID_RE.fullmatch(agent_id):
        return None
    return (
        f"Invalid --agent-id {agent_id!r}; use letters, digits, '.', '_' "
        "and '-' only, starting with a letter or digit."
    )
