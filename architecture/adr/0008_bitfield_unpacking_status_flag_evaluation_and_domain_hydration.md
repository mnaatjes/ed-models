---
title: "ADR 0008: Bitfield Unpacking, Status Flag Evaluation, and Domain Model Hydration"
tags: ["architecture", "adr", "status-json", "telemetry", "bitmasks", "status-flags", "hexagonal-architecture"]
created_at: "2026-11-03"
last_updated_at: "2026-11-03"
---

# ADR 0008: Bitfield Unpacking, Status Flag Evaluation, and Domain Model Hydration

* **Status:** Accepted
* **Date:** 2026-11-03
* **Deciders:** Michael Naatjes, Antigravity Agent
* **Consulted:** [ADR 0001](file:///home/michael/src/github.com/mnaatjes/ed-models/architecture/adr/0001_ed_models_core_game_logic_and_catalog_architecture.md), [ADR 0002](file:///home/michael/src/github.com/mnaatjes/ed-models/architecture/adr/0002_domain_scope_and_boundary_enforcement.md), [ADR 0007](file:///home/michael/src/github.com/mnaatjes/ed-models/architecture/adr/0007_driving_facade_capability_boundaries_and_method_taxonomy.md), [UC-03](file:///home/michael/src/github.com/mnaatjes/ed-models/architecture/use-cases/UC-03_unpack_cockpit_telemetry_status.md)

---

## 1. Context and Problem Statement

Frontier Developments emits the physical, spatial, and electrical state of the player's ship, SRV, and on-foot commander at 1 Hz via `Status.json`. Rather than serializing individual boolean fields, Frontier packs up to 64 discrete binary operational states across two 32-bit unsigned integers: `Flags` (cockpit flight indicators) and `Flags2` (Odyssey on-foot and social indicators).

Consuming applications across the fleet (`ed-telemetry`, `ed-connector`, integration harnesses, and TUI dashboards) require instantaneous access to these indicators (e.g. `is_docked`, `landing_gear_down`, `shields_up`, `night_vision`, `silent_running`).

Without explicit fleet-wide boundary governance regarding how these bitmasks are evaluated:
1. **Bitwise Arithmetic Duplication:** Consuming applications independently duplicate raw bitwise operations (`flags & (1 << 28)`), leading to divergent bitmask constants and maintenance friction across repositories.
2. **Boundary Contamination:** Ambiguity arises regarding whether `ed-schema` or `ed-models` owns telemetry schema parsing. Under [ADR 0008 in `ed-schema`](file:///home/michael/src/github.com/mnaatjes/ed-schema/architecture/adr/0008_scope_and_boundary_enforcement_mechanisms.md), `ed-schema` is strictly prohibited from containing game logic or internal Frontier telemetry models.
3. **Incomplete Domain Hydration:** Preserving `Flags` solely as raw integers (`snapshot.flags: int = 151060492`) pushes cognitive parsing load onto downstream consumers instead of delivering rich, self-describing domain entities.

Where does bitfield unpacking, status flag evaluation, and telemetry domain model hydration reside, and what API contracts govern this transformation?

---

## 2. Decision Drivers

* **Singular Domain Authority:** `ed-models` must serve as the sole, authoritative library for decoding Frontier game telemetry bitfields.
* **Zero Game Logic in Schema Engines:** Guarantee that `ed-schema` remains 100% agnostic of game client telemetry, handling only third-party external API contracts (`eddn`, `spansh`, `inara`).
* **$O(1)$ Bitfield Evaluation Performance:** Unpacking must occur with minimal CPU overhead and zero memory allocation penalty across continuous 1-second telemetry streams.
* **Ergonomic Domain Accessors:** Consuming applications must interact with typed `StatusFlags` / `StatusFlags2` enums, frozen active flag sets, and idiomatic boolean properties rather than raw integer arithmetic.
* **Stateless Purity (`HEXA-TRUTH-01`):** Telemetry parsing must remain a pure functional transformation from raw primitives to immutable value objects without holding mutable player history.

---

## 3. Considered Options

* **Option 1: Distributed Bitwise Arithmetic in Consuming Apps.** Consuming apps read raw integer `Flags` and maintain their own bitwise constants (`(flags & 0x10000000) != 0`).
* **Option 2: Schema Validation & Code-Generated DTOs in `ed-schema`.** Author JSON schemas for `Status.json` in `ed-schema` and compile DTOs.
* **Option 3: Singular Domain Ownership and Rich Hydration in `ed-models` (Selected).** `ed-models` singularly owns `StatusFlags` / `StatusFlags2` definitions and provides complete, ergonomic domain hydration via `EliteDomainFacade.parse_telemetry()`.

---

## 4. Decision Outcome

**Chosen Option:** **Option 3: Singular Domain Ownership and Rich Hydration in `ed-models`.**

### 4.1 Boundary Scope & Fleet Separation of Concerns

1. **`ed-schema` Boundary:**
   - **Exclusively Out-of-Scope:** `Status.json`, `Journal.*.log`, and all Frontier client telemetry are strictly excluded from `ed-schema`.
   - `ed-schema` governs only external third-party API transports (`spansh`, `eddn`, `inara`, `capi`).
2. **`ed-models` Boundary:**
   - **Singular Ownership:** `src/ed_models/core/domain/status/` holds the exclusive definition of:
     - `StatusFlags` (32-bit ship/SRV cockpit bitmask flags)
     - `StatusFlags2` (32-bit Odyssey on-foot/social bitmask flags)
     - `GuiFocus` (cockpit panel focus enumeration)
     - `StatusTelemetry` (immutable hydrated domain snapshot)
3. **`ed-telemetry` Boundary:**
   - Reads `Status.json` from the host filesystem, performs delta-change checks, and feeds raw data over the network to consuming applications. Zero domain modeling logic.

---

### 4.2 Status Model & Hydration Architecture

In accordance with [UC-03](file:///home/michael/src/github.com/mnaatjes/ed-models/architecture/use-cases/UC-03_unpack_cockpit_telemetry_status.md), `EliteDomainFacade.parse_telemetry()` transforms raw primitives into an immutable `StatusTelemetry` domain model.

```mermaid
flowchart LR
    subgraph Input ["Frontier Telemetry Inputs"]
        RAW_F["Flags: int (e.g. 151060492)"]
        RAW_F2["Flags2: int (e.g. 0)"]
        RAW_PIPS["Pips: (SYS, ENG, WEP)"]
        RAW_FUEL["Fuel: (Main, Reservoir)"]
    end

    subgraph Facade ["EliteDomainFacade"]
        PARSE["parse_telemetry(...)"]
    end

    subgraph DomainModel ["ed_models.core.domain.status.StatusTelemetry"]
        ACTIVE["active_flags: frozenset[StatusFlags]"]
        ACTIVE2["active_flags2: frozenset[StatusFlags2]"]
        CHECK["has_flag(flag: StatusFlags) -> bool"]
        BOOLS["Ergonomic Boolean Properties:\n- landing_gear_down: bool\n- shields_up: bool\n- night_vision: bool\n- silent_running: bool\n- cargo_scoop_deployed: bool\n- analysis_mode: bool"]
    end

    RAW_F --> PARSE
    RAW_F2 --> PARSE
    RAW_PIPS --> PARSE
    RAW_FUEL --> PARSE
    PARSE --> DomainModel
```

### 4.3 Required Model Ergonomics

The `StatusTelemetry` dataclass must expose:

1. **Active Enum Collections:**
   ```python
   @property
   def active_flags(self) -> frozenset[StatusFlags]:
       """Returns frozen set of all active 32-bit StatusFlags."""

   @property
   def active_flags2(self) -> frozenset[StatusFlags2]:
       """Returns frozen set of all active 32-bit StatusFlags2."""
   ```
2. **Membership Query Method:**
   ```python
   def has_flag(self, flag: StatusFlags | StatusFlags2) -> bool:
       """Determine whether a specific StatusFlags or StatusFlags2 bit is high."""
   ```
3. **First-Class Operational Boolean Accessors:**
   - `landing_gear_down: bool` (Bit 2)
   - `shields_up: bool` (Bit 3)
   - `supercruise: bool` (Bit 4)
   - `flight_assist_off: bool` (Inverted Bit 5)
   - `hardpoints_deployed: bool` (Bit 6)
   - `lights_on: bool` (Bit 8)
   - `cargo_scoop_deployed: bool` (Bit 9)
   - `silent_running: bool` (Bit 10)
   - `night_vision: bool` (Bit 28)
   - `analysis_mode: bool` (Bit 27)

---

## 5. Consequences

### Positive
* **Elimination of Duplicated Bitwise Logic:** Consuming scripts and services call `telemetry.landing_gear_down` or `telemetry.has_flag(StatusFlags.NIGHT_VISION)` without performing manual bit shifting.
* **Guaranteed Fleet Architectural Integrity:** Reaffirms the strict boundary that `ed-schema` does not ingest or touch Frontier client game files, while `ed-models` remains the pure domain authority.
* **Zero Runtime Allocation Penalty:** Bitfield evaluation properties on `StatusTelemetry` are computed via lightweight bitwise operations on cached integers without copying objects.

### Negative / Trade-offs
* **Model Surface Area:** Increases the property count on `StatusTelemetry` in `ed-models` to cover all 47 individual bitflag indicators.

---

## 6. References

* [UC-03: Unpack Cockpit Telemetry Status](file:///home/michael/src/github.com/mnaatjes/ed-models/architecture/use-cases/UC-03_unpack_cockpit_telemetry_status.md)
* [ADR 0001: ed-models Core Game Logic and Catalog Architecture](file:///home/michael/src/github.com/mnaatjes/ed-models/architecture/adr/0001_ed_models_core_game_logic_and_catalog_architecture.md)
* [ADR 0007: Driving Facade Capability Boundaries and Method Taxonomy](file:///home/michael/src/github.com/mnaatjes/ed-models/architecture/adr/0007_driving_facade_capability_boundaries_and_method_taxonomy.md)
* [ADR 0008 in ed-schema: Scope and Boundary Enforcement Mechanisms](file:///home/michael/src/github.com/mnaatjes/ed-schema/architecture/adr/0008_scope_and_boundary_enforcement_mechanisms.md)
