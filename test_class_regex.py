import re

patterns = [
    r"(class|async\s+)?class\s+(\w+)",  # Current
    r"(?:class|async\s+)?class\s+(\w+)",  # Fixed with non-capturing group
    r"(async\s+)?class\s+(\w+)",  # Current for class
    r"(?:async\s+)?class\s+(\w+)",  # Fixed for class
]

test_lines = [
    "class MyClass:\n    pass",
    "async def my_func(x):\n    pass",
    "def my_func(x):\n    pass",
    "async class AsyncClass:\n    pass",  # Weird but possible
    "class InnerClass:",
]

for pat in patterns:
    print(f"Pattern: {pat}")
    for line in test_lines:
        match = re.match(pat, line)
        print(f"  '{line[:30]}' -> {match is not None}")
        if match:
            print(f"    Groups: {match.groups()}")
    print()
