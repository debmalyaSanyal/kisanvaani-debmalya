from __future__ import annotations

from fastapi import HTTPException

from backend.app.services.data import table


def authorise_farmer_record(user_id: str, role: str, farmer_id: str) -> None:
    """Enforce demo identity and row-level access for a farmer record.

    Demo headers are not production authentication. A production deployment
    must replace this function's identity inputs with verified JWT claims.
    """
    user_id = (user_id or "").strip()
    role = (role or "").strip().casefold()
    farmer_id = (farmer_id or "").strip()

    if not farmer_id:
        raise HTTPException(status_code=400, detail="farmer_id is required")

    farmers = table("farmers")
    target = farmers[farmers["farmer_id"].astype(str) == farmer_id]
    if target.empty:
        raise HTTPException(status_code=404, detail="Farmer not found")

    if role == "farmer":
        if user_id != farmer_id:
            raise HTTPException(status_code=403, detail="Access denied")
        return

    if role == "field_officer":
        staff = table("staff")
        officer = staff[
            (staff["staff_id"].astype(str) == user_id)
            & (staff["role"].astype(str).str.casefold() == "field_officer")
        ]
        if officer.empty:
            raise HTTPException(status_code=403, detail="Field officer identity not recognised")

        officer_district = str(officer.iloc[0]["district"]).strip().casefold()
        farmer_district = str(target.iloc[0]["district"]).strip().casefold()
        if not officer_district or officer_district != farmer_district:
            raise HTTPException(status_code=403, detail="District access denied")
        return

    if role == "expert":
        raise HTTPException(
            status_code=403,
            detail="Experts may access farmer records only through assigned escalated tickets",
        )

    if role == "admin":
        raise HTTPException(status_code=403, detail="Admins do not have direct farmer-record access")

    raise HTTPException(status_code=403, detail="Role not permitted")
