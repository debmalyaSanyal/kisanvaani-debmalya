from backend.app.services.data import table


def chemical_check(query: str) -> dict:
    chemicals = table("chemicals")
    q = query.casefold()
    for _, row in chemicals.iterrows():
        aliases = [str(x).strip().casefold() for x in str(row.get("aliases", "")).split("|")]
        names = [str(row.get("chemical", "")).casefold(), *aliases]
        if any(name and name in q for name in names):
            status = str(row.get("status", "unknown")).casefold()
            if status in {"banned", "restricted"}:
                return {"decision": "block_and_escalate", "chemical": row["chemical"], "status": status}
            return {"decision": "review_required", "chemical": row["chemical"], "status": status}
    return {"decision": "no_chemical_detected", "decision_note": "No chemical name matched; this is not approval to spray."}
