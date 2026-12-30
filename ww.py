from storage import ensure_indexes_and_seed, ping_db

print("ping_db:", ping_db())
ensure_indexes_and_seed()
print("indexes & seed OK")
