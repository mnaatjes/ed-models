"""In-memory static outfitting module catalog adapter composed from generated SDD records."""

from __future__ import annotations

from ed_models._generated.catalogs.modules import MODULE_RECORDS
from ed_models.core.domain.ships.module import ShipModule
from ed_models.core.ports.driven.module_catalog_port import ModuleCatalogProviderPort

_MODULES_BY_SYMBOL: dict[str, ShipModule] = {
    rec["key"]: ShipModule(
        fdev_id=int(rec["fdev_id"]),
        symbol=rec["symbol"],
        name=rec["name"],
        class_num=int(rec["class_num"]),
        rating=rec["rating"],
        mass=float(rec["mass"]),
    )
    for rec in MODULE_RECORDS
}

_MODULES_BY_ID: dict[int, ShipModule] = {_m.fdev_id: _m for _m in _MODULES_BY_SYMBOL.values()}


class StaticModuleCatalogAdapter(ModuleCatalogProviderPort):
    """In-memory static catalog provider for outfitting modules."""

    def get_module_by_id(self, fdev_id: int) -> ShipModule | None:
        return _MODULES_BY_ID.get(fdev_id)

    def get_module_by_symbol(self, symbol: str) -> ShipModule | None:
        return _MODULES_BY_SYMBOL.get(symbol.lower())
