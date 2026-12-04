# Milestone 2: Spray safety screening

This milestone adds a deterministic spray-safety screening endpoint.

## Endpoint

`POST /safety/spray`

Example JSON:

```json
{
  "farmer_id": "F0011",
  "chemical": "Florimectin 5 SG",
  "crop": "cotton",
  "target": "pink bollworm"
}
```

The farmer's district is derived from the authorised farmer record; clients cannot choose a different district.

## Rules enforced

- Unknown chemicals, banned products, restricted products, and unlisted chemical/crop/target combinations are blocked and escalated.
- Weather is read from the synthetic district feed using the hackathon fixed evaluation clock (`2026-12-01T21:30:00+05:30`).
- Rain probability of 50% or higher and wind above 15 km/h block the screening.
- If weather data is missing or stale, the service fails closed.
- When no weather threshold is triggered, the result remains `review_required`. It is not approval or a spray prescription.
- Dose register values are returned only as reference limits, explicitly not as a prescription.

All chemical names, limits and weather data are synthetic. This endpoint is a hackathon safety-screening demonstration, not real agricultural advice.
