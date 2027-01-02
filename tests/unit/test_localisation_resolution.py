"""Unit tests for canonical-key forward and reverse resolution in ed-models."""

from __future__ import annotations

from ed_models import (
    create_domain_facade,
    resolve_canonical_keys,
    resolve_display_name,
)


def test_resolve_display_name_precedence_tiers() -> None:
    # 1. Explicit live *_Localised wins over everything.
    assert (
        resolve_display_name("$economy_Industrial;", localised="Custom Industrial")
        == "Custom Industrial"
    )
    # 2. Generated catalog dollar token lookup.
    assert resolve_display_name("$MULTIPLAYER_SCENARIO42_TITLE;") == "Nav Beacon"
    # 3. Decorated NPC template extraction.
    assert resolve_display_name("$npc_name_decorate:#name=Duke Kordus;") == "Duke Kordus"
    # 4. Unwrapped ID + case-insensitive ship/item lookup.
    assert resolve_display_name("viper") == "Viper Mk III"
    assert resolve_display_name("VIPER") == "Viper Mk III"
    # 5. Unknown key returns input unchanged.
    assert resolve_display_name("$unknown_Token_123;") == "$unknown_Token_123;"


def test_resolve_canonical_keys_reverse_lookup() -> None:
    assert "$MULTIPLAYER_SCENARIO42_TITLE;" in resolve_canonical_keys("Nav Beacon")
    assert "$MULTIPLAYER_SCENARIO42_TITLE;" in resolve_canonical_keys("  nav beacon  ")
    assert "viper" in resolve_canonical_keys("Viper Mk III")
    assert resolve_canonical_keys("Nonexistent Label XYZ") == ()


def test_facade_exposes_localisation_methods() -> None:
    facade = create_domain_facade()
    assert facade.get_display_name("$Faction_HappinessBand2;") == "Happy"
    assert "$Faction_HappinessBand2;" in facade.get_canonical_keys("Happy")
