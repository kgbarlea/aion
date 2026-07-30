"""WEBUI: Application Shell

Main NiceGUI application entry point for Aion.
Sets up the three-panel layout (sidebar, main, right panel) with Aion branding.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING

from nicegui import ui

from aion.config.loader import load_config
from aion.ui.theme import COLOR_ACCENT, apply_dark_theme, inject_theme

if TYPE_CHECKING:
    from aion.config.schema import AppConfig

# Global app state
_app_config: AppConfig | None = None
_connection_status: str = "disconnected"  # "connected", "disconnected", "error"
_current_mode: str = "BUILD"  # "BUILD" or "RESCUE"
_right_panel_expanded: bool = True


def get_config() -> AppConfig:
    """Load and return the application configuration."""
    global _app_config
    if _app_config is None:
        _app_config = load_config()
    return _app_config


def update_connection_status(status: str) -> None:
    """Update the WebSocket connection status indicator.
    
    Args:
        status: One of "connected", "disconnected", or "error"
    """
    global _connection_status
    _connection_status = status


def toggle_mode() -> None:
    """Toggle between BUILD and RESCUE modes."""
    global _current_mode
    _current_mode = "RESCUE" if _current_mode == "BUILD" else "BUILD"


def toggle_right_panel() -> None:
    """Toggle the right panel visibility."""
    global _right_panel_expanded
    _right_panel_expanded = not _right_panel_expanded


async def check_backend_connection() -> bool:
    """Check if the agent backend WebSocket is reachable.
    
    Returns:
        True if connected, False otherwise
    """
    try:
        import websockets
        
        config = get_config()
        ws_port = config.channels.get("websocket", {}).get("port", 8765)
        ws_url = f"ws://localhost:{ws_port}"
        
        async with websockets.connect(ws_url, close_timeout=1):
            return True
    except Exception:
        return False


def create_top_bar() -> None:
    """Create the top navigation bar with logo, mode, and connection status."""
    with ui.header().classes('top-bar q-pa-sm row items-center justify-between').style('height: 50px;'):
        # Left section: Logo and mode
        with ui.row().classes('items-center gap-4'):
            # Aion logo
            ui.html(f'<span style="color: {COLOR_ACCENT}; font-weight: 700; font-size: 1.2rem;">⚡ AION</span>')
            
            # Mode selector badge
            mode_label = "BUILD MODE" if _current_mode == "BUILD" else "RESCUE MODE"
            mode_color = COLOR_ACCENT if _current_mode == "BUILD" else "#ff9800"
            
            with ui.button(
                text=mode_label,
                on_click=lambda: (toggle_mode(), refresh_top_bar()),
                color='transparent'
            ).style(f'border: 1px solid {mode_color}; color: {mode_color}; border-radius: 4px;'):
                pass
            
            # Connection status
            status_color = "status-connected" if _connection_status == "connected" else "status-disconnected"
            with ui.row().classes('items-center gap-2'):
                ui.html(f'<span class="status-dot {status_color}"></span>')
                status_text = "Connected" if _connection_status == "connected" else "Disconnected"
                ui.label(status_text).classes('text-caption').style(f'color: {status_color};')
        
        # Right section: Version and controls
        with ui.row().classes('items-center gap-2'):
            ui.label('v0.1.0').classes('text-caption').style('color: #b0bec5;')
            
            # Right panel toggle
            ui.button(
                icon='menu_open' if _right_panel_expanded else 'menu',
                on_click=lambda: (toggle_right_panel(), refresh_layout()),
                color='transparent'
            ).props('flat dense round').style('color: #ffffff;')


def create_sidebar(left_drawer) -> None:
    """Create the left sidebar navigation.
    
    Args:
        left_drawer: The NiceGUI left drawer container
    """
    with left_drawer:
        ui.label('Navigation').classes('text-subtitle2 q-mb-md').style('color: #b0bec5; padding: 0 16px;')
        
        # Navigation links
        nav_items = [
            ('chat', 'Chat', 'chat'),
            ('memory', 'Memory', 'history'),
            ('files', 'Files', 'folder'),
            ('health', 'Health', 'favorite'),
            ('settings', 'Settings', 'settings'),
        ]
        
        for route, label, icon in nav_items:
            with ui.item().classes('cursor-pointer hover:bg-grey-9').on('click', lambda r=route: navigate_to(r)):
                with ui.item_section().classes('q-pr-md'):
                    ui.icon(icon).classes('text-accent')
                with ui.item_section():
                    ui.label(label).style('color: #ffffff;')
        
        # Spacer
        ui.element('div').classes('flex-grow')
        
        # Footer info
        ui.separator()
        ui.label('Aion Agent').classes('text-caption q-mt-md').style('color: #b0bec5; padding: 0 16px;')


def create_right_panel(right_drawer) -> None:
    """Create the right panel with file output and health dashboard.
    
    Args:
        right_drawer: The NiceGUI right drawer container
    """
    with right_drawer.classes('right-panel').style(f'width: {300 if _right_panel_expanded else 0}px; overflow: hidden;'):
        if _right_panel_expanded:
            ui.label('Files & Health').classes('text-subtitle2 q-mb-md').style('color: #b0bec5; padding: 16px;')
            
            # File Output Panel placeholder
            with ui.card().classes('q-mx-md'):
                ui.label('File Output').classes('text-subtitle2')
                ui.label('No files yet').classes('text-caption').style('color: #b0bec5;')
            
            # Health Dashboard placeholder
            with ui.card().classes('q-mx-md q-mt-md'):
                ui.label('Health').classes('text-subtitle2')
                ui.label('Loading...').classes('text-caption').style('color: #b0bec5;')


def create_main_content() -> None:
    """Create the main content area."""
    with ui.column().classes('w-full h-full q-pa-md'):
        if _current_mode == "BUILD":
            ui.label('Build Mode').classes('text-h6 q-mb-md')
            ui.input(
                placeholder='Describe the app you want to build...',
                type='textarea'
            ).classes('w-full').props('outlined rows=4')
            ui.button('Start Build', on_click=lambda: None).classes('q-mt-md')
        else:
            ui.label('Rescue Mode').classes('text-h6 q-mb-md')
            ui.input(
                placeholder='Paste the GitHub URL of the app to upgrade',
                type='text'
            ).classes('w-full').props('outlined')
            ui.button('Analyse', on_click=lambda: None).classes('q-mt-md')


def navigate_to(route: str) -> None:
    """Navigate to a different view.
    
    Args:
        route: The route name ('chat', 'memory', 'files', 'health', 'settings')
    """
    # For now, just log the navigation
    print(f"Navigating to: {route}")
    # TODO: Implement actual routing when components are ready


def refresh_top_bar() -> None:
    """Refresh the top bar to reflect mode changes."""
    ui.run_javascript('location.reload()')


def refresh_layout() -> None:
    """Refresh the layout to reflect panel changes."""
    ui.run_javascript('location.reload()')


async def periodic_connection_check() -> None:
    """Periodically check backend connection status."""
    while True:
        await asyncio.sleep(30)
        is_connected = await check_backend_connection()
        update_connection_status("connected" if is_connected else "disconnected")


def create_app() -> None:
    """Create and configure the NiceGUI application."""
    # Apply theme
    apply_dark_theme()
    inject_theme()
    
    # Get configuration
    config = get_config()
    
    # Create layout with drawers
    with ui.left_drawer(top_corner=True, bottom_corner=True).classes('bg-grey-10').style(f'width: 250px;') as left_drawer:
        create_sidebar(left_drawer)
    
    with ui.right_drawer(top_corner=True, bottom_corner=True).classes('bg-grey-10').style(f'width: 300px;') as right_drawer:
        create_right_panel(right_drawer)
    
    with ui.column().classes('w-full'):
        # Top bar
        create_top_bar()
        
        # Main content
        with ui.element('main').classes('w-full').style('flex: 1; overflow: auto;'):
            create_main_content()
    
    # Start periodic connection check
    ui.timer(30, lambda: asyncio.create_task(periodic_connection_check()))


def run_webui(host: str | None = None, port: int | None = None) -> None:
    """Run the NiceGUI WebUI server.
    
    Args:
        host: Host to bind to (default from config WEBUI_HOST)
        port: Port to bind to (default from config WEBUI_PORT)
    """
    config = get_config()
    
    webui_host = host or config.channels.get("webui", {}).get("host", "0.0.0.0")
    webui_port = port or config.channels.get("webui", {}).get("port", 7860)
    
    # Create the app
    create_app()
    
    # Run the server
    ui.run(
        host=webui_host,
        port=webui_port,
        title="Aion",
        favicon=None,
        reload=False,
    )


if __name__ in {"__main__", "__mp_main__"}:
    run_webui()
