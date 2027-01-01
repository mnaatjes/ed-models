"""Unit tests for ed-ts-extractor."""

from __future__ import annotations

from pathlib import Path

from ed_ts_extractor.parser import TsExtractor


def test_ts_extractor_emits_canonical_ir_with_fingerprints(tmp_path: Path) -> None:
    ts_dir = tmp_path / "events"
    (ts_dir / "combat").mkdir(parents=True)
    (ts_dir / "combat" / "Bounty.ts").write_text(
        "/** Awarded for a kill. */\nexport interface Bounty extends JournalEvent {\n"
        "  Target?: string;\n  TotalReward: number;\n}\n",
        encoding="utf-8",
    )
    rules = tmp_path / "rules" / "sources.yaml"
    rules.parent.mkdir(parents=True)
    rules.write_text("sources: {}\n", encoding="utf-8")

    ir = TsExtractor(ts_dir).extract("test_src", rules, tmp_path)
    assert ir["schema_version"] == "1.0"
    assert ir["source_type"] == "ts_ast"
    assert "upstream_tree" in ir["input_fingerprints"]
    assert len(ir["models"]) == 1
    assert ir["models"][0]["name"] == "Bounty"
    assert ir["models"][0]["parent_class"] == "JournalEvent"
