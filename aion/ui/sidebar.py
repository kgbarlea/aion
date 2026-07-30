"""WEBUI: Sidebar Navigation

Left sidebar navigation component for Aion NiceGUI WebUI.
Provides navigation links to Chat, Memory, Files, Health, and Settings views.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable

from nicegui import ui

if TYPE_CHECKING:
    from collections.abc import Callable


# Navigation item definition
NavItems = list[tuple[str, str, str]]  # (route, label, icon)

DEFAULT_NAV_ITEMS: NavItems = [
    ("chat", "Chat", "chat"),
    ("memory", "Memory", "history"),
    ("files", "Files", "folder"),
    ("health", "Health", "favorite"),
    ("settings", "Settings", "settings"),
]


class SidebarNavigation:
    """NiceGUI sidebar navigation component."""
    
    def __init__(
        self,
        on_navigate: Callable[[str], None] | None = None,
        nav_items: NavItems | None = None,
    ):
        """Initialize the sidebar navigation.
        
        Args:
            on_navigate: Callback function when navigation item is clicked (receives route)
            nav_items: List of navigation items (route, label, icon). Uses defaults if None.
        """
        self.on_navigate = on_navigate
        self.nav_items = nav_items or DEFAULT_NAV_ITEMS
        self.current_route = "chat"
        self._sidebar_container: ui.element | None = None
    
    def _handle_navigation(self, route: str) -> None:
        """Handle navigation item click.
        
        Args:
            route: The route to navigate to
        """
        self.current_route = route
        if self.on_navigate:
            self.on_navigate(route)
    
    def render(self, drawer: ui.left_drawer | ui.right_drawer | None = None) -> None:
        """Render the sidebar navigation.
        
        Args:
            drawer: Optional drawer container to render into. If None, creates new left_drawer.
        """
        target = drawer if drawer else ui.left_drawer(top_corner=True, bottom_corner=True).classes('bg-grey-10').style('width: 250px;')
        
        with target:
            self._sidebar_container = ui.column().classes('w-full h-full q-pa-md')
            
            with self._sidebar_container:
                # Header
                ui.label('Navigation').classes('text-subtitle2 q-mb-md').style('color: #b0bec5;')
                
                # Navigation items
                for route, label, icon in self.nav_items:
                    is_active = route == self.current_route
                    
                    with ui.item().classes(
                        'cursor-pointer ' + 
                        ('bg-grey-8 ' if is_active else 'hover:bg-grey-9 ') +
                        'rounded-borders'
                    ).on('click', lambda r=route: self._handle_navigation(r)):
                        with ui.item_section().classes('q-pr-md'):
                            ui.icon(icon).classes(
                                'text-accent' if is_active else ''
                            ).style(
                                f'color: {"#4fc3f7" if is_active else "#b0bec5"};'
                            )
                        with ui.item_section():
                            ui.label(label).style(
                                f'color: {"#ffffff" if is_active else "#ffffff"}; font-weight: {"500" if is_active else "400"};'
                            )
                
                # Spacer to push footer to bottom
                ui.element('div').classes('flex-grow')
                
                # Footer info
                ui.separator()
                with ui.row().classes('items-center gap-2 q-mt-md'):
                    ui.icon('bolt').style('color: #4fc3f7;')
                    with ui.column().classes('gap-0'):
                        ui.label('Aion Agent').classes('text-caption').style('color: #b0bec5;')
                        ui.label('v0.1.0').classes('text-xs').style('color: #757575;')


def create_sidebar(
    on_navigate: Callable[[str], None] | None = None,
    nav_items: NavItems | None = None,
) -> SidebarNavigation:
    """Create and return a sidebar navigation instance.
    
    Args:
        on_navigate: Callback function when navigation item is clicked
        nav_items: List of navigation items
        
    Returns:
        SidebarNavigation instance
    """
    return SidebarNavigation(on_navigate=on_navigate, nav_items=nav_items)
