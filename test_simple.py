import re

line = "def my_function(x):\n    pass"
match = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*:", line)
print(f"Result: {match}")
if match:
    print(f"Group 1: {match.group(1)}")
    print(f"Group 2: {match.group(2)}")
