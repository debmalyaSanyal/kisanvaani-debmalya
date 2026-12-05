from pathlib import Path
import re
import shutil

ROOT = Path.cwd()
PATCH = Path(__file__).parent
MAIN = ROOT / "backend/app/main.py"

for rel in [
    "backend/app/agents/finance.py",
    "backend/app/agents/schemes.py",
    "backend/app/agents/supply_chain.py",
]:
    dst = ROOT / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PATCH / rel, dst)

main = MAIN.read_text(encoding="utf-8")
# Put the result expansion before the authoritative route status so an agent's
# internal status (e.g. "available") cannot overwrite the public API status.
main = main.replace(
    '"status": "answered", "answer": "I found the loan and recent account activity recorded for your member account. Please treat these as synthetic demo records.", **result',
    '**result, "status": "answered", "answer": "I found the loan and recent account activity recorded for your member account. Please treat these as synthetic demo records."'
)
main = main.replace(
    '"status": "answered", "answer": "Here is the matching scheme information and any application recorded for your account. This does not confirm eligibility.", **result',
    '**result, "status": "answered", "answer": "Here is the matching scheme information and any application recorded for your account. This does not confirm eligibility."'
)
main = main.replace(
    '"status": "answered", "answer": "Here are the storage bookings recorded for your account.", **result',
    '**result, "status": "answered", "answer": "Here are the storage bookings recorded for your account."'
)
main = main.replace(
    '"status": "answered", "answer": "Here is the depot inventory snapshot for your district. Confirm stock with the depot before travelling.", **result',
    '**result, "status": "answered", "answer": "Here is the depot inventory snapshot for your district. Confirm stock with the depot before travelling."'
)
MAIN.write_text(main, encoding="utf-8")
print("Milestone 6 fixes applied.")
