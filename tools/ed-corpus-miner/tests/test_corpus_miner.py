"""Unit tests for ed-corpus-miner (.jsonl and .db readers)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from ed_corpus_miner.readers import mine_corpus


def test_mine_jsonl_and_sqlite_emit_uniform_ir(tmp_path: Path) -> None:
    rules = tmp_path / "rules" / "sources.yaml"
    rules.parent.mkdir(parents=True)
    rules.write_text("sources: {}\n", encoding="utf-8")

    jsonl_path = tmp_path / "capture.jsonl"
    jsonl_path.write_text(
        json.dumps({"event": "FSDJump", "StarSystem": "Sol", "JumpDist": 12.5}) + "\n",
        encoding="utf-8",
    )
    ir_jsonl = mine_corpus("cap_jsonl", "jsonl", jsonl_path, rules, tmp_path)
    assert ir_jsonl["source_type"] == "jsonl"
    assert ir_jsonl["models"][0]["name"] == "FSDJump"

    db_path = tmp_path / "capture.db"
    with sqlite3.connect(db_path) as conn:
        conn.execute("CREATE TABLE events (payload_json TEXT)")
        conn.execute(
            "INSERT INTO events VALUES (?)",
            (json.dumps({"event": "Docked", "StationName": "Jameson Memorial"}),),
        )
    ir_db = mine_corpus("cap_db", "sqlite", db_path, rules, tmp_path)
    assert ir_db["source_type"] == "sqlite"
    assert ir_db["models"][0]["name"] == "Docked"
