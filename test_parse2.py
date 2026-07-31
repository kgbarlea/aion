import os
import re

filepath = os.path.join(os.getcwd(), 'aion\\cli\\commands.py')
print(f'Looking for: {filepath}')
if os.path.exists(filepath):
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    lines = content.split('\n')
    for i, line in enumerate(lines[:50]):
        if 'def ' in line or 'async def ' in line:
            match = re.match(r'async? def\s+(\w+)\s*\((.*?)\)\s*:', line)
            print(f'{i+1}: {repr(line)[:80]} -> match={match is not None}')
            if match:
                print(f'   name={match.group(1)}, args={match.group(2)}')
else:
    print('File not found')
