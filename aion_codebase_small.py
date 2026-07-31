from pathlib import Path
from acie import ACIEStore

# Initialize for local analysis (uses default DB_FILE: "acie_database.db")
store = ACIEStore(db_path=Path("C:\\aion-main\\acie_database.db"))

# Index a small test directory (replace with your actual small directory path)
# Options: 
#   - C:\aion-main\test  (if you have a test folder)
#   - C:\aion-main\acie.py (just the script file)
#   - C:\aion-main\*.py (all Python files)
small_dir = Path("C:\\aion-main\\aion\\cli")  # Change this to your small directory

print(f"Indexing directory: {small_dir}")
print(f"Directory exists: {small_dir.exists()}")
print(f"Is directory: {small_dir.is_dir()}")

# Only run indexing if the directory exists and is a directory
if small_dir.exists() and small_dir.is_dir():
    count = store.load_local_directory(small_dir)
    print(f"Indexed {count} files")
else:
    print("Please create a test directory or change the path above to a valid small directory")
    print("Example: Create 'C:\\aion-main\\test' folder with a few Python files")

# Now you can query the whole project (this will only contain files from your small directory)
# results = store.execute_query("SELECT name, file FROM functions LIMIT 10")
# for r in results:
#     print(r)
