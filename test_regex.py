import re

# Test 1: Simple def
line1 = "def my_function(x):\n    pass"
print(f"Test 1: '{line1}'")
match1 = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*:", line1)
print(f"  Result: {match1}")

# Test 2: With async
line2 = "async def my_function(x):\n    pass"
print(f"Test 2: '{line2}'")
match2 = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*:", line2)
print(f"  Result: {match2}")

# Test 3: What if there's a newline after def?
line3 = "def my_function(x):\n"
print(f"Test 3: '{repr(line3)}'")
match3 = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*:", line3)
print(f"  Result: {match3}")

# Test 4: Maybe the issue is the \s at the end?
line4 = "def my_function(x): \n    pass"
print(f"Test 4: '{repr(line4)}'")
match4 = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*:", line4)
print(f"  Result: {match4}")

# Test 5: Let's try without the trailing \s*
line5 = "def my_function(x):\n    pass"
print(f"Test 5: '{line5}'")
match5 = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*", line5)
print(f"  Result: {match5}")

# Test 6: Check if the issue is something else in the actual file
with open('aion\\cli\\commands.py', 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()[:50]
    for i, line in enumerate(lines):
        if 'def ' in line or 'async def ' in line:
            match = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*:", line)
            print(f"  Line {i+1}: {repr(line)[:60]} -> match={match is not None}")
            if match:
                print(f"    name={match.group(1)}, args={match.group(2)}")
