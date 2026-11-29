#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (
    DEFAULT_LOG_DIR,
    DEFAULT_REGISTRY,
    REGISTRY_TEMPLATE,
    invalid_agent_id_reason,
    one_line,
    split_table_row,
    table_cell,
)


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower())
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    return slug or "unknown-agent"


def build_log_file_content(
    agent_label: str,
    agent_id: str,
    tool_family: str,
    model: str,
    notes: str,
    today: str,
) -> str:
    return (
        f"# {agent_label}\n\n"
        "Per-agent execution log for this repo. This complements, and does not\n"
        "replace, `docs/code-base-ai-update-logs.md`.\n\n"
        "## Agent Profile\n\n"
        f"- Agent label: `{agent_label}`\n"
        f"- Agent id: `{agent_id}`\n"
        f"- Tool family: `{tool_family or 'unspecified'}`\n"
        f"- Model: `{model or 'unspecified'}`\n"
        f"- Registered: `{today}`\n"
        f"- Notes: `{notes or 'none'}`\n\n"
        "## Entry Template\n\n"
        "```md\n"
        "## YYYY-MM-DD — Short Title\n\n"
        "**Task:** 1-2 short sentences.\n\n"
        "**Files touched:**\n"
        "- `path/to/file` — what changed\n\n"
        "**Central log:** `docs/code-base-ai-update-logs.md`\n\n"
        "**Notes:** optional\n"
        "```\n"
    )


def id_already_registered(content: str, agent_id: str) -> bool:
    """True if agent_id already appears in the registry's ID column.

    Matches the canonical ID column only, so an id that happens to appear in
    another column (e.g. a Notes reference) cannot cause a false "already
    registered" that would skip adding the real row.
    """
    target = f"`{agent_id}`"
    for line in content.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = split_table_row(line)
        # Registry columns: Agent | ID | Log file | Notes
        if len(cells) >= 2 and cells[1] == target:
            return True
    return False


def ensure_registry_row(
    registry_path: Path,
    agent_label: str,
    agent_id: str,
    log_link: str,
    notes: str,
) -> None:
    if not registry_path.exists():
        registry_path.parent.mkdir(parents=True, exist_ok=True)
        registry_path.write_text(REGISTRY_TEMPLATE, encoding="utf-8")

    content = registry_path.read_text(encoding="utf-8")
    if id_already_registered(content, agent_id):
        return

    href = log_link if log_link.startswith("../") else f"./{log_link}"
    row = (
        f"| {table_cell(agent_label)} | `{agent_id}` | "
        f"[{log_link}]({href}) | "
        f"{table_cell(notes) or 'Registered agent log'} |\n"
    )
    if not content.endswith("\n"):
        content += "\n"
    registry_path.write_text(content + row, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Register a per-agent execution log for a repo."
    )
    parser.add_argument("--root", default=".", help="Repo root. Defaults to cwd.")
    parser.add_argument("--registry", default=DEFAULT_REGISTRY)
    parser.add_argument("--log-dir", default=DEFAULT_LOG_DIR)
    parser.add_argument("--agent-label", required=True)
    parser.add_argument("--agent-id")
    parser.add_argument("--tool-family", default="")
    parser.add_argument("--model", default="")
    parser.add_argument("--notes", default="")
    args = parser.parse_args()

    agent_label = one_line(args.agent_label)
    tool_family = one_line(args.tool_family)
    model = one_line(args.model)
    notes = one_line(args.notes)
    if not agent_label:
        sys.exit("--agent-label must not be blank.")

    root = Path(args.root).resolve()
    registry_path = root / args.registry
    log_dir = root / args.log_dir
    agent_id = args.agent_id or slugify(
        " ".join(part for part in [tool_family, model] if part) or agent_label
    )
    reason = invalid_agent_id_reason(agent_id)
    if reason:
        sys.exit(reason)

    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{agent_id}.md"
    today = datetime.now(timezone.utc).date().isoformat()

    if not log_path.exists():
        log_path.write_text(
            encoding="utf-8",
            data=build_log_file_content(
                agent_label=agent_label,
                agent_id=agent_id,
                tool_family=tool_family,
                model=model,
                notes=notes,
                today=today,
            )
        )

    log_link = Path(os.path.relpath(log_path, registry_path.parent)).as_posix()
    ensure_registry_row(
        registry_path=registry_path,
        agent_label=agent_label,
        agent_id=agent_id,
        log_link=log_link,
        notes=notes,
    )

    print(f"registered={agent_id}")
    print(f"registry={registry_path}")
    print(f"log_file={log_path}")


if __name__ == "__main__":
    main()
