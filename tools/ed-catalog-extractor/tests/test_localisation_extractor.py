"""Unit tests for LocalisationSourcePort adapters and multi-source reconciliation."""

from __future__ import annotations

import json
from pathlib import Path

from ed_catalog_extractor.localisation import (
    CanonicalCatalogJsonAdapter,
    EddiResourceAdapter,
    EdmcLookupAdapter,
    FDevIdsCsvAdapter,
    LocalisationCandidate,
    OverridesYamlAdapter,
    reconcile_candidates,
)


def test_source_adapters_and_reconciliation_priority(tmp_path: Path) -> None:
    overrides = tmp_path / "overrides.yaml"
    overrides.write_text(
        "localisation_overrides:\n  '$economy_Custom;': 'Curated Economy'\n",
        encoding="utf-8",
    )
    fdev_dir = tmp_path / "FDevIDs"
    fdev_dir.mkdir()
    (fdev_dir / "commodity.csv").write_text(
        "id,symbol,category,name\n1,gold,Metals,Gold\n",
        encoding="utf-8",
    )
    edmc_dir = tmp_path / "EDMarketConnector"
    edmc_dir.mkdir()
    (edmc_dir / "ships.json").write_text(
        json.dumps({"viper": {"name": "Viper Mk III"}}),
        encoding="utf-8",
    )
    seed = tmp_path / "seed.json"
    seed.write_text(
        json.dumps(
            {
                "entries": [
                    {
                        "canonical_key": "viper",
                        "count": 5,
                        "localised_values": ["Viper MkIII"],
                    },
                    {
                        "canonical_key": "$Faction_HappinessBand2;",
                        "count": 10,
                        "localised_values": ["Happy", "Content"],
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    eddi_dir = tmp_path / "EDDI"
    (eddi_dir / "DataDefinitions").mkdir(parents=True)
    (eddi_dir / "DataDefinitions" / "strings.json").write_text(
        json.dumps({"$economy_Custom;": "Old Economy"}),
        encoding="utf-8",
    )

    candidates: list[LocalisationCandidate] = []
    for adapter in (
        OverridesYamlAdapter(overrides),
        FDevIdsCsvAdapter(fdev_dir),
        EdmcLookupAdapter(edmc_dir),
        CanonicalCatalogJsonAdapter(seed),
        EddiResourceAdapter(eddi_dir),
    ):
        candidates.extend(adapter.extract())

    records, conflicts = reconcile_candidates(candidates)
    by_key = {r["canonical_key"]: r for r in records}

    # Priority 1 overrides Priority 4
    assert by_key["$economy_Custom;"]["label"] == "Curated Economy"
    # Priority 2 (EDMC) overrides Priority 3 (seed)
    assert by_key["viper"]["label"] == "Viper Mk III"
    # Highest frequency wins within Priority 3
    assert by_key["$Faction_HappinessBand2;"]["label"] == "Happy"
    # FDevIDs CSV extracted
    assert by_key["gold"]["label"] == "Gold"
    assert len(conflicts) == 3
