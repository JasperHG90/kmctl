"""kmctl's handoffs tool, and live_handoffs, the library function it calls."""

from pathlib import Path

from fixtures.tools import tool

from kmctl.handoffs import live_handoffs
from kmctl.review_due import review_due


def _handoff(root: Path, name: str, at: str, stale_after: str | None = None) -> None:
    folder = root / ".okf" / "handoffs"
    folder.mkdir(parents=True, exist_ok=True)
    stale = f"stale_after: {stale_after}\n" if stale_after else ""
    (folder / f"{name}.md").write_text(
        f'---\ntype: handoff\ntitle: "Handoff: {name}"\ndescription: "Where {name} stands."\n'
        f"generated:\n  by: claude-opus/5.5\n  at: {at}\n{stale}---\n\n# {name}\n"
    )


def _list(root: Path) -> list[dict]:
    """The JSON kmctl's handoffs tool returns for ``root``."""
    return tool("handoffs", path=str(root))


def _ids(root: Path) -> list[str]:
    return [h["id"] for h in _list(root)]


def test_handoffs_order(tmp_path: Path) -> None:
    _handoff(tmp_path, "old", "2026-10-01T09:00:00Z")
    _handoff(tmp_path, "b-tie", "2026-10-10T09:00:00Z")
    _handoff(tmp_path, "a-tie", "2026-10-10T09:00:00Z")
    _handoff(tmp_path, "new", "2026-10-12T09:00:00Z")

    assert _ids(tmp_path) == [
        "handoffs/new",
        "handoffs/a-tie",
        "handoffs/b-tie",
        "handoffs/old",
    ]


def test_handoffs_filtering(tmp_path: Path) -> None:
    _handoff(tmp_path, "expired", "2026-10-01T09:00:00Z", "2020-01-01T00:00:00Z")
    _handoff(tmp_path, "forever", "2026-10-02T09:00:00Z")
    _handoff(tmp_path, "live", "2026-10-03T09:00:00Z", "2999-01-01T00:00:00Z")
    (tmp_path / ".okf" / "handoffs" / "index.md").write_text("# Handoffs\n")

    assert _ids(tmp_path) == ["handoffs/live", "handoffs/forever"]


def test_handoffs_json(tmp_path: Path) -> None:
    _handoff(tmp_path, "one", "2026-10-03T09:00:00Z")

    [entry] = _list(tmp_path)
    empty = live_handoffs(tmp_path / ".okf" / "handoffs")

    assert entry == {
        "id": "handoffs/one",
        "path": ".okf/handoffs/one.md",
        "title": "Handoff: one",
        "description": "Where one stands.",
        "date": "2026-10-03T09:00:00Z",
    }
    assert empty == []


def test_handoffs_skip_bad_front_matter_with_a_warning(tmp_path: Path) -> None:
    _handoff(tmp_path, "good", "2026-10-03T09:00:00Z")
    folder = tmp_path / ".okf" / "handoffs"
    (folder / "broken.md").write_text("---\ntitle: [bad\n---\n")
    (folder / "odd.md").write_text("---\ntitle: Odd\ngenerated: yesterday\n---\n")

    warnings: list[str] = []
    found = live_handoffs(tmp_path, warnings=warnings)

    assert [h.id for h in found] == ["handoffs/good", "handoffs/odd"]
    assert any("broken.md" in w for w in warnings)


def test_handoffs_dates_are_converted_to_utc(tmp_path: Path) -> None:
    _handoff(tmp_path, "offset", "2026-10-03T09:00:00+02:00")

    [entry] = _list(tmp_path)

    assert entry["date"] == "2026-10-03T07:00:00Z"


def test_handoffs_skip_non_utf8_file_with_a_warning(tmp_path: Path) -> None:
    _handoff(tmp_path, "good", "2026-10-03T09:00:00Z")
    (tmp_path / ".okf" / "handoffs" / "latin.md").write_bytes(
        b"---\ntitle: caf\xe9\n---\n"
    )

    warnings: list[str] = []
    found = live_handoffs(tmp_path, warnings=warnings)

    assert [h.id for h in found] == ["handoffs/good"]
    assert any("latin.md" in w for w in warnings)


def test_has_passed_at_the_exact_instant() -> None:
    from datetime import UTC, datetime

    from kmctl.okf import has_passed

    now = datetime(2026, 10, 15, 12, 0, tzinfo=UTC)

    assert has_passed("2026-10-15T12:00:00Z", now)
    assert not has_passed("2026-10-15T12:00:01Z", now)


def test_overflowing_timestamp_does_not_crash(tmp_path: Path) -> None:
    _handoff(tmp_path, "edge", "0001-01-01T00:00:00+01:00")

    assert [h.id for h in live_handoffs(tmp_path)] == ["handoffs/edge"]
    review_due(tmp_path)
