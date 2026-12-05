from __future__ import annotations

from backend.app.services.data import table


def farmer_finance_summary(farmer_id: str) -> dict:
    """Return only the selected farmer's synthetic loan and ledger records."""
    loans = table("loans")
    loans = loans[loans.farmer_id.astype(str) == str(farmer_id)]
    ledger = table("ledger")
    ledger = ledger[ledger.farmer_id.astype(str) == str(farmer_id)]
    if loans.empty and ledger.empty:
        return {"status": "not_found", "loans": [], "transactions": [], "sources": []}

    loan_rows = loans.where(loans.notna(), None).to_dict(orient="records")
    tx = ledger.sort_values("date", ascending=False).head(5)
    transaction_rows = tx.where(tx.notna(), None).to_dict(orient="records")
    return {
        "status": "available",
        "loans": loan_rows,
        "recent_transactions": transaction_rows,
        "sources": ["structured/loans.csv", "structured/ledger.csv"],
        "synthetic_data": True,
        "notice": "These are synthetic demonstration records, not a bank statement or financial advice.",
    }
