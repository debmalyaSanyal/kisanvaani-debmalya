from __future__ import annotations

from backend.app.services.data import table


def _records(frame):
    # Cast to object before replacing missing values; otherwise float NaN survives
    # DataFrame.where(..., None) and FastAPI's strict JSON encoder rejects it.
    return frame.astype(object).where(frame.notna(), None).to_dict(orient="records")


def farmer_finance_summary(farmer_id: str) -> dict:
    """Return only the selected farmer's synthetic loan and ledger records."""
    loans = table("loans")
    loans = loans[loans.farmer_id.astype(str) == str(farmer_id)]
    ledger = table("ledger")
    ledger = ledger[ledger.farmer_id.astype(str) == str(farmer_id)]
    if loans.empty and ledger.empty:
        return {"status": "not_found", "loans": [], "transactions": [], "sources": []}

    tx = ledger.sort_values("date", ascending=False).head(5)
    return {
        "status": "available",
        "loans": _records(loans),
        "recent_transactions": _records(tx),
        "sources": ["structured/loans.csv", "structured/ledger.csv"],
        "synthetic_data": True,
        "notice": "These are synthetic demonstration records, not a bank statement or financial advice.",
    }
