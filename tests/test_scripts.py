from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BOOTSTRAP = REPO / "scripts" / "bootstrap_logging_structure.py"
REGISTER = REPO / "scripts" / "register_agent_log.py"
ADD_ENTRY = REPO / "scripts" / "add_log_entry.py"

sys.path.insert(0, str(REPO / "scripts"))
from register_agent_log import slugify  # noqa: E402


def run(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def run_nocheck(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        check=False,
        capture_output=True,
        text=True,
    )


def test_bootstrap_creates_structure(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    assert (tmp_path / "docs" / "code-base-ai-update-logs.md").exists()
    assert (tmp_path / "docs" / "agent-execution-registry.md").exists()
    assert (tmp_path / "docs" / "agent-logs").is_dir()


def test_bootstrap_is_idempotent(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    central = tmp_path / "docs" / "code-base-ai-update-logs.md"
    central.write_text("custom content")
    run(BOOTSTRAP, "--root", str(tmp_path))
    assert central.read_text() == "custom content"


def test_register_produces_expected_id(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    result = run(
        REGISTER,
        "--root", str(tmp_path),
        "--agent-label", "Claude Opus 4.7",
        "--tool-family", "Claude Code",
        "--model", "Opus 4.7",
    )
    assert "registered=claude-code-opus-4-7" in result.stdout
    log = tmp_path / "docs" / "agent-logs" / "claude-code-opus-4-7.md"
    assert log.exists()


def test_register_is_idempotent(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    args = [
        "--root", str(tmp_path),
        "--agent-label", "Claude Opus 4.7",
        "--tool-family", "Claude Code",
        "--model", "Opus 4.7",
    ]
    run(REGISTER, *args)
    run(REGISTER, *args)
    registry = (tmp_path / "docs" / "agent-execution-registry.md").read_text()
    assert registry.count("`claude-code-opus-4-7`") == 1


def test_register_label_drift_no_duplicate(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(
        REGISTER,
        "--root", str(tmp_path),
        "--agent-label", "Claude Opus 4.7",
        "--agent-id", "claude-code-opus-4-7",
    )
    run(
        REGISTER,
        "--root", str(tmp_path),
        "--agent-label", "Claude Opus 4.7 ",
        "--agent-id", "claude-code-opus-4-7",
    )
    registry = (tmp_path / "docs" / "agent-execution-registry.md").read_text()
    assert registry.count("`claude-code-opus-4-7`") == 1


def test_slugify_edge_cases() -> None:
    assert slugify("") == "unknown-agent"
    assert slugify("   ") == "unknown-agent"
    assert slugify("Claude Code") == "claude-code"
    assert slugify("  Claude   Code!!  ") == "claude-code"
    assert slugify("GPT-5.4") == "gpt-5-4"


def test_add_entry_appends_central(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "Fix login redirect",
        "--summary", "Corrected the post-login redirect target.",
        "--file", "src/auth.py::fixed redirect URL",
        "--date", "2026-05-17",
    )
    central = (tmp_path / "docs" / "code-base-ai-update-logs.md").read_text()
    assert "## 2026-05-17 — Fix login redirect" in central
    assert "**What changed:** Corrected the post-login redirect target." in central
    assert "- `src/auth.py` — fixed redirect URL" in central


def test_add_entry_requires_central(tmp_path: Path) -> None:
    result = run_nocheck(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "T",
        "--summary", "S",
        "--file", "a.py",
    )
    assert result.returncode != 0
    assert "bootstrap" in result.stderr.lower()


def test_add_entry_appends_per_agent(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(
        REGISTER,
        "--root", str(tmp_path),
        "--agent-label", "Claude Opus 4.7",
        "--tool-family", "Claude Code",
        "--model", "Opus 4.7",
    )
    run(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "Add tests",
        "--summary", "Added coverage for the parser.",
        "--file", "tests/test_parser.py",
        "--agent-id", "claude-code-opus-4-7",
        "--date", "2026-05-17",
    )
    agent_log = (
        tmp_path / "docs" / "agent-logs" / "claude-code-opus-4-7.md"
    ).read_text()
    assert "## 2026-05-17 — Add tests" in agent_log
    assert "**Task:** Added coverage for the parser." in agent_log
    central = (tmp_path / "docs" / "code-base-ai-update-logs.md").read_text()
    assert "## 2026-05-17 — Add tests" in central


def test_add_entry_unknown_agent_errors(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    result = run_nocheck(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "T",
        "--summary", "S",
        "--file", "a.py",
        "--agent-id", "ghost-agent",
    )
    assert result.returncode != 0
    assert "ghost-agent" in result.stderr
    assert "register" in result.stderr.lower()


def test_add_entry_default_description(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "T",
        "--summary", "S",
        "--file", "a.py",
        "--date", "2026-05-17",
    )
    central = (tmp_path / "docs" / "code-base-ai-update-logs.md").read_text()
    assert "- `a.py` — updated" in central


def test_add_entry_follow_ups_and_notes(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(
        REGISTER,
        "--root", str(tmp_path),
        "--agent-label", "Claude Opus 4.7",
        "--tool-family", "Claude Code",
        "--model", "Opus 4.7",
    )
    run(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "T",
        "--summary", "S",
        "--file", "a.py::changed::twice",
        "--follow-ups", "ship the migration",
        "--notes", "ran locally",
        "--agent-id", "claude-code-opus-4-7",
        "--date", "2026-05-17",
    )
    central = (tmp_path / "docs" / "code-base-ai-update-logs.md").read_text()
    assert "**Follow-ups:** ship the migration" in central
    assert "- `a.py` — changed::twice" in central
    agent_log = (
        tmp_path / "docs" / "agent-logs" / "claude-code-opus-4-7.md"
    ).read_text()
    assert "**Notes:** ran locally" in agent_log


def test_skill_md_files_in_sync() -> None:
    root_skill = (REPO / "SKILL.md").read_text()
    plugin_skill = (
        REPO / "skills" / "agent-execution-logging" / "SKILL.md"
    ).read_text()
    assert root_skill == plugin_skill, (
        "SKILL.md and skills/agent-execution-logging/SKILL.md must be "
        "byte-identical; edit both or sync them."
    )


def test_add_entry_rejects_empty_file_path(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    for spec in ("::only desc", ""):
        result = run_nocheck(
            ADD_ENTRY,
            "--root", str(tmp_path),
            "--title", "T",
            "--summary", "S",
            "--file", spec,
            "--date", "2026-05-17",
        )
        assert result.returncode != 0
        assert "empty file path" in result.stderr.lower()
    central = (tmp_path / "docs" / "code-base-ai-update-logs.md").read_text()
    assert "`` —" not in central


def test_add_entry_rejects_invalid_date(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    result = run_nocheck(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "T",
        "--summary", "S",
        "--file", "a.py",
        "--date", "2026-13-40",
    )
    assert result.returncode != 0
    assert "date" in result.stderr.lower()


def test_register_id_in_notes_does_not_false_match(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    registry = tmp_path / "docs" / "agent-execution-registry.md"
    # Seed a row whose Notes column references another agent's id in backticks.
    registry.write_text(
        registry.read_text()
        + "| Other | `other-agent` | "
        "[agent-logs/other-agent.md](./agent-logs/other-agent.md) | "
        "see `claude-code-opus-4-7` |\n"
    )
    result = run(
        REGISTER,
        "--root", str(tmp_path),
        "--agent-label", "Claude Opus 4.7",
        "--agent-id", "claude-code-opus-4-7",
    )
    assert "registered=claude-code-opus-4-7" in result.stdout
    id_cells = [
        [c.strip() for c in line.strip().strip("|").split("|")][1]
        for line in registry.read_text().splitlines()
        if line.strip().startswith("|")
    ]
    assert id_cells.count("`claude-code-opus-4-7`") == 1


def test_scripts_handle_non_ascii(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "Café — déjà vu 日本語",
        "--summary", "Handled non-ASCII summary.",
        "--file", "src/café.py::renommé",
        "--date", "2026-05-17",
    )
    central = (tmp_path / "docs" / "code-base-ai-update-logs.md").read_text(
        encoding="utf-8"
    )
    assert "## 2026-05-17 — Café — déjà vu 日本語" in central
    assert "- `src/café.py` — renommé" in central


def registry_rows(registry: Path) -> list[list[str]]:
    """Registry table rows as cells, honouring `\\|` escapes inside a cell."""
    import re

    return [
        [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        for line in registry.read_text(encoding="utf-8").splitlines()
        if line.strip().startswith("|")
    ]


def test_add_entry_unknown_agent_writes_nothing(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    central = tmp_path / "docs" / "code-base-ai-update-logs.md"
    before = central.read_text()
    result = run_nocheck(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "T",
        "--summary", "S",
        "--file", "a.py",
        "--agent-id", "ghost-agent",
    )
    assert result.returncode != 0
    assert central.read_text() == before


def test_register_rejects_unsafe_agent_id(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    run(BOOTSTRAP, "--root", str(root))
    registry = root / "docs" / "agent-execution-registry.md"
    before = registry.read_text()
    for bad in ("../../escaped", "a/b", "..", ".hidden", "with space"):
        result = run_nocheck(
            REGISTER,
            "--root", str(root),
            "--agent-label", "X",
            "--agent-id", bad,
        )
        assert result.returncode != 0, bad
        assert "agent-id" in result.stderr.lower()
    assert registry.read_text() == before
    assert not (root / "escaped.md").exists()
    assert list((root / "docs" / "agent-logs").iterdir()) == []


def test_add_entry_rejects_unsafe_agent_id(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    run(BOOTSTRAP, "--root", str(root))
    outside = root / "outside.md"
    outside.write_text("untouched\n")
    result = run_nocheck(
        ADD_ENTRY,
        "--root", str(root),
        "--title", "T",
        "--summary", "S",
        "--file", "a.py",
        "--agent-id", "../../outside",
    )
    assert result.returncode != 0
    assert "agent-id" in result.stderr.lower()
    assert outside.read_text() == "untouched\n"


def test_register_escapes_pipes_in_registry_cells(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    args = [
        "--root", str(tmp_path),
        "--agent-label", "A | B",
        "--agent-id", "ab",
        "--notes", "x | y",
    ]
    run(REGISTER, *args)
    run(REGISTER, *args)
    registry = tmp_path / "docs" / "agent-execution-registry.md"
    rows = [r for r in registry_rows(registry) if r[1] == "`ab`"]
    assert len(rows) == 1
    assert len(rows[0]) == 4
    assert rows[0][0] == r"A \| B"
    assert rows[0][3] == r"x \| y"


def test_register_collapses_newlines_in_label(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(
        REGISTER,
        "--root", str(tmp_path),
        "--agent-label", "Line one\n| Forged | `forged` | x | y |",
        "--agent-id", "real",
    )
    registry = tmp_path / "docs" / "agent-execution-registry.md"
    ids = [r[1] for r in registry_rows(registry)]
    assert "`forged`" not in ids
    assert ids.count("`real`") == 1


def test_add_entry_collapses_newlines_into_one_heading(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", "Line one\n## 1999-01-01 — Forged",
        "--summary", "First.\n\n## 1999-01-02 — Also forged",
        "--file", "a.py::changed\n## 1999-01-03 — Forged again",
        "--follow-ups", "later\n## 1999-01-04 — Nope",
        "--date", "2026-05-17",
    )
    central = (tmp_path / "docs" / "code-base-ai-update-logs.md").read_text()
    entries = central.split("-->", 1)[1]
    headings = [ln for ln in entries.splitlines() if ln.startswith("## ")]
    assert headings == ["## 2026-05-17 — Line one ## 1999-01-01 — Forged"]


def test_add_entry_rejects_blank_title(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    central = tmp_path / "docs" / "code-base-ai-update-logs.md"
    before = central.read_text()
    result = run_nocheck(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--title", " \n ",
        "--summary", "S",
        "--file", "a.py",
    )
    assert result.returncode != 0
    assert "title" in result.stderr.lower()
    assert central.read_text() == before


def test_register_custom_log_dir_links_to_real_file(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(
        REGISTER,
        "--root", str(tmp_path),
        "--agent-label", "C",
        "--agent-id", "c",
        "--log-dir", "logs/ai",
    )
    registry = tmp_path / "docs" / "agent-execution-registry.md"
    assert (tmp_path / "logs" / "ai" / "c.md").exists()
    row = next(r for r in registry_rows(registry) if r[1] == "`c`")
    assert row[2] == "[../logs/ai/c.md](../logs/ai/c.md)"
    assert (registry.parent / "../logs/ai/c.md").resolve().exists()


def test_register_default_link_unchanged(tmp_path: Path) -> None:
    run(BOOTSTRAP, "--root", str(tmp_path))
    run(REGISTER, "--root", str(tmp_path), "--agent-label", "C", "--agent-id", "c")
    registry = tmp_path / "docs" / "agent-execution-registry.md"
    row = next(r for r in registry_rows(registry) if r[1] == "`c`")
    assert row[2] == "[agent-logs/c.md](./agent-logs/c.md)"


def test_bootstrap_accepts_custom_paths(tmp_path: Path) -> None:
    run(
        BOOTSTRAP,
        "--root", str(tmp_path),
        "--central", "ai/changes.md",
        "--registry", "ai/registry.md",
        "--log-dir", "ai/agents",
    )
    assert (tmp_path / "ai" / "changes.md").exists()
    assert (tmp_path / "ai" / "registry.md").exists()
    assert (tmp_path / "ai" / "agents").is_dir()
    assert not (tmp_path / "docs").exists()
    # The same flags then work end to end with the other two scripts.
    run(
        REGISTER,
        "--root", str(tmp_path),
        "--registry", "ai/registry.md",
        "--log-dir", "ai/agents",
        "--agent-label", "C",
        "--agent-id", "c",
    )
    run(
        ADD_ENTRY,
        "--root", str(tmp_path),
        "--central", "ai/changes.md",
        "--log-dir", "ai/agents",
        "--title", "T",
        "--summary", "S",
        "--file", "a.py",
        "--agent-id", "c",
        "--date", "2026-05-17",
    )
    assert "## 2026-05-17 — T" in (tmp_path / "ai" / "changes.md").read_text()
    assert "## 2026-05-17 — T" in (tmp_path / "ai" / "agents" / "c.md").read_text()
