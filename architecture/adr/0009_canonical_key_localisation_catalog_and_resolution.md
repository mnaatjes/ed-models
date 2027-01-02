---
title: "ADR 0009: Canonical Key Localisation Catalog and Resolution in ed-models"
tags: ["adr", "ed-models", "canonical-keys", "localisation", "sdd", "facade"]
created_at: "2027-01-02"
last_updated_at: "2027-01-02"
status: "Accepted"
---

# ADR 0009: Canonical Key Localisation Catalog and Resolution in `ed-models`

* **Status:** Accepted
* **Date:** 2027-01-02
* **Deciders:** `@mnaatjes`
* **Supersedes:** None
* **References:**
  * `ed-integration-smoke/architecture/rfcs/0041_canonical_key_resolution_and_catalog_codegen.md`
  * `ed-integration-smoke/architecture/reference/canonical_keys_and_localisation_reference.md`
  * `architecture/rfcs/0001_spec_driven_model_and_catalog_pipeline.md`
  * `architecture/adr/0004_static_catalogs_and_domain_entity_codification.md`
  * `architecture/adr/0007_driving_facade_capability_boundaries_and_method_taxonomy.md`

---

## 1. Context and Problem Statement

*Elite Dangerous* journal and companion payloads emit language-neutral canonical keys (`$economy_Industrial;`, `$SYSTEM_SECURITY_high;`, `$npc_name_decorate:#name=Duke Kordus;`, `diamondbackxl`, `amm_grenade_shield`) alongside optional `*_Localised` sibling fields.

Downstream reducers (`ed-state-client`) and wire translators (`ed-translator` / EDDN) must preserve canonical keys and strip `*_Localised` fields, whereas operator-facing UIs (`event-board`, dashboards, reports) need human-readable display labels and occasional reverse lookup (display label to canonical key).

We must decide where canonical-key resolution and its Spec-Driven codegen pipeline belong in the `ed-*` fleet.

---

## 2. Decision Drivers

1. **Zero Dependency Cycles:** Any package in the fleet—including `ed-event-client`, `ed-state-client`, `ed-harness`, and UI prototypes—must be able to resolve labels without adding new upstream dependencies.
2. **Reuse Pattern B SDD Infrastructure:** Avoid duplicating `uv` workspace plumbing, SDD invariant gates (`ENF-SDD-01`–`ENF-SDD-10`), and release workflows for static lookup data.
3. **Offline Deterministic CI:** `ed-model-compiler build` and `check` must execute without live network access or game client captures.
4. **Pure DTO / Wire Separation:** Event dataclasses and EDDN wire DTOs must continue to carry raw canonical keys verbatim.

---

## 3. Considered Options

1. **New Standalone `ed-localisation` Repository:**
   * *Rejected:* Excessive packaging, CI, and version-pinning overhead for static lookup dictionaries that sit alongside `ships`, `commodities`, and `modules`.
2. **`ed-translator`:**
   * *Rejected:* Scoped to external wire protocol translation (EDDN, Inara, Spansh), where EDDN explicitly forbids `*_Localised` fields.
3. **`ed-state-client`:**
   * *Rejected:* Too high in the dependency DAG; stateless `ed-event-client` and `ed-models` consumers could not depend on it.
4. **`ed-models` Pattern B SDD Pipeline Extension (Selected):**
   * *Accepted:* `ed-models` sits at the root of the fleet dependency DAG and already compiles static catalogs (`_generated/catalogs/{ships,commodities,modules}.py`) via `tools/ed-catalog-extractor` and `tools/ed-model-compiler`.

---

## 4. Decision Outcome

Adopt **Option 4**: extend `ed-models` as the fleet Single Source of Truth for canonical-key-to-display-name (`resolve_display_name`) and reverse (`resolve_canonical_keys`) resolution:

* Ingest `EDCD/FDevIDs`, `EDMarketConnector`, `EDDI`, empirical `canonical-key-catalog` JSON snapshots, and `rules/overrides.yaml` via `LocalisationSourcePort` adapters inside `tools/ed-catalog-extractor`.
* Keep raw upstream clones/CSVs untracked in `.local/staged/` while tracking `rules/overrides.yaml`, `data/seed/canonical_key_catalog.json`, `data/derived/catalogs/localisation.json`, and `src/ed_models/_generated/catalogs/localisation.py` in git.
* Expose `resolve_display_name()` and `resolve_canonical_keys()` on `EliteDomainFacade` and as top-level exports on `ed_models`.

---

## 5. Consequences

* **Positive:** Zero new fleet repositories; downstream UIs gain 1-line deterministic resolution with zero runtime I/O.
* **Negative / Tradeoffs:** Adds one generated catalog (`localisation.py`) and extractor adapters to `ed-models`, governed by existing `ed-model-compiler check` drift gates.
