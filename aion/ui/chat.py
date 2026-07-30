"""WEBUI: Chat Interface

Chat component for Aion NiceGUI WebUI.
Handles message display, user input, and WebSocket communication with agent backend.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any, Callable

import websockets
from nicegui import ui

from aion.ui.theme import COLOR_ACCENT, COLOR_CARD_BACKGROUND

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


@dataclass
class ChatMessage:
    """Represents a chat message."""
    
    content: str
    role: str  # "user" or "agent"
    timestamp: datetime = field(default_factory=datetime.now)
    is_streaming: bool = False


class ChatClient:
    """WebSocket client for communicating with the agent backend."""
    
    def __init__(self, ws_url: str, token: str | None = None):
        """Initialize the chat client.
        
        Args:
            ws_url: WebSocket server URL
            token: Authentication token (optional)
        """
        self.ws_url = ws_url
        self.token = token
        self.websocket: websockets.WebSocketClientProtocol | None = None
        self.connected = False
        self.message_handlers: list[Callable[[dict[str, Any]], None]] = []
        self._receive_task: asyncio.Task | None = None
    
    async def connect(self) -> bool:
        """Establish WebSocket connection.
        
        Returns:
            True if connected successfully, False otherwise
        """
        try:
            headers = {}
            if self.token:
                headers["X-aion-Auth"] = self.token
            
            self.websocket = await websockets.connect(
                self.ws_url,
                extra_headers=headers,
                close_timeout=5,
            )
            self.connected = True
            self._receive_task = asyncio.create_task(self._receive_loop())
            return True
        except Exception as e:
            print(f"WebSocket connection failed: {e}")
            self.connected = False
            return False
    
    async def disconnect(self) -> None:
        """Close WebSocket connection."""
        if self._receive_task:
            self._receive_task.cancel()
        if self.websocket:
            await self.websocket.close()
        self.connected = False
        self.websocket = None
    
    async def _receive_loop(self) -> None:
        """Continuously receive messages from WebSocket."""
        if not self.websocket:
            return
        
        try:
            async for message in self.websocket:
                try:
                    data = json.loads(message)
                    for handler in self.message_handlers:
                        handler(data)
                except json.JSONDecodeError:
                    print(f"Invalid JSON received: {message}")
        except websockets.ConnectionClosed:
            self.connected = False
        except asyncio.CancelledError:
            pass
    
    def on_message(self, handler: Callable[[dict[str, Any]], None]) -> None:
        """Register a message handler.
        
        Args:
            handler: Callback function that receives parsed message dict
        """
        self.message_handlers.append(handler)
    
    async def send(self, message: dict[str, Any]) -> bool:
        """Send a message to the agent backend.
        
        Args:
            message: Message dict to send
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.websocket or not self.connected:
            return False
        
        try:
            await self.websocket.send(json.dumps(message))
            return True
        except Exception as e:
            print(f"Failed to send message: {e}")
            return False


class ChatComponent:
    """NiceGUI chat interface component."""
    
    def __init__(self, ws_port: int = 8765, chat_id: str = "default"):
        """Initialize the chat component.
        
        Args:
            ws_port: WebSocket server port
            chat_id: Unique chat session identifier
        """
        self.ws_port = ws_port
        self.chat_id = chat_id
        self.client: ChatClient | None = None
        self.messages: list[ChatMessage] = []
        self.is_thinking = False
        self._current_response = ""
        self._message_container: ui.element | None = None
        self._input_field: ui.input | None = None
        self._thinking_indicator: ui.element | None = None
    
    async def _bootstrap_token(self) -> str | None:
        """Fetch authentication token from bootstrap endpoint.
        
        Returns:
            Token string or None if failed
        """
        import aiohttp
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"http://localhost:{self.ws_port}/webui/bootstrap") as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get("token")
        except Exception as e:
            print(f"Bootstrap failed: {e}")
        return None
    
    async def connect(self) -> bool:
        """Connect to the agent backend WebSocket.
        
        Returns:
            True if connected successfully
        """
        ws_url = f"ws://localhost:{self.ws_port}/"
        token = await self._bootstrap_token()
        
        self.client = ChatClient(ws_url, token)
        self.client.on_message(self._handle_message)
        
        return await self.client.connect()
    
    def _handle_message(self, data: dict[str, Any]) -> None:
        """Handle incoming WebSocket messages.
        
        Args:
            data: Parsed message data
        """
        msg_type = data.get("type", "")
        
        if msg_type == "message":
            # Agent response
            content = data.get("content", "")
            if data.get("stream", False):
                # Streaming response
                self._current_response += content
                self._update_last_agent_message(self._current_response)
            else:
                # Complete message
                self.add_message(content, role="agent")
        
        elif msg_type == "start_response":
            # Agent starting to respond
            self.is_thinking = False
            self._current_response = ""
        
        elif msg_type == "end_response":
            # Agent finished responding
            self.is_thinking = False
            self._hide_thinking()
        
        elif msg_type == "error":
            # Error from agent
            error_msg = data.get("message", "Unknown error")
            self.add_message(f"⚠️ Error: {error_msg}", role="agent")
    
    def add_message(self, content: str, role: str = "user") -> None:
        """Add a message to the chat.
        
        Args:
            content: Message content
            role: "user" or "agent"
        """
        msg = ChatMessage(content=content, role=role)
        self.messages.append(msg)
        self._render_message(msg)
    
    def _render_message(self, msg: ChatMessage) -> None:
        """Render a message in the chat UI.
        
        Args:
            msg: Message to render
        """
        if not self._message_container:
            return
        
        with self._message_container:
            with ui.row().classes('w-full ' + ('justify-end' if msg.role == "user" else 'justify-start')):
                css_class = "chat-user" if msg.role == "user" else "chat-agent"
                
                with ui.card().classes(f'{css_class} q-pa-md').style('max-width: 70%;'):
                    # Render markdown content
                    ui.html(self._render_markdown(msg.content))
                    
                    # Timestamp
                    ui.label(msg.timestamp.strftime("%H:%M")).classes('text-xs').style(
                        'color: #b0bec5; margin-top: 8px;'
                    )
    
    def _render_markdown(self, text: str) -> str:
        """Convert markdown to HTML for display.
        
        Args:
            text: Markdown text
            
        Returns:
            HTML string
        """
        import re
        
        html = text
        
        # Code blocks
        html = re.sub(
            r'```(\w*)\n(.*?)```',
            r'<pre><code class="language-\1">\2</code></pre>',
            html,
            flags=re.DOTALL
        )
        
        # Inline code
        html = re.sub(r'`([^`]+)`', r'<code>\1</code>', html)
        
        # Bold
        html = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', html)
        
        # Italic
        html = re.sub(r'\*([^*]+)\*', r'<em>\1</em>', html)
        
        # Line breaks
        html = html.replace('\n', '<br>')
        
        return html
    
    def _update_last_agent_message(self, content: str) -> None:
        """Update the last agent message with new streaming content.
        
        Args:
            content: Updated message content
        """
        # Find last agent message or create new one
        last_agent_msg = None
        for msg in reversed(self.messages):
            if msg.role == "agent":
                last_agent_msg = msg
                break
        
        if last_agent_msg:
            last_agent_msg.content = content
            # Re-render would go here (simplified for now)
        else:
            self.add_message(content, role="agent")
    
    def _show_thinking(self) -> None:
        """Show the thinking indicator."""
        if not self._thinking_indicator:
            return
        
        self._thinking_indicator.clear()
        with self._thinking_indicator:
            with ui.row().classes('items-center gap-2'):
                ui.spinner('dots', size='sm').style(f'color: {COLOR_ACCENT};')
                ui.html('<span class="thinking-indicator">⚡ Aion is thinking...</span>')
        
        self.is_thinking = True
    
    def _hide_thinking(self) -> None:
        """Hide the thinking indicator."""
        if self._thinking_indicator:
            self._thinking_indicator.clear()
        self.is_thinking = False
    
    async def send_message(self, content: str) -> bool:
        """Send a user message to the agent.
        
        Args:
            content: Message content
            
        Returns:
            True if sent successfully
        """
        if not self.client or not self.client.connected:
            return False
        
        # Add user message to chat
        self.add_message(content, role="user")
        
        # Send to agent
        message = {
            "type": "message",
            "chat_id": self.chat_id,
            "content": content,
        }
        
        # Show thinking indicator
        self._show_thinking()
        
        return await self.client.send(message)
    
    def render(self) -> None:
        """Render the chat component UI."""
        # Message display area
        with ui.scroll_area().classes('w-full h-full').style('height: 400px;') as self._message_container:
            for msg in self.messages:
                self._render_message(msg)
        
        # Thinking indicator
        with ui.row().classes('w-full q-mt-sm').style('min-height: 30px;') as self._thinking_indicator:
            pass
        
        # Input area
        with ui.row().classes('w-full items-center gap-2 q-mt-md'):
            self._input_field = ui.input(
                placeholder='Type a message...',
                on_change=lambda e: None,
            ).classes('flex-grow').props('outlined')
            
            # Handle Enter key
            def on_enter():
                if self._input_field and self._input_field.value:
                    content = self._input_field.value
                    self._input_field.value = ""
                    asyncio.create_task(self.send_message(content))
            
            self._input_field.on('keydown.enter', on_enter)
            
            ui.button(
                icon='send',
                on_click=lambda: (
                    self._input_field and 
                    self._input_field.value and 
                    asyncio.create_task(self.send_message(self._input_field.value)) and
                    setattr(self._input_field, 'value', '')
                )
            ).props('round dense')


def create_chat_component(ws_port: int = 8765, chat_id: str = "default") -> ChatComponent:
    """Create and return a chat component instance.
    
    Args:
        ws_port: WebSocket server port
        chat_id: Chat session identifier
        
    Returns:
        ChatComponent instance
    """
    return ChatComponent(ws_port=ws_port, chat_id=chat_id)
