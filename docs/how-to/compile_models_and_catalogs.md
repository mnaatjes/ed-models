---
title: "How to Compile Domain Models and Static Catalogs"
tags: ["how-to", "sdd", "cli", "ed-models", "codegen"]
created_at: "2027-01-01"
last_updated_at: "2027-01-01"
---

# How to Compile Domain Models and Static Catalogs

This guide explains how to update `ed-models` when upstream sources change—whether from a TypeScript repository (`kayahr/ed-journal`), static catalog repositories (`EDDI`, `EDMarketConnector`), or recorded gameplay data (`.db` / `.jsonl` files from `ed-harness`).

---

## Prerequisites

Sync the `uv` workspace so both `ed-models` and all `tools/*` CLI commands are installed:

```bash
uv sync --all-extras --all-packages --locked
```

---

## 1. Stage Upstream Data Locally (Optional)

If you are refreshing data from an upstream repository or a new capture file, place or clone the raw source under `.local/staged/` (this directory is gitignored):

```text
.local/staged/
  ed-journal/          # kayahr/ed-journal checkout
  EDDI/                # EDDI checkout
  EDMarketConnector/   # EDMarketConnector checkout
  harness_run.db       # SQLite capture from ed-harness
  journal_capture.jsonl
```

Register any new source in `rules/sources.yaml` by pairing a `source_id` with its `source_type` (`ts_ast`, `static_repo`, `sqlite`, or `jsonl`) and `staged_path`.

---

## 2. Extract Source Data into `data/derived/`

Run the extractor matching your source type to produce a normalized JSON Intermediate Representation (IR) with SHA-256 provenance:

```bash
# TypeScript event interfaces (e.g., kayahr/ed-journal)
uv run ed-ts-extract build --source kayahr_ed_journal

# Static catalog repositories (e.g., EDDI / EDMarketConnector)
uv run ed-catalog-extract build --source catalogs

# Canonical-key localisation catalog (overrides + FDevIDs/EDMC + data/seed/canonical_key_catalog.json + EDDI)
uv run ed-catalog-extract build --source localisation

# Empirical captures (.db SQLite or .jsonl logs)
uv run ed-corpus-mine build --source harness_capture
```

Each command updates `data/derived/<source_id>/models.json` (or `data/derived/catalogs/localisation.json` for `localisation`).

---

## 3. Lock Human Overrides in `rules/overrides.yaml`

1. Inspect the generated review summary in `docs/reference/derived/` (and `.local/reports/localisation_conflicts.json` for multi-source label disagreements) to spot field collisions, type mismatches, or cross-stream conflicts.
2. Record your resolution in `rules/overrides.yaml` (`model_overrides`, `catalog_overrides`, or `localisation_overrides`).
3. `ed-model-compile` validates every key in `rules/overrides.yaml` against `data/derived/` and fails if an override key does not match any known model or field.

---

## 4. Compile `_generated/` Modules

Run the offline compiler to regenerate `src/ed_models/_generated/` and derived reference docs:

```bash
uv run ed-model-compile build
```

Never edit files inside `src/ed_models/_generated/` by hand. Extend or re-export them in `src/ed_models/core/domain/` or `src/ed_models/adapters/driven/static_catalogs/`.

---

## 5. Verify Zero Drift and Check Status

Run the read-only drift gate (the same check enforced by `.github/workflows/sdd_invariants.yml`):

```bash
uv run ed-model-compile check
```

Inspect pipeline health or emit machine-readable output (`RFC 0031`):

```bash
uv run ed-model-compile status --json
uv run ed-model-compile --version
```

Finally, run the full repository verification suite:

```bash
uv run python scripts/verify.py
```
