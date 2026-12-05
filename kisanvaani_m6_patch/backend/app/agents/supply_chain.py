from __future__ import annotations

from backend.app.services.data import table


def depot_inventory(district: str, item_query: str | None = None) -> dict:
    depots = table("depots")
    depots = depots[depots.district.astype(str).str.casefold() == str(district).casefold()]
    if depots.empty:
        return {"status": "not_found", "depots": [], "inventory": [], "sources": []}
    depot_ids = depots.depot_id.astype(str).tolist()
    inventory = table("depot_inventory")
    inventory = inventory[inventory.depot_id.astype(str).isin(depot_ids)]
    if item_query:
        needle = item_query.casefold().strip()
        inventory = inventory[inventory.item_name.astype(str).str.casefold().str.contains(needle, regex=False)]
    return {
        "status": "available" if not inventory.empty else "item_not_found",
        "depots": depots.where(depots.notna(), None).to_dict(orient="records"),
        "inventory": inventory.where(inventory.notna(), None).to_dict(orient="records"),
        "sources": ["structured/depots.csv", "structured/depot_inventory.csv"],
        "synthetic_data": True,
        "notice": "Inventory and prices are synthetic snapshots; confirm availability with the depot before travelling.",
    }


def farmer_storage_bookings(farmer_id: str) -> dict:
    bookings = table("storage_bookings")
    bookings = bookings[bookings.farmer_id.astype(str) == str(farmer_id)]
    return {
        "status": "available" if not bookings.empty else "no_records",
        "bookings": bookings.where(bookings.notna(), None).to_dict(orient="records"),
        "sources": ["structured/storage_bookings.csv"],
        "synthetic_data": True,
    }
