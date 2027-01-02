"""Validation gate for data/derived IRs and HitL rules/ curation locks (ENF-SDD-06, ENF-SDD-11)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]


class GateValidationError(ValueError):
    """Raised when derived IRs or rules/ overrides fail validation."""


@dataclass(slots=True)
class CompiledInputs:
    enabled_sources: list[str]
    disabled_sources: list[str]
    models: list[dict[str, Any]]
    catalogs: dict[str, list[dict[str, Any]]]
    model_overrides: dict[str, Any]
    catalog_overrides: dict[str, Any]


def load_and_validate(repo_root: Path) -> CompiledInputs:
    """Load enabled data/derived IRs + rules/*.yaml and validate invariants."""
    rules_dir = repo_root / "rules"
    sources_cfg = yaml.safe_load((rules_dir / "sources.yaml").read_text(encoding="utf-8")) or {}
    overrides_cfg = yaml.safe_load((rules_dir / "overrides.yaml").read_text(encoding="utf-8")) or {}
    custom_path = rules_dir / "custom_models.yaml"
    custom_cfg = (
        yaml.safe_load(custom_path.read_text(encoding="utf-8")) if custom_path.is_file() else {}
    ) or {}

    enabled_sources: list[str] = []
    disabled_sources: list[str] = []
    merged_models: dict[str, dict[str, Any]] = {}
    merged_catalogs: dict[str, dict[str, dict[str, Any]]] = {
        "ships": {},
        "commodities": {},
        "modules": {},
    }

    for source_id, cfg in sorted((sources_cfg.get("sources") or {}).items()):
        if not cfg.get("enabled", True):
            disabled_sources.append(source_id)
            continue
        enabled_sources.append(source_id)
        ir_path = repo_root / cfg["output_ir"]
        if not ir_path.is_file():
            raise GateValidationError(
                f"Enabled source '{source_id}' missing derived IR: {cfg['output_ir']}"
            )
        ir_data = json.loads(ir_path.read_text(encoding="utf-8"))
        fps = ir_data.get("input_fingerprints")
        if not isinstance(fps, dict) or not fps:
            raise GateValidationError(
                f"Derived IR '{cfg['output_ir']}' missing non-empty input_fingerprints (ENF-SDD-06)"
            )
        for model in ir_data.get("models") or []:
            merged_models[model["name"]] = model
        for cat_name, records in (ir_data.get("catalogs") or {}).items():
            bucket = merged_catalogs.setdefault(cat_name, {})
            for rec in records:
                bucket[rec["key"]] = rec

    for model in custom_cfg.get("models") or []:
        merged_models[model["name"]] = model

    # Validate HitL overrides against enabled models and catalogs (ENF-SDD-11)
    model_overrides = overrides_cfg.get("model_overrides") or {}
    for key in sorted(model_overrides):
        if "." in key:
            m_name, f_name = key.split(".", 1)
            model_obj = merged_models.get(m_name)
            if model_obj is None:
                raise GateValidationError(
                    f"Dangling model_override '{key}': model '{m_name}' not in enabled sources."
                )
            field_names = {f["name"] for f in model_obj.get("fields", [])}
            if f_name not in field_names:
                raise GateValidationError(
                    f"Dangling model_override '{key}': field '{f_name}' not on '{m_name}'."
                )
        elif key not in merged_models:
            raise GateValidationError(
                f"Dangling model_override '{key}': model not in enabled sources."
            )

    catalog_overrides = overrides_cfg.get("catalog_overrides") or {}
    for key in sorted(catalog_overrides):
        if "." not in key:
            raise GateValidationError(
                f"Invalid catalog_override '{key}': expected '<catalog>.<record_key>'."
            )
        cat_name, rec_key = key.split(".", 1)
        if rec_key not in merged_catalogs.get(cat_name, {}):
            raise GateValidationError(
                f"Dangling catalog_override '{key}': record not in enabled '{cat_name}' catalog."
            )

    # Apply overrides deterministically
    for key, patch in sorted(model_overrides.items()):
        if "." in key and isinstance(patch, dict):
            m_name, f_name = key.split(".", 1)
            for field in merged_models[m_name].get("fields", []):
                if field["name"] == f_name:
                    field.update(patch)
        elif isinstance(patch, dict):
            merged_models[key].update(patch)

    for key, patch in sorted(catalog_overrides.items()):
        cat_name, rec_key = key.split(".", 1)
        if isinstance(patch, dict):
            merged_catalogs[cat_name][rec_key].update(patch)

    localisation_overrides = overrides_cfg.get("localisation_overrides") or {}
    loc_bucket = merged_catalogs.setdefault("localisation", {})
    for key, label in sorted(localisation_overrides.items()):
        if isinstance(key, str) and isinstance(label, str) and key and label.strip():
            loc_bucket[key] = {
                "key": key,
                "canonical_key": key,
                "label": label.strip(),
                "sources": ["rules/overrides.yaml"],
                "frequency": 1,
            }

    return CompiledInputs(
        enabled_sources=enabled_sources,
        disabled_sources=disabled_sources,
        models=[merged_models[k] for k in sorted(merged_models)],
        catalogs={
            cat: [bucket[k] for k in sorted(bucket)]
            for cat, bucket in sorted(merged_catalogs.items())
        },
        model_overrides=model_overrides,
        catalog_overrides=catalog_overrides,
    )
