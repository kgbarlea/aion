#!/usr/bin/env python3
"""Simple test to check if exec tool works."""

import subprocess
import sys

# Test direct command execution
print("Testing direct command execution:")
result = subprocess.run(["echo", "hello"], capture_output=True, text=True, shell=True)
print(f"echo hello: {result.stdout.strip()}")

result = subprocess.run(["dir"], capture_output=True, text=True, shell=True)
print(f"dir: {result.stdout.strip()}")

result = subprocess.run(["python", "--version"], capture_output=True, text=True, shell=True)
print(f"python --version: {result.stdout.strip()}")