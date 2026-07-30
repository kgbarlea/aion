"""WEBUI: Mode Selector

Mode selector component for Aion NiceGUI WebUI.
Lets the user switch between Build Mode and Rescue Mode.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable

from nicegui import ui


@dataclass
class RecentItem:
    """Represents a recent build or rescue item."""
    
    id: str
    title: str
    timestamp: datetime
    status: str  # "completed", "running", "failed"
    details: str | None = None


class ModeSelector:
    """NiceGUI mode selector component."""
    
    def __init__(self, on_mode_change: Callable[[str], None] | None = None):
        """Initialize the mode selector.
        
        Args:
            on_mode_change: Callback function when mode changes (receives "BUILD" or "RESCUE")
        """
        self.current_mode = "BUILD"  # "BUILD" or "RESCUE"
        self.on_mode_change = on_mode_change
        self._mode_container: ui.element | None = None
        self._recent_builds: list[RecentItem] = []
        self._recent_rescues: list[RecentItem] = []
    
    def _toggle_mode(self) -> None:
        """Toggle between BUILD and RESCUE modes."""
        self.current_mode = "RESCUE" if self.current_mode == "BUILD" else "BUILD"
        if self.on_mode_change:
            self.on_mode_change(self.current_mode)
        self._refresh_display()
    
    def _refresh_display(self) -> None:
        """Refresh the mode display."""
        if self._mode_container:
            self._mode_container.clear()
            self.render()
    
    def _render_build_mode(self) -> None:
        """Render Build Mode interface."""
        if not self._mode_container:
            return
        
        with self._mode_container:
            ui.label('Build Mode').classes('text-h5 q-mb-md')
            ui.label('Describe the application you want to build and Aion will create it for you.').classes(
                'text-body2 q-mb-lg'
            ).style('color: #b0bec5;')
            
            # Large text input
            ui.textarea(
                label='What would you like to build?',
                placeholder='Example: Create a Python Flask REST API with SQLite database for managing a todo list...',
            ).classes('w-full').props('outlined rows=6')
            
            # Start button
            ui.button(
                'Start Build',
                icon='play_arrow',
                on_click=lambda: ui.notify('Build initiated...', type='positive'),
                color='primary'
            ).classes('q-mt-md').props('unelevated')
            
            # Recent builds
            ui.separator().classes('q-my-lg')
            ui.label('Recent Builds').classes('text-subtitle2 q-mb-md')
            
            if not self._recent_builds:
                ui.label('No recent builds').classes('text-caption').style('color: #b0bec5;')
            else:
                for build in self._recent_builds[:5]:
                    with ui.card().classes('q-ma-xs').style('padding: 8px;'):
                        with ui.row().classes('items-center justify-between'):
                            ui.label(build.title).classes('text-body2')
                            
                            status_color = {
                                "completed": "#4caf50",
                                "running": "#ff9800",
                                "failed": "#f44336",
                            }.get(build.status, "#757575")
                            
                            ui.html(f'<span style="color: {status_color}; font-size: 0.75rem;">● {build.status.upper()}</span>')
    
    def _render_rescue_mode(self) -> None:
        """Render Rescue Mode interface."""
        if not self._mode_container:
            return
        
        with self._mode_container:
            ui.label('Rescue Mode').classes('text-h5 q-mb-md')
            ui.label('Paste a GitHub URL to analyze and upgrade an existing application.').classes(
                'text-body2 q-mb-lg'
            ).style('color: #b0bec5;')
            
            # URL input
            ui.input(
                label='GitHub Repository URL',
                placeholder='https://github.com/username/repository',
            ).classes('w-full').props('outlined')
            
            # Analyse button
            ui.button(
                'Analyse',
                icon='search',
                on_click=lambda: ui.notify('Analysis started...', type='info'),
                color='secondary'
            ).classes('q-mt-md').props('outline')
            
            # Progress tracker (hidden by default, shown during analysis)
            # This would be toggled visible during actual analysis
            
            # Recent rescues
            ui.separator().classes('q-my-lg')
            ui.label('Recent Rescues').classes('text-subtitle2 q-mb-md')
            
            if not self._recent_rescues:
                ui.label('No recent rescues').classes('text-caption').style('color: #b0bec5;')
            else:
                for rescue in self._recent_rescues[:5]:
                    with ui.card().classes('q-ma-xs').style('padding: 8px;'):
                        with ui.row().classes('items-center justify-between'):
                            ui.label(rescue.title).classes('text-body2')
                            
                            status_color = {
                                "completed": "#4caf50",
                                "running": "#ff9800",
                                "failed": "#f44336",
                            }.get(rescue.status, "#757575")
                            
                            ui.html(f'<span style="color: {status_color}; font-size: 0.75rem;">● {rescue.status.upper()}</span>')
    
    def render(self) -> None:
        """Render the mode-specific content area."""
        if self.current_mode == "BUILD":
            self._render_build_mode()
        else:
            self._render_rescue_mode()


class ModeToggleButton:
    """Mode toggle button for the top bar."""
    
    def __init__(self, on_mode_change: Callable[[str], None] | None = None):
        """Initialize the mode toggle button.
        
        Args:
            on_mode_change: Callback function when mode changes
        """
        self.current_mode = "BUILD"
        self.on_mode_change = on_mode_change
    
    def toggle(self) -> None:
        """Toggle the mode."""
        self.current_mode = "RESCUE" if self.current_mode == "BUILD" else "BUILD"
        if self.on_mode_change:
            self.on_mode_change(self.current_mode)
    
    def render(self) -> ui.button:
        """Render the mode toggle button.
        
        Returns:
            NiceGUI button element
        """
        from aion.ui.theme import COLOR_ACCENT
        
        mode_label = "BUILD MODE" if self.current_mode == "BUILD" else "RESCUE MODE"
        mode_color = COLOR_ACCENT if self.current_mode == "BUILD" else "#ff9800"
        
        btn = ui.button(
            text=mode_label,
            on_click=lambda: (self.toggle(), self._update_button(btn)),
            color='transparent'
        ).style(f'border: 1px solid {mode_color}; color: {mode_color}; border-radius: 4px; cursor: pointer;')
        
        return btn
    
    def _update_button(self, btn: ui.button) -> None:
        """Update button appearance after toggle."""
        from aion.ui.theme import COLOR_ACCENT
        
        mode_label = "BUILD MODE" if self.current_mode == "BUILD" else "RESCUE MODE"
        mode_color = COLOR_ACCENT if self.current_mode == "BUILD" else "#ff9800"
        
        btn.props(f'text={mode_label}')
        btn.style(f'border: 1px solid {mode_color}; color: {mode_color};')


def create_mode_selector(on_mode_change: Callable[[str], None] | None = None) -> ModeSelector:
    """Create and return a mode selector instance.
    
    Args:
        on_mode_change: Callback function when mode changes
        
    Returns:
        ModeSelector instance
    """
    return ModeSelector(on_mode_change=on_mode_change)


def create_mode_toggle_button(on_mode_change: Callable[[str], None] | None = None) -> ModeToggleButton:
    """Create and return a mode toggle button instance.
    
    Args:
        on_mode_change: Callback function when mode changes
        
    Returns:
        ModeToggleButton instance
    """
    return ModeToggleButton(on_mode_change=on_mode_change)
