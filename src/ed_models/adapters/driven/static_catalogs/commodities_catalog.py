"""In-memory static commodity catalog adapter composed from generated SDD records."""

from __future__ import annotations

from ed_models._generated.catalogs.commodities import COMMODITY_RECORDS
from ed_models.core.domain.commodities.commodity import CommodityEntity
from ed_models.core.domain.types.commodity_category import CommodityCategory
from ed_models.core.ports.driven.commodity_catalog_port import CommodityCatalogProviderPort

_COMMODITIES_BY_SYMBOL: dict[str, CommodityEntity] = {
    rec["key"]: CommodityEntity(
        fdev_id=int(rec["fdev_id"]),
        symbol=rec["symbol"],
        name=rec["name"],
        category=CommodityCategory[rec["category"]],
        average_price=int(rec["average_price"]),
        is_rare=bool(rec["is_rare"]),
    )
    for rec in COMMODITY_RECORDS
}

_COMMODITIES_BY_ID: dict[int, CommodityEntity] = {
    c.fdev_id: c for c in _COMMODITIES_BY_SYMBOL.values() if c.fdev_id > 0
}


class StaticCommodityCatalogAdapter(CommodityCatalogProviderPort):
    """In-memory static catalog provider for commodities with safe fallback."""

    def get_commodity_by_id(self, fdev_id: int) -> CommodityEntity | None:
        return _COMMODITIES_BY_ID.get(fdev_id)

    def get_commodity_by_symbol(self, symbol: str) -> CommodityEntity | None:
        clean_symbol = symbol.lower().strip("$").rstrip(";").removesuffix("_name")
        match = _COMMODITIES_BY_SYMBOL.get(clean_symbol)
        if match is not None:
            return match
        # Fallback for uncataloged items to prevent crashes (RISK-02)
        return CommodityEntity(
            fdev_id=0,
            symbol=symbol,
            name=symbol,
            category=CommodityCategory.UNKNOWN,
            average_price=0,
        )
