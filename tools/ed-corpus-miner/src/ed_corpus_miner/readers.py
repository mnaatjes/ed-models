"""Empirical corpus readers (.jsonl and .db SQLite) emitting canonical ed-models IR JSON."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]


def _infer_py_type(values: list[Any]) -> str:
    non_null = [v for v in values if v is not None]
    if not non_null:
        return "Any"
    types: set[str] = set()
    for val in non_null:
        if isinstance(val, bool):
            types.add("bool")
        elif isinstance(val, int):
            types.add("int")
        elif isinstance(val, float):
            types.add("float")
        elif isinstance(val, str):
            types.add("str")
        elif isinstance(val, list):
            types.add("list[Any]")
        elif isinstance(val, dict):
            types.add("dict[str, Any]")
        else:
            types.add("Any")
    if types == {"int", "float"}:
        return "int | float"
    if len(types) == 1:
        return next(iter(types))
    return " | ".join(sorted(types))


def _events_to_models(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in events:
        ev = row.get("event")
        if isinstance(ev, str) and ev:
            grouped[ev].append(row)

    models: list[dict[str, Any]] = []
    for ev_name in sorted(grouped):
        rows = grouped[ev_name]
        field_values: dict[str, list[Any]] = defaultdict(list)
        for row in rows:
            for k, v in row.items():
                if k not in ("timestamp", "event"):
                    field_values[k].append(v)

        fields = []
        for fname in sorted(field_values):
            vals = field_values[fname]
            inferred = _infer_py_type(vals)
            is_opt = len(vals) < len(rows) or any(v is None for v in vals)
            fields.append(
                {
                    "name": fname,
                    "type_annotation": f"{inferred} | None",
                    "is_optional": is_opt,
                    "default_value": "None",
                    "docstring": f"Empirically observed in {len(vals)}/{len(rows)} samples.",
                }
            )
        models.append(
            {
                "name": ev_name,
                "category": "empirical",
                "module": ev_name.lower(),
                "parent_class": "JournalEvent",
                "docstring": f"Empirically mined model for '{ev_name}' ({len(rows)} samples).",
                "fields": fields,
                "nested_classes": [],
            }
        )
    return models


def mine_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read newline-delimited JSON journal events and infer model specs."""
    events: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        if isinstance(obj, dict):
            events.append(obj)
    return _events_to_models(events)


def mine_sqlite(
    path: Path, table: str = "events", payload_col: str = "payload_json"
) -> list[dict[str, Any]]:
    """Read JSON event payloads from a SQLite .db recording and infer model specs."""
    events: list[dict[str, Any]] = []
    with sqlite3.connect(path) as conn:
        cur = conn.execute(f"SELECT {payload_col} FROM {table}")  # noqa: S608
        for (raw,) in cur.fetchall():
            if isinstance(raw, str) and raw.strip():
                obj = json.loads(raw)
                if isinstance(obj, dict):
                    events.append(obj)
    return _events_to_models(events)


def mine_corpus(
    source_id: str,
    source_type: str,
    input_path: Path,
    rules_path: Path,
    repo_root: Path,
) -> dict[str, Any]:
    """Mine a .jsonl or .db file into canonical IR JSON."""
    if source_type == "jsonl":
        models = mine_jsonl(input_path)
    elif source_type == "sqlite":
        models = mine_sqlite(input_path)
    else:
        raise ValueError(f"Unsupported corpus source_type: {source_type}")

    rules_sha = hashlib.sha256(rules_path.read_bytes()).hexdigest()
    input_sha = hashlib.sha256(input_path.read_bytes()).hexdigest()
    return {
        "schema_version": "1.0",
        "source_id": source_id,
        "source_type": source_type,
        "generator": "ed-corpus-miner==0.1.0",
        "input_fingerprints": {
            str(rules_path.relative_to(repo_root)): f"sha256:{rules_sha}",
            input_path.name: f"sha256:{input_sha}",
        },
        "models": models,
        "enums": [],
        "catalogs": {},
    }


def run_build(repo_root: Path, source_id: str) -> Path:
    """Resolve source config from rules/sources.yaml and write data/derived IR JSON."""
    rules_path = repo_root / "rules" / "sources.yaml"
    cfg = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    source_cfg = cfg["sources"][source_id]
    if not source_cfg.get("enabled", True):
        raise RuntimeError(f"Source '{source_id}' is disabled in rules/sources.yaml")
    input_path = repo_root / source_cfg["staged_path"]
    if not input_path.is_file():
        raise FileNotFoundError(f"Corpus file not found: {input_path}")

    ir = mine_corpus(source_id, source_cfg["source_type"], input_path, rules_path, repo_root)
    out_path = repo_root / source_cfg["output_ir"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(ir, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out_path
