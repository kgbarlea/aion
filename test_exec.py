#!/usr/bin/env python3
"""Test script to verify exec tool functionality."""

import asyncio
import sys
import os

# Add the aion directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'aion'))

from aion.agent.tools.shell import ExecTool
from aion.config.schema import Config
from aion.agent.tools.context import RequestContext

async def test_exec_tool():
    """Test the exec tool with simple commands."""
    # Create a basic config
    config = Config()
    
    # Create a request context (minimal for testing)
    ctx = RequestContext(
        config=config,
        workspace=os.getcwd(),
    )
    
    # Create the exec tool
    tool = ExecTool.create(ctx)
    
    # Test simple commands
    print("Testing 'echo hello'...")
    result = await tool.execute(command="echo hello")
    print(f"Result: {result}")
    
    print("\nTesting 'dir'...")
    result = await tool.execute(command="dir")
    print(f"Result: {result}")
    
    print("\nTesting 'python --version'...")
    result = await tool.execute(command="python --version")
    print(f"Result: {result}")

if __name__ == "__main__":
    asyncio.run(test_exec_tool())