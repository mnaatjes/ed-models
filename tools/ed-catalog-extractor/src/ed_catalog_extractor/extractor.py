"""Static repository catalog extractor emitting canonical ed-models IR JSON."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

MANUFACTURER_MAP = {
    "FaulconDeLacy": "FAULCON_DE_LACY",
    "CoreDynamics": "CORE_DYNAMICS",
    "Gutamaya": "GUTAMAYA",
    "LakonSpaceways": "LAKON_SPACEWAYS",
    "SaudKruger": "SAUD_KRUGER",
    "ZorgonPeterson": "ZORGON_PETERSON",
}

PAD_SIZE_MAP = {
    "Small": "SMALL",
    "Medium": "MEDIUM",
    "Large": "LARGE",
    "None": "NONE",
}

CATEGORY_MAP = {
    "Chemicals": "CHEMICALS",
    "ConsumerItems": "CONSUMER_ITEMS",
    "Foods": "FOODS",
    "IndustrialMaterials": "INDUSTRIAL_MATERIALS",
    "LegalDrugs": "LEGAL_DRUGS",
    "Machinery": "MACHINERY",
    "Medicines": "MEDICINES",
    "Metals": "METALS",
    "Minerals": "MINERALS",
    "Salvage": "SALVAGE",
    "Slaves": "SLAVES",
    "Technology": "TECHNOLOGY",
    "Textiles": "TEXTILES",
    "Waste": "WASTE",
    "Weapons": "WEAPONS",
    "NonMarketable": "NON_MARKETABLE",
    "Unknown": "UNKNOWN",
}


def extract_ships(eddi_dir: Path, edmc_dir: Path) -> list[dict[str, Any]]:
    """Extract ship hull records from EDDI ShipDefinitions.cs and EDMC ships.json."""
    ships_json_path = edmc_dir / "ships.json"
    edmc_masses: dict[str, float] = {}
    if ships_json_path.is_file():
        data = json.loads(ships_json_path.read_text(encoding="utf-8"))
        for k, v in data.items():
            edmc_masses[k.lower()] = float(v.get("hullMass", 0.0))

    eddi_ships_path = eddi_dir / "DataDefinitions" / "ShipDefinitions.cs"
    content = eddi_ships_path.read_text(encoding="utf-8")

    records: list[dict[str, Any]] = []
    for line in content.splitlines():
        if "new(" not in line:
            continue
        m = re.search(r'new\(\s*"([^"]+)",\s*Manufacturer\.(\w+),\s*"([^"]+)"', line)
        if not m:
            continue
        pad = re.search(r"LandingPadSize\.(\w+)", line)
        reserve = re.search(r"([\d\.]+)M\s*\)", line)
        model = m.group(1)
        mfr_raw = m.group(2)
        name = m.group(3)
        pad_raw = pad.group(1) if pad else "None"
        reserve_fuel = float(reserve.group(1)) if reserve else 0.0
        hull_mass = edmc_masses.get(model.lower(), edmc_masses.get(name.lower(), 100.0))
        records.append(
            {
                "key": model.lower(),
                "model": model,
                "name": name,
                "manufacturer": MANUFACTURER_MAP.get(mfr_raw, "UNKNOWN"),
                "pad_size": PAD_SIZE_MAP.get(pad_raw, "NONE"),
                "hull_mass": hull_mass,
                "reserve_fuel_capacity": reserve_fuel,
            }
        )
    return records


def extract_commodities(eddi_dir: Path) -> list[dict[str, Any]]:
    """Extract commodity records from EDDI CommodityDefinition.cs."""
    comm_path = eddi_dir / "DataDefinitions" / "CommodityDefinition.cs"
    content = comm_path.read_text(encoding="utf-8")
    pattern = (
        r"public\s+static\s+readonly\s+CommodityDefinition\s+\w+\s*=\s*"
        r'new\(\s*(\d+|null)\s*,\s*"([^"]+)"\s*,\s*(\w+)\s*,\s*([\d\.\-]+)\s*,\s*(true|false)'
    )
    records: list[dict[str, Any]] = []
    for m in re.finditer(pattern, content):
        raw_id, symbol, category_raw, avg_price_raw, rare_raw = m.groups()
        records.append(
            {
                "key": symbol.lower(),
                "fdev_id": int(raw_id) if raw_id != "null" else 0,
                "symbol": symbol,
                "name": symbol,
                "category": CATEGORY_MAP.get(category_raw, "UNKNOWN"),
                "average_price": int(float(avg_price_raw)),
                "is_rare": rare_raw == "true",
            }
        )
    return records


def extract_modules(eddi_dir: Path, edmc_dir: Path) -> list[dict[str, Any]]:
    """Extract outfitting module records from EDDI ModuleDefinitions.cs and EDMC modules.json."""
    edmc_path = edmc_dir / "modules.json"
    edmc_masses: dict[str, float] = {}
    if edmc_path.is_file():
        data = json.loads(edmc_path.read_text(encoding="utf-8"))
        for k, v in data.items():
            edmc_masses[k.lower()] = float(v.get("mass", 0.0))

    eddi_path = eddi_dir / "DataDefinitions" / "ModuleDefinitions.cs"
    content = eddi_path.read_text(encoding="utf-8")
    pattern = r'new\(\s*"([^"]+)",\s*"([^"]+)",\s*(\d+),\s*"([^"]+)",\s*([\d\-]+)'
    records: list[dict[str, Any]] = []
    for idx, m in enumerate(re.finditer(pattern, content), start=128000000):
        symbol, name, class_raw, rating, _ = m.groups()
        records.append(
            {
                "key": symbol.lower(),
                "fdev_id": idx,
                "symbol": symbol,
                "name": name,
                "class_num": int(class_raw),
                "rating": rating,
                "mass": edmc_masses.get(symbol.lower(), 0.0),
            }
        )
    return records


def _sha256_file(path: Path) -> str:
    return f"sha256:{hashlib.sha256(path.read_bytes()).hexdigest()}"


def extract_catalogs(
    source_id: str,
    eddi_dir: Path,
    edmc_dir: Path,
    rules_path: Path,
    repo_root: Path,
) -> dict[str, Any]:
    """Extract ships, commodities, and modules into canonical IR JSON."""
    fingerprints: dict[str, str] = {
        str(rules_path.relative_to(repo_root)): _sha256_file(rules_path),
    }
    for label, path in (
        ("eddi/ShipDefinitions.cs", eddi_dir / "DataDefinitions" / "ShipDefinitions.cs"),
        ("eddi/CommodityDefinition.cs", eddi_dir / "DataDefinitions" / "CommodityDefinition.cs"),
        ("eddi/ModuleDefinitions.cs", eddi_dir / "DataDefinitions" / "ModuleDefinitions.cs"),
        ("edmc/ships.json", edmc_dir / "ships.json"),
        ("edmc/modules.json", edmc_dir / "modules.json"),
    ):
        if path.is_file():
            fingerprints[label] = _sha256_file(path)

    return {
        "schema_version": "1.0",
        "source_id": source_id,
        "source_type": "static_repo",
        "generator": "ed-catalog-extractor==0.1.0",
        "input_fingerprints": fingerprints,
        "models": [],
        "enums": [],
        "catalogs": {
            "ships": extract_ships(eddi_dir, edmc_dir),
            "commodities": extract_commodities(eddi_dir),
            "modules": extract_modules(eddi_dir, edmc_dir),
        },
    }


def run_build(repo_root: Path, source_id: str) -> Path:
    """Resolve source config from rules/sources.yaml and write data/derived IR JSON."""
    rules_path = repo_root / "rules" / "sources.yaml"
    cfg = yaml.safe_load(rules_path.read_text(encoding="utf-8"))
    source_cfg = cfg["sources"][source_id]
    if not source_cfg.get("enabled", True):
        raise RuntimeError(f"Source '{source_id}' is disabled in rules/sources.yaml")

    staged = source_cfg["staged_paths"]
    fallback = source_cfg["fallback_local_paths"]
    eddi_dir = (
        repo_root / staged["eddi"]
        if (repo_root / staged["eddi"]).is_dir()
        else Path(fallback["eddi"])
    )
    edmc_dir = (
        repo_root / staged["edmc"]
        if (repo_root / staged["edmc"]).is_dir()
        else Path(fallback["edmc"])
    )
    if not eddi_dir.is_dir() or not edmc_dir.is_dir():
        raise FileNotFoundError(f"Missing catalog repos: eddi={eddi_dir}, edmc={edmc_dir}")

    ir = extract_catalogs(source_id, eddi_dir, edmc_dir, rules_path, repo_root)
    out_path = repo_root / source_cfg["output_ir"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(ir, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out_path
