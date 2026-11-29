#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import (
    CENTRAL_LOG_TEMPLATE,
    DEFAULT_CENTRAL,
    DEFAULT_LOG_DIR,
    DEFAULT_REGISTRY,
    REGISTRY_TEMPLATE,
)


def ensure_file(path: Path, content: str) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create the default AI execution logging structure in a repo."
    )
    parser.add_argument("--root", default=".", help="Repo root. Defaults to cwd.")
    parser.add_argument("--central", default=DEFAULT_CENTRAL)
    parser.add_argument("--registry", default=DEFAULT_REGISTRY)
    parser.add_argument("--log-dir", default=DEFAULT_LOG_DIR)
    args = parser.parse_args()

    root = Path(args.root).resolve()
    central_path = root / args.central
    registry_path = root / args.registry
    agent_logs_dir = root / args.log_dir

    agent_logs_dir.mkdir(parents=True, exist_ok=True)
    ensure_file(central_path, CENTRAL_LOG_TEMPLATE)
    ensure_file(registry_path, REGISTRY_TEMPLATE)

    print(f"central_log={central_path}")
    print(f"registry={registry_path}")
    print(f"agent_logs_dir={agent_logs_dir}")


if __name__ == "__main__":
    main()
