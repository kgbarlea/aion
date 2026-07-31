with open(r'C:\aion-main\acie.py', 'r') as f:
    lines = f.readlines()
    for i, line in enumerate(lines[:580], 1):
        print(f'{i}: {repr(line)}')
