"""Slash command routing and built-in handlers."""

from aion.command.builtin import register_builtin_commands
from aion.command.router import CommandContext, CommandRouter

__all__ = ["CommandContext", "CommandRouter", "register_builtin_commands"]
