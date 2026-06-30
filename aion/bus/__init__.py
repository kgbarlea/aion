"""Message bus module for decoupled channel-agent communication."""

from aion.bus.events import InboundMessage, OutboundMessage
from aion.bus.queue import MessageBus

__all__ = ["MessageBus", "InboundMessage", "OutboundMessage"]
