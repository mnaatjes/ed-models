# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.4.0] - 2026-11-01

## [0.4.0] - 2027-01-02

### Added

- Authored `ADR 0009` and `SDD-009` specifying `ed-models` as the fleet SSoT for canonical-key localisation (`#18`).
- Added `LocalisationSourcePort` and 5 extractor adapters (`OverridesYamlAdapter`, `FDevIdsCsvAdapter`, `EdmcLookupAdapter`, `CanonicalCatalogJsonAdapter`, `EddiResourceAdapter`) with priority + frequency reconciliation (`#19`).
- Seeded `data/seed/canonical_key_catalog.json` (`733` keys) and generated `data/derived/catalogs/localisation.json` + `src/ed_models/_generated/catalogs/localisation.py` (`CANONICAL_KEY_LABELS`, `LABEL_TO_CANONICAL_KEYS`, `#19`).
- Added `resolve_display_name()` and `resolve_canonical_keys()` at `ed_models` package root and `get_display_name()` / `get_canonical_keys()` on `EliteDomainFacade` (`#19`).

### Changed

- Updated `docs/how-to/compile_models_and_catalogs.md`, `docs/reference/facade_api_reference.md`, `GEMINI.md`, and `.agents/skills/run-models-scripts/SKILL.md` for `localisation` codegen and Pattern B SDD CLIs (`#19`).

## [0.3.0] - 2027-01-01

### Added

- Implemented Pattern B Spec-Driven model and catalog pipeline (`RFC 0001`, `#16`, `#17`).
- Added `uv` workspace packages `tools/ed-ts-extractor/`, `tools/ed-catalog-extractor/`, `tools/ed-corpus-miner/` (`.db`/`.jsonl`), and `tools/ed-model-compiler/` (`build`/`check`/`status` with `--json`/`-V`, `#17`).
- Added `rules/{sources,overrides,custom_models}.yaml`, committed `data/derived/{ed_journal,catalogs}/models.json` IRs with SHA-256 `input_fingerprints`, and `docs/how-to/compile_models_and_catalogs.md` (`#16`, `#17`).
- Added `src/ed_models/_generated/`, `tests/architecture/{test_sdd_invariants,test_wheel_isolation}.py`, and `.github/workflows/sdd_invariants.yml` (`#17`).

### Changed

- Refactored `core/domain/events/{base,parser}.py` and `adapters/driven/static_catalogs/{ships,commodities,modules}_catalog.py` to compose from `src/ed_models/_generated/` (`#17`).

### Removed

- Removed legacy `scripts/extract_models.py` and `scripts/compile_catalogs.py` (`#17`).

## [0.2.3] - 2026-12-30

### Added
- Aligned Agent & LLM context (`AGENTS.md`, `.agents/skills/verify-all/SKILL.md`, and `run-models-scripts/SKILL.md`) per `RFC 0032` (`#12`, `#13`).

## [0.2.2] - 2026-12-29

### Changed
- Sorted `ed_models.__all__` alphabetically and exported `__version__` (`FAC-01`, `#11`).
- Added `test_facade_invariants_fac01_fac10()` in `tests/unit/test_facade.py` (`#11`).

### Removed
- Deleted unused `src/ed_models/adapters/driving/cli_health.py` stub and `Container.build_cli_health_adapter()` (`FAC-10`, `#11`).

## [0.2.1] - 2026-11-01

### Fixed
- Fixed polymorphic `Scan` deserialization in `parse_journal_event` to dynamically resolve into concrete domain dataclasses (`ScanStar`, `ScanPlanet`, or `ScanOther`) based on payload discriminators (`StarType`, `PlanetClass`).

### Added
- Added missing `GameModeChange` domain event dataclass in `startup/` events package.

## [0.2.0] - 2026-11-01

### Added
- Authored ADR 0002 defining domain scope boundaries, contract elasticity, and inheritance rules.
- Authored SDD-003 and implemented 4-tier automated boundary enforcement gates (Pre-commit, AST Pytest suite, Import Linter, and CI).
- Authored ADR 0003 establishing offline TypeScript AST extraction pipeline for harvesting `kayahr/ed-journal`.
- Authored SDD-004 specifying extraction pipeline architecture, lexical parsing rules, hoister logic, and code synthesis.
- Implemented `scripts/extract_models.py` build-time code generator in `scripts/`.
- Synthesized base `JournalEvent` (`slots=True`, `kw_only=True`) and 284+ journal event models partitioned across 11 category packages (`carrier`, `combat`, `exploration`, `odyssey`, `other`, `powerplay`, `squadrons`, `startup`, `station`, `trade`, `travel`).
- Synthesized universal domain types (`StarType`, `BodyType`, `StationService`, `StationType`, `PlanetClass`, `PowerState1`, `PowerState2`, `PowerState`) and pure spatial vector `Coordinates3D`.
- Authored ADR 0004 defining static catalogs (ships, modules, commodities) and core domain entities.
- Authored SDD-005 specifying static catalog driven adapters, secondary driven ports, and harvester tooling.
- Implemented `scripts/compile_catalogs.py` harvesting `EDCD/EDDI` and `EDMarketConnector`.
- Implemented pure domain entities `ShipHull`, `ShipModule`, and `CommodityEntity` with invariant validation guards.
- Implemented `Manufacturer`, `PadSize`, and `CommodityCategory` StrEnums.
- Implemented secondary driven ports `ShipCatalogProviderPort`, `ModuleCatalogProviderPort`, and `CommodityCatalogProviderPort`.
- Implemented in-memory static driven adapters in `src/ed_models/adapters/driven/static_catalogs/` (47 ship hulls, 1,260 outfitting modules, 444 commodities with safe fallback for uncataloged items).
- Added in-memory test doubles in `tests/doubles/fake_catalogs.py`.

## [0.1.0] - 2026-11-01

### Added
- Initial project scaffolding initialized from `python-hexagonal-template`.
- Hexagonal architecture directory topology (`core/domain/`, `core/ports/`, `core/use_cases/`, `adapters/`, `bootstrap/`).
- Architecture documentation tree aligned with Unified Process disciplines (`risk/`, `use-cases/`, `adr/`, `designs/`, `rfcs/`, `api/`).
- Migrated foundational ADR 0001 (Pure Domain Architecture, Catalogs & Facade) and SDD-002 (Repository Scaffold and Setup).
- Architectural layer boundary tests enforcing `HEXA-TRUTH-01` through `HEXA-TRUTH-17`.

<!-- Conversation ID: 35fc6240-8370-4435-b40a-d95be1c01c97 -->
