"""Stateless forward and reverse canonical-key resolution backed by generated catalogs."""

from __future__ import annotations

import re

from ed_models._generated.catalogs.commodities import COMMODITY_RECORDS
from ed_models._generated.catalogs.localisation import (
    CANONICAL_KEY_LABELS,
    LABEL_TO_CANONICAL_KEYS,
)
from ed_models._generated.catalogs.modules import MODULE_RECORDS
from ed_models._generated.catalogs.ships import SHIP_HULL_RECORDS

_DECORATED_NAME_RE = re.compile(r"^\$[^:#]+:#[^=]+=(?P<val>[^;]+);?$")


def _build_indexes() -> tuple[dict[str, str], dict[str, tuple[str, ...]]]:
    casefold_labels: dict[str, str] = {}
    reverse_buckets: dict[str, list[str]] = {}

    def _add(key: str, label: str) -> None:
        norm_key = key.casefold()
        if norm_key not in casefold_labels:
            casefold_labels[norm_key] = label
        norm_label = label.strip().casefold()
        if norm_label:
            bucket = reverse_buckets.setdefault(norm_label, [])
            if key not in bucket:
                bucket.append(key)

    for key, label in CANONICAL_KEY_LABELS.items():
        _add(key, label)

    for label_norm, keys in LABEL_TO_CANONICAL_KEYS.items():
        bucket = reverse_buckets.setdefault(label_norm, [])
        for key in keys:
            if key not in bucket:
                bucket.append(key)

    for rec in SHIP_HULL_RECORDS:
        k = str(rec.get("model") or rec.get("key") or "")
        name = str(rec.get("name") or "")
        if k and name:
            _add(k, name)

    for rec in COMMODITY_RECORDS:
        k = str(rec.get("symbol") or rec.get("key") or "")
        name = str(rec.get("name") or "")
        if k and name:
            _add(k, name)

    for rec in MODULE_RECORDS:
        k = str(rec.get("symbol") or rec.get("key") or "")
        name = str(rec.get("name") or "")
        if k and name:
            _add(k, name)

    return casefold_labels, {k: tuple(v) for k, v in reverse_buckets.items()}


_CASEFOLD_LABELS, _REVERSE_LABELS = _build_indexes()


def resolve_display_name(
    key: str,
    *,
    localised: str | None = None,
) -> str:
    """Resolve an Elite Dangerous canonical key to a human-readable label."""
    if localised is not None:
        stripped_loc = localised.strip()
        if stripped_loc:
            return stripped_loc

    if key in CANONICAL_KEY_LABELS:
        return CANONICAL_KEY_LABELS[key]

    decorated = _DECORATED_NAME_RE.match(key.strip())
    if decorated is not None:
        return decorated.group("val").strip()

    found = _CASEFOLD_LABELS.get(key.strip().casefold())
    if found is not None:
        return found

    return key


def resolve_canonical_keys(label: str) -> tuple[str, ...]:
    """Reverse-resolve a human-readable label (case-insensitive) to canonical key(s)."""
    norm = label.strip().casefold()
    if not norm:
        return ()
    return _REVERSE_LABELS.get(norm, ())
