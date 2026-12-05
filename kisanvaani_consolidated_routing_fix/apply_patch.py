from pathlib import Path
import shutil

root = Path.cwd()
patch_root = Path(__file__).resolve().parent
targets = [
    (patch_root / "backend/app/main.py", root / "backend/app/main.py"),
    (patch_root / "backend/app/agents/orchestrator.py", root / "backend/app/agents/orchestrator.py"),
]
for source, target in targets:
    if not target.is_file():
        raise SystemExit(f"Expected repository file not found: {target}")
for source, target in targets:
    backup = target.with_suffix(target.suffix + ".before_routing_recovery")
    if not backup.exists():
        shutil.copy2(target, backup)
    shutil.copy2(source, target)
print("Consolidated routing recovery patch applied.")
print("Backups saved beside the original files with .before_routing_recovery suffix.")
print("Run: python -m pytest -q")
