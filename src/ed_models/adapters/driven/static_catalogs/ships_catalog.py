"""In-memory static ship catalog adapter composed from generated SDD records."""

from __future__ import annotations

from ed_models._generated.catalogs.ships import SHIP_HULL_RECORDS
from ed_models.core.domain.ships.hull import ShipHull
from ed_models.core.domain.types.manufacturer import Manufacturer
from ed_models.core.domain.types.pad_size import PadSize
from ed_models.core.ports.driven.ship_catalog_port import ShipCatalogProviderPort

_HULLS: dict[str, ShipHull] = {
    rec["key"]: ShipHull(
        model=rec["model"],
        name=rec["name"],
        manufacturer=Manufacturer[rec["manufacturer"]],
        pad_size=PadSize[rec["pad_size"]],
        hull_mass=float(rec["hull_mass"]),
        reserve_fuel_capacity=float(rec["reserve_fuel_capacity"]),
    )
    for rec in SHIP_HULL_RECORDS
}


class StaticShipCatalogAdapter(ShipCatalogProviderPort):
    """In-memory static catalog provider for ship hull specifications."""

    def get_hull_spec(self, model: str) -> ShipHull | None:
        return _HULLS.get(model.lower())

    def list_all_hulls(self) -> list[ShipHull]:
        return list(_HULLS.values())
