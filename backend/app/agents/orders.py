from backend.app.services.data import table


def farmer_orders(farmer_id: str) -> list[dict]:
    df = table("orders")
    df = df[df.farmer_id.astype(str) == str(farmer_id)].sort_values("ordered_on", ascending=False)
    return df.where(df.notna(), None).to_dict(orient="records")
