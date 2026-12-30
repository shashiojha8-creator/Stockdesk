import os, pymongo
from pathlib import Path
env_path = Path("/storage/emulated/0/Stock dhanbad/.env")
if env_path.exists():
    for line in env_path.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))
uri = os.environ.get("MONGODB_URI", "")
print("URI prefix:", uri.split("@")[0].split(":")[0], "host:", uri.split("@")[-1][:40])
c = pymongo.MongoClient(uri, serverSelectionTimeoutMS=8000)
print(c.admin.command("ping"))
