"""LocalisationSourcePort adapters and multi-source reconciliation for canonical keys."""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol

import yaml  # type: ignore[import-untyped]

TokenKind = Literal["dollar_token", "decorated_token", "unwrapped_id"]


def classify_token_kind(key: str) -> TokenKind:
    """Classify canonical key syntax."""
    if key.startswith("$"):
        return "decorated_token" if ":#" in key else "dollar_token"
    return "unwrapped_id"


@dataclass(frozen=True)
class LocalisationCandidate:
    """Single canonical-key-to-label candidate emitted by an upstream source adapter."""

    canonical_key: str
    label: str
    token_kind: TokenKind
    source_name: str
    priority: int
    frequency: int = 1


class LocalisationSourcePort(Protocol):
    """Port implemented by all canonical-key localisation source adapters."""

    @property
    def source_name(self) -> str: ...

    @property
    def priority(self) -> int: ...

    def extract(self) -> list[LocalisationCandidate]: ...


class OverridesYamlAdapter:
    """Priority-1 HitL overrides from rules/overrides.yaml (`localisation_overrides`)."""

    def __init__(self, overrides_path: Path) -> None:
        self._path = overrides_path

    @property
    def source_name(self) -> str:
        return "rules/overrides.yaml"

    @property
    def priority(self) -> int:
        return 1

    def extract(self) -> list[LocalisationCandidate]:
        if not self._path.is_file():
            return []
        raw = yaml.safe_load(self._path.read_text(encoding="utf-8")) or {}
        mapping = raw.get("localisation_overrides") or {}
        out: list[LocalisationCandidate] = []
        for key, label in sorted(mapping.items()):
            if isinstance(key, str) and isinstance(label, str) and key and label.strip():
                out.append(
                    LocalisationCandidate(
                        canonical_key=key,
                        label=label.strip(),
                        token_kind=classify_token_kind(key),
                        source_name=self.source_name,
                        priority=self.priority,
                    )
                )
        return out


class FDevIdsCsvAdapter:
    """Priority-2 adapter for EDCD/FDevIDs CSV tables (commodity.csv, rare_commodity.csv)."""

    def __init__(self, base_dir: Path) -> None:
        self._base_dir = base_dir

    @property
    def source_name(self) -> str:
        return "EDCD/FDevIDs"

    @property
    def priority(self) -> int:
        return 2

    def extract(self) -> list[LocalisationCandidate]:
        if not self._base_dir.is_dir():
            return []
        out: list[LocalisationCandidate] = []
        for csv_name in ("commodity.csv", "rare_commodity.csv"):
            csv_path = self._base_dir / csv_name
            if not csv_path.is_file():
                continue
            with csv_path.open("r", encoding="utf-8", newline="") as handle:
                reader = csv.DictReader(handle)
                for row in reader:
                    sym = (row.get("symbol") or "").strip()
                    name = (row.get("name") or "").strip()
                    if sym and name:
                        out.append(
                            LocalisationCandidate(
                                canonical_key=sym,
                                label=name,
                                token_kind=classify_token_kind(sym),
                                source_name=self.source_name,
                                priority=self.priority,
                            )
                        )
        return out


class EdmcLookupAdapter:
    """Priority-2 adapter for EDMarketConnector staged ship/FDevIDs tables."""

    def __init__(self, edmc_dir: Path) -> None:
        self._edmc_dir = edmc_dir

    @property
    def source_name(self) -> str:
        return "EDMarketConnector"

    @property
    def priority(self) -> int:
        return 2

    def extract(self) -> list[LocalisationCandidate]:
        if not self._edmc_dir.is_dir():
            return []
        out: list[LocalisationCandidate] = []
        ships_path = self._edmc_dir / "ships.json"
        if ships_path.is_file():
            data = json.loads(ships_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for key, info in sorted(data.items()):
                    name = info.get("name") if isinstance(info, dict) else None
                    if isinstance(key, str) and isinstance(name, str) and key and name.strip():
                        out.append(
                            LocalisationCandidate(
                                canonical_key=key,
                                label=name.strip(),
                                token_kind=classify_token_kind(key),
                                source_name=self.source_name,
                                priority=self.priority,
                            )
                        )
        fdev_dir = self._edmc_dir / "FDevIDs"
        if fdev_dir.is_dir():
            for cand in FDevIdsCsvAdapter(fdev_dir).extract():
                out.append(
                    LocalisationCandidate(
                        canonical_key=cand.canonical_key,
                        label=cand.label,
                        token_kind=cand.token_kind,
                        source_name=self.source_name,
                        priority=self.priority,
                    )
                )
        return out


class CanonicalCatalogJsonAdapter:
    """Priority-3 adapter ingesting canonical-key-catalog seed/capture JSON."""

    def __init__(self, seed_path: Path) -> None:
        self._seed_path = seed_path

    @property
    def source_name(self) -> str:
        return "canonical-key-catalog"

    @property
    def priority(self) -> int:
        return 3

    def extract(self) -> list[LocalisationCandidate]:
        if not self._seed_path.is_file():
            return []
        data = json.loads(self._seed_path.read_text(encoding="utf-8"))
        raw_entries = data.get("entries") or data.get("catalog") or []
        out: list[LocalisationCandidate] = []
        for item in raw_entries:
            key = item.get("canonical_key")
            loc_values = item.get("localised_values") or []
            count = int(item.get("count") or 1)
            if not isinstance(key, str) or not key or not loc_values:
                continue
            for idx, loc in enumerate(loc_values):
                if isinstance(loc, str) and loc.strip():
                    out.append(
                        LocalisationCandidate(
                            canonical_key=key,
                            label=loc.strip(),
                            token_kind=classify_token_kind(key),
                            source_name=self.source_name,
                            priority=self.priority,
                            frequency=max(1, count - idx),
                        )
                    )
        return out


class EddiResourceAdapter:
    """Priority-4 fallback adapter for EDDI JSON/resource definitions."""

    def __init__(self, eddi_dir: Path) -> None:
        self._eddi_dir = eddi_dir

    @property
    def source_name(self) -> str:
        return "EDCD/EDDI"

    @property
    def priority(self) -> int:
        return 4

    def extract(self) -> list[LocalisationCandidate]:
        if not self._eddi_dir.is_dir():
            return []
        out: list[LocalisationCandidate] = []
        for json_file in sorted(self._eddi_dir.glob("DataDefinitions/*.json")):
            try:
                loaded = json.loads(json_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if isinstance(loaded, dict):
                for key, val in sorted(loaded.items()):
                    if isinstance(val, str) and key.startswith("$") and val.strip():
                        out.append(
                            LocalisationCandidate(
                                canonical_key=key,
                                label=val.strip(),
                                token_kind=classify_token_kind(key),
                                source_name=self.source_name,
                                priority=self.priority,
                            )
                        )
        return out


def reconcile_candidates(
    candidates: list[LocalisationCandidate],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Reconcile multi-source candidates by priority then frequency, returning (records, conflicts)."""
    grouped: dict[str, list[LocalisationCandidate]] = {}
    for cand in candidates:
        grouped.setdefault(cand.canonical_key, []).append(cand)

    records: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []

    for key in sorted(grouped):
        group = grouped[key]
        ranked = sorted(
            group,
            key=lambda c: (c.priority, -c.frequency, c.label, c.source_name),
        )
        winner = ranked[0]
        distinct_labels = sorted({c.label for c in group})
        if len(distinct_labels) > 1:
            conflicts.append(
                {
                    "canonical_key": key,
                    "chosen_label": winner.label,
                    "chosen_source": winner.source_name,
                    "candidates": [
                        {
                            "label": c.label,
                            "source": c.source_name,
                            "priority": c.priority,
                            "frequency": c.frequency,
                        }
                        for c in ranked
                    ],
                }
            )
        records.append(
            {
                "key": key,
                "canonical_key": key,
                "token_kind": winner.token_kind,
                "label": winner.label,
                "sources": sorted({c.source_name for c in group}),
                "frequency": sum(c.frequency for c in group),
            }
        )
    return records, conflicts


def _sha256_text(text: str) -> str:
    return f"sha256:{hashlib.sha256(text.encode('utf-8')).hexdigest()}"


def run_localisation_build(repo_root: Path) -> Path:
    """Run all LocalisationSourcePort adapters and write data/derived/catalogs/localisation.json."""
    rules_dir = repo_root / "rules"
    sources_cfg = yaml.safe_load((rules_dir / "sources.yaml").read_text(encoding="utf-8")) or {}
    loc_cfg = (sources_cfg.get("sources") or {}).get("localisation") or {}

    staged = repo_root / ".local" / "staged"
    adapters: list[LocalisationSourcePort] = [
        OverridesYamlAdapter(rules_dir / "overrides.yaml"),
        FDevIdsCsvAdapter(staged / "FDevIDs"),
        EdmcLookupAdapter(staged / "EDMarketConnector"),
        CanonicalCatalogJsonAdapter(repo_root / "data" / "seed" / "canonical_key_catalog.json"),
        EddiResourceAdapter(staged / "EDDI"),
    ]

    all_candidates: list[LocalisationCandidate] = []
    fingerprints: dict[str, str] = {}
    for adapter in adapters:
        extracted = adapter.extract()
        all_candidates.extend(extracted)
        fingerprints[adapter.source_name] = _sha256_text(
            json.dumps(
                [(c.canonical_key, c.label, c.frequency) for c in extracted],
                sort_keys=True,
            )
        )

    records, conflicts = reconcile_candidates(all_candidates)
    out_rel = loc_cfg.get("output_ir") or "data/derived/catalogs/localisation.json"
    out_path = repo_root / out_rel
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source_id": "localisation",
        "input_fingerprints": fingerprints,
        "models": [],
        "catalogs": {"localisation": records},
    }
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    conflict_path = repo_root / ".local" / "reports" / "localisation_conflicts.json"
    conflict_path.parent.mkdir(parents=True, exist_ok=True)
    conflict_path.write_text(json.dumps(conflicts, indent=2) + "\n", encoding="utf-8")
    return out_path
