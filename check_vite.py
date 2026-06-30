import os
print("Files in webui directory:")
for f in os.listdir(r"c:\aion-main\webui"):
    print(f"  {f}")

vite_path = r"c:\aion-main\webui\vite.config.ts"
if os.path.exists(vite_path):
    print(f"\n{vite_path} exists")
    with open(vite_path, 'r') as f:
        content = f.read()
        print("First 200 chars:")
        print(content[:200])
else:
    print(f"\n{vite_path} does NOT exist")