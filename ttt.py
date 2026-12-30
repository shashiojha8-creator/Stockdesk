import os
from pathlib import Path
import tracker

candidates = [
    Path.cwd() / ".env",
    Path(tracker.__file__).resolve().parent / ".env",
    Path("/storage/emulated/0/Stock dhanbad/.env"),
]

print("cwd:", Path.cwd())
print("tracker_file:", Path(tracker.__file__).resolve())

for p in candidates:
    print(p, "-> exists:", p.exists(), "size:", p.stat().st_size if p.exists() else -1)
    if p.exists():
        keys = [line.split("=", 1)[0].strip() for line in p.read_text(encoding="utf-8").splitlines() if "=" in line and not line.strip().startswith("#")]
        print("   keys:", keys)
