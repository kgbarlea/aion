"""Quick test to see indexing results from a small directory."""
from pathlib import Path
import os
from acie import ACIEStore

# Create a small test directory under C:\aion-main
test_dir = Path("C:\\aion-main\\quick_test_dir")
test_file = test_dir / "my_test.py"

test_content = """# My test file
def my_function():
    \"\"\"This is a test function with documentation.
    
    It takes an argument and returns a value.
    \"\"\"
    return 42
    
class MyClass:
    \"\"\"A simple class.\"\"\"
    def method(self):
        \"\"\"A method in the class.\"\"\"
        pass
"""

test_dir.mkdir(parents=True, exist_ok=True)
test_file.write_text(test_content)

print("Test directory:", test_dir)
print("Test file:", test_file)
print()

# Check if files exist
py_files = list(test_dir.rglob("*.py"))
print("Python files found:", py_files)
print()

# Initialize store
store = ACIEStore(db_path=Path("C:\\aion-main\\acie_database.db"))

# Check if database exists and is readable
if test_dir.exists():
    print("Indexing directory:", test_dir)
    count = store.load_local_directory(test_dir)
    print("Indexed", count, "files")
    print()

    # Query the results
    print("Querying functions from indexed files...")
    results = store.execute_query("SELECT name, file, doc FROM functions")
    for r in results:
        print("  Function:", r['name'])
        print("    File:", r['file'])
        if r['doc']:
            print("    Doc:", r['doc'])
        print()

    print("Done! Check C:\\aion-main\\acie_database.db for persistent results.")
    print("Clean up test dir with: rmdir /s /q C:\\aion-main\\quick_test_dir")