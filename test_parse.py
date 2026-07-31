import re

# Test the regex from load_local_directory
line = "def some_function(arg1, arg2):\n    pass"

match = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*:", line)
print(f"Line 1 match: {match}")

# Test a class
line2 = "class MyClass:\n    pass"
match2 = re.match(r"(async\s+)?class\s+(\w+)", line2)
print(f"Line 2 match: {match2}")

# Test the actual pattern used
line3 = "class MyClass:\n    pass"
match3 = re.match(r"(class|async\s+)?class\s+(\w+)", line3)
print(f"Line 3 match: {match3}")
print(f"  group 0: {match3.group(0)}")
print(f"  group 2: {match3.group(2)}")

# Test a function with async
line4 = "async def async_func(x):\n    pass"
match4 = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*:", line4)
print(f"Line 4 match: {match4}")
if match4:
    print(f"  group 1: {match4.group(1)}")
