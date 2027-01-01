"""Unit tests for ed-catalog-extractor."""

from __future__ import annotations

import json
from pathlib import Path

from ed_catalog_extractor.extractor import extract_catalogs


def test_catalog_extractor_emits_canonical_ir(tmp_path: Path) -> None:
    eddi = tmp_path / "EDDI"
    edmc = tmp_path / "EDMC"
    (eddi / "DataDefinitions").mkdir(parents=True)
    edmc.mkdir(parents=True)

    (eddi / "DataDefinitions" / "ShipDefinitions.cs").write_text(
        'new("Adder", Manufacturer.ZorgonPeterson, "Adder", LandingPadSize.Small, 0.36M)\n',
        encoding="utf-8",
    )
    (eddi / "DataDefinitions" / "CommodityDefinition.cs").write_text(
        'public static readonly CommodityDefinition Water = new(128049166, "Water", Chemicals, 120, false);\n',
        encoding="utf-8",
    )
    (eddi / "DataDefinitions" / "ModuleDefinitions.cs").write_text(
        'new("SideWinder_Armour_Grade1", "LightweightAlloy", 1, "I", 100)\n',
        encoding="utf-8",
    )
    (edmc / "ships.json").write_text(json.dumps({"adder": {"hullMass": 35.0}}), encoding="utf-8")
    (edmc / "modules.json").write_text(
        json.dumps({"sidewinder_armour_grade1": {"mass": 0.0}}), encoding="utf-8"
    )
    rules = tmp_path / "rules" / "sources.yaml"
    rules.parent.mkdir(parents=True)
    rules.write_text("sources: {}\n", encoding="utf-8")

    ir = extract_catalogs("catalogs", eddi, edmc, rules, tmp_path)
    assert ir["schema_version"] == "1.0"
    assert ir["source_type"] == "static_repo"
    assert len(ir["catalogs"]["ships"]) == 1
    assert len(ir["catalogs"]["commodities"]) == 1
    assert len(ir["catalogs"]["modules"]) == 1
    assert "eddi/ShipDefinitions.cs" in ir["input_fingerprints"]
