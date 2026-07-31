from pathlib import Path
from acie import ACIEStore

# Initialize for local analysis (uses default DB_FILE: "acie_database.db")
store = ACIEStore(db_path=Path("C:\\aion-main\\acie_database.db"))

# Index the whole directory
count = store.load_local_directory("./aion-main/")
print(f"Indexed {count} files")

# Now you can query the whole project
results = store.execute_query("SELECT name, file FROM functions LIMIT 10")
for r in results:
    print(r)
