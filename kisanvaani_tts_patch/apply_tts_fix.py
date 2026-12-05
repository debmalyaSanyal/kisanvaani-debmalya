from pathlib import Path
import shutil

root = Path.cwd()
target = root / "frontend" / "index.html"
source = Path(__file__).resolve().parent / "frontend" / "index.html"
if not (root / "backend").is_dir() or not (root / "tests").is_dir():
    raise SystemExit("Run this script from your KisanVaani repository root.")
if not source.is_file():
    raise SystemExit("Patch frontend/index.html is missing.")
backup = target.with_name("index.html.before_tts_fix")
if target.exists() and not backup.exists():
    shutil.copy2(target, backup)
target.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(source, target)
print("Updated frontend/index.html. Previous file backup:", backup)
print("Restart uvicorn and hard-refresh the browser.")
