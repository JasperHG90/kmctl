"""The CI audit agent reads only its prompt (ADR 0060), and kmctl's package ships no audit skill (ADR 0043)."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "packages" / "kmctl" / "apm" / ".apm"
SKILLS = PACKAGE / "skills"
#: The files that run the CI agent (ADR 0060).
AUDIT_FILES = (
    "action.yml",
    ".github/workflows/knowledge-audit.yml",
    "action/agent.py",
)


def test_kmctl_package_ships_no_audit_skill_or_agent() -> None:
    """The audit is kmaudit's and the CI agent's (ADR 0043): kmctl's package holds no audit skill, review skills or auditor agent."""
    for name in (
        "audit",
        "architecture-review",
        "decision-log-review",
        "practices-review",
    ):
        assert not (SKILLS / name).exists(), name
    assert not (PACKAGE / "agents" / "kmctl-auditor.md").exists()


def test_ci_agent_ships_its_one_prompt_and_no_skills() -> None:
    """The CI agent reads only its own prompt, next to it, and no skills or old paths (ADR 0060)."""
    texts = {rel: (ROOT / rel).read_text() for rel in AUDIT_FILES}

    assert [rel for rel, text in texts.items() if "plugin/" in text] == []
    script = texts["action/agent.py"]
    assert 'PROMPT = HERE / "prompt.md"' in script
    assert (ROOT / "action" / "prompt.md").is_file()
    assert not (ROOT / "action" / "prompts").exists()
    for gone in ("DEFAULT_SKILLS", "PROMPTS", "SKILL.md"):
        assert gone not in script, gone
