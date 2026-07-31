import re

# The issue might be that re.match doesn't backtrack properly with ?
line = "def my_function(x):\n    pass"

# Try different patterns
patterns = [
    r"async? def\s+(\w+)\s*\((.*?)\)\s*:",
    r"async?\s*def\s+(\w+)\s*\((.*?)\)\s*:",
    r"(?:async\s+)?def\s+(\w+)\s*\((.*?)\)\s*:",
    r"async?\s*def\s+(\w+)\s*\((.*?)\)\s*:",
    r"(async\s+)?def\s+(\w+)\s*\((.*?)\)\s*:",
]

for i, pat in enumerate(patterns):
    match = re.match(pat, line)
    print(f"Pattern {i+1}: {pat[:60]}")
    print(f"  Result: {match is not None}")
    if match:
        print(f"  Groups: {match.groups()}")
    print()
