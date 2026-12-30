from storage import ensure_indexes_and_seed, get_client, ping_db

print("ping_db:", ping_db())
try:
    res = get_client().admin.command("ping")
    print("admin ping:", res)
    ensure_indexes_and_seed()
    print("indexes & seed OK")
except Exception as e:
    print("EXACT ERROR:", type(e).__name__, e)
