#!/usr/bin/env python3
"""Script to create an Excel skill using the skill-creator."""

import subprocess
import sys
import os

def create_excel_skill():
    """Create an Excel skill using the skill-creator init_skill.py script."""
    
    # Path to the init_skill.py script
    init_skill_path = r"c:\aion-main\aion\skills\skill-creator\scripts\init_skill.py"
    
    # Arguments for creating the excel skill
    args = [
        sys.executable,  # Use the same Python interpreter
        init_skill_path,
        "excel-helper",  # Skill name
        "--path", r"c:\aion-main\skills",  # Output directory
        "--resources", "scripts",  # We want scripts directory
        "--examples"  # Include example files
    ]
    
    print(f"Running: {' '.join(args)}")
    
    try:
        result = subprocess.run(args, capture_output=True, text=True, cwd=r"c:\aion-main")
        print("STDOUT:")
        print(result.stdout)
        print("STDERR:")
        print(result.stderr)
        print(f"Return code: {result.returncode}")
        
        if result.returncode == 0:
            print("\nSkill created successfully!")
            print("Now you need to edit the SKILL.md file to add your Excel functionality.")
        else:
            print("\nFailed to create skill.")
            
    except Exception as e:
        print(f"Error running init_skill.py: {e}")

if __name__ == "__main__":
    create_excel_skill()