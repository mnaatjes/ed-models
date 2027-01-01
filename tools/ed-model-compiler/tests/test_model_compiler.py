"""Unit tests for ed-model-compiler gate, synthesis, and drift check."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from ed_model_compiler.gate import GateValidationError, load_and_validate
from ed_model_compiler.synthesizer import check_artifacts, plan_artifacts, write_artifacts


def _seed_workspace(tmp_path: Path, enabled: bool = True) -> None:
    (tmp_path / "rules").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "derived" / "src_a").mkdir(parents=True, exist_ok=True)
    (tmp_path / "rules" / "sources.yaml").write_text(
        f"sources:\n  src_a:\n    source_type: ts_ast\n    enabled: {str(enabled).lower()}\n"
        "    output_ir: data/derived/src_a/models.json\n",
        encoding="utf-8",
    )
    (tmp_path / "rules" / "overrides.yaml").write_text(
        "model_overrides:\n  Bounty.Target:\n    docstring: 'Custom'\ncatalog_overrides: {}\n",
        encoding="utf-8",
    )
    (tmp_path / "data" / "derived" / "src_a" / "models.json").write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "source_id": "src_a",
                "source_type": "ts_ast",
                "input_fingerprints": {"rules/sources.yaml": "sha256:abc"},
                "models": [
                    {
                        "name": "Bounty",
                        "category": "combat",
                        "module": "bounty",
                        "parent_class": "JournalEvent",
                        "docstring": "Bounty event.",
                        "fields": [
                            {
                                "name": "Target",
                                "type_annotation": "str | None",
                                "is_optional": True,
                                "default_value": "None",
                            }
                        ],
                        "nested_classes": [],
                    }
                ],
                "catalogs": {},
            }
        ),
        encoding="utf-8",
    )


def test_compiler_build_and_check_roundtrip(tmp_path: Path) -> None:
    _seed_workspace(tmp_path, enabled=True)
    inputs = load_and_validate(tmp_path)
    artifacts = plan_artifacts(inputs)
    assert check_artifacts(tmp_path, artifacts)
    write_artifacts(tmp_path, artifacts)
    assert check_artifacts(tmp_path, artifacts) == []


def test_gate_rejects_dangling_override_when_source_disabled(tmp_path: Path) -> None:
    _seed_workspace(tmp_path, enabled=False)
    with pytest.raises(GateValidationError, match="Dangling model_override"):
        load_and_validate(tmp_path)
