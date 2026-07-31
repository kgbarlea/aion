# Test script to verify debug prints in load_local_directory
from acie import ACIEStore

store = ACIEStore()
print("Starting test: load_local_directory")
print(f"Result: {store}")
result = store.load_local_directory(r"C:\aion-main")
print(f"Result: {result}")
