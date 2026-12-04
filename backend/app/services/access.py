from fastapi import HTTPException
from backend.app.services.data import table


def authorise_farmer_record(user_id: str, role: str, farmer_id: str) -> None:
    role = (role or "").lower()
    if role == "farmer":
        if user_id != farmer_id:
            raise HTTPException(status_code=403, detail="Access denied")
        return
    if role == "field_officer":
        staff = table("staff")
        row = staff[(staff.staff_id.astype(str) == str(user_id)) & (staff.role == "field_officer")]
        farmer = table("farmers")
        target = farmer[farmer.farmer_id.astype(str) == str(farmer_id)]
        if row.empty or target.empty or str(row.iloc[0].district).casefold() != str(target.iloc[0].district).casefold():
            raise HTTPException(status_code=403, detail="District access denied")
        return
    if role == "expert":
        # Experts do not get direct farmer-record access in this MVP.
        raise HTTPException(status_code=403, detail="Experts may access escalated tickets only")
    raise HTTPException(status_code=403, detail="Role not permitted")
