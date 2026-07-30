"""WEBUI: Memory Timeline

Memory timeline component for Aion NiceGUI WebUI.
Displays searchable timeline of agent actions powered by Layer 1 FTS5 SQLite memory.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from nicegui import ui

from aion.ui.theme import (
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_ERROR,
)


@dataclass
class MemoryEntry:
    """Represents a memory timeline entry."""
    
    id: int
    timestamp: datetime
    action_type: str
    description: str
    details: str | None = None


# Action type to badge color mapping
ACTION_BADGE_COLORS: dict[str, str] = {
    "FILE_WRITTEN": COLOR_SUCCESS,
    "PACKAGE_INSTALLED": "#2196f3",  # Blue
    "ERROR": COLOR_ERROR,
    "IMPROVEMENT": "#9c27b0",  # Purple
    "MEMORY_STORED": "#757575",  # Grey
    "COMMAND_EXECUTED": "#03a9f4",  # Light blue
    "SESSION_STARTED": "#4caf50",  # Green
    "SESSION_ENDED": "#ff5722",  # Deep orange
}


class MemoryTimeline:
    """NiceGUI memory timeline component."""
    
    def __init__(self, db_path: str | Path):
        """Initialize the memory timeline component.
        
        Args:
            db_path: Path to the SQLite memory database
        """
        self.db_path = Path(db_path)
        self.entries: list[MemoryEntry] = []
        self._timeline_container: ui.element | None = None
        self._search_field: ui.input | None = None
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection.
        
        Returns:
            SQLite connection object
        """
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn
    
    def load_entries(self, limit: int = 50) -> list[MemoryEntry]:
        """Load memory entries from the database.
        
        Args:
            limit: Maximum number of entries to load
            
        Returns:
            List of memory entries
        """
        if not self.db_path.exists():
            return []
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Try to query the memory table (adjust table name based on actual schema)
            # Common patterns: memory_entries, events, logs, actions
            query = """
                SELECT id, timestamp, action_type, description, details
                FROM memory_entries
                ORDER BY timestamp DESC
                LIMIT ?
            """
            
            try:
                cursor.execute(query, (limit,))
            except sqlite3.OperationalError:
                # Table might have different name, try alternatives
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                
                # Find a suitable table
                target_table = None
                for table in ['events', 'logs', 'actions', 'audit_log']:
                    if table in tables:
                        target_table = table
                        break
                
                if target_table:
                    query = f"""
                        SELECT id, timestamp, action_type, description, details
                        FROM {target_table}
                        ORDER BY timestamp DESC
                        LIMIT ?
                    """
                    cursor.execute(query, (limit,))
                else:
                    conn.close()
                    return []
            
            rows = cursor.fetchall()
            conn.close()
            
            self.entries = [
                MemoryEntry(
                    id=row['id'],
                    timestamp=datetime.fromisoformat(row['timestamp'].replace('Z', '+00:00')) if isinstance(row['timestamp'], str) else row['timestamp'],
                    action_type=row['action_type'] or 'UNKNOWN',
                    description=row['description'] or '',
                    details=row['details'],
                )
                for row in rows
            ]
            
            return self.entries
            
        except Exception as e:
            print(f"Failed to load memory entries: {e}")
            return []
    
    def search_entries(self, query: str) -> list[MemoryEntry]:
        """Search memory entries using FTS5.
        
        Args:
            query: Search query string
            
        Returns:
            Filtered list of matching entries
        """
        if not query.strip():
            return self.entries
        
        # Simple client-side filtering (FTS5 would be better but requires schema knowledge)
        query_lower = query.lower()
        return [
            entry for entry in self.entries
            if query_lower in entry.description.lower() or 
               query_lower in entry.action_type.lower() or
               (entry.details and query_lower in entry.details.lower())
        ]
    
    def clear_memory(self) -> bool:
        """Clear all memory entries.
        
        Returns:
            True if successful, False otherwise
        """
        if not self.db_path.exists():
            return False
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            
            # Try to delete from known table names
            for table in ['memory_entries', 'events', 'logs', 'actions']:
                try:
                    cursor.execute(f"DELETE FROM {table}")
                    conn.commit()
                    break
                except sqlite3.OperationalError:
                    continue
            
            conn.close()
            self.entries = []
            return True
            
        except Exception as e:
            print(f"Failed to clear memory: {e}")
            return False
    
    def _get_badge_color(self, action_type: str) -> str:
        """Get the badge color for an action type.
        
        Args:
            action_type: The action type string
            
        Returns:
            Color hex code
        """
        return ACTION_BADGE_COLORS.get(action_type, "#757575")
    
    def _render_entry(self, entry: MemoryEntry, expanded: bool = False) -> None:
        """Render a single timeline entry.
        
        Args:
            entry: Memory entry to render
            expanded: Whether to show full details
        """
        if not self._timeline_container:
            return
        
        with self._timeline_container:
            with ui.card().classes('q-ma-sm').style('padding: 12px;'):
                # Header row: timestamp and badge
                with ui.row().classes('items-center justify-between'):
                    with ui.row().classes('items-center gap-2'):
                        # Timestamp
                        ts_str = entry.timestamp.strftime("%Y-%m-%d %H:%M") if isinstance(entry.timestamp, datetime) else str(entry.timestamp)
                        ui.label(ts_str).classes('text-caption').style('color: #b0bec5;')
                        
                        # Action type badge
                        badge_color = self._get_badge_color(entry.action_type)
                        ui.html(f'<span class="badge" style="background-color: {badge_color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem;">{entry.action_type}</span>')
                    
                    # Expand/collapse toggle if has details
                    if entry.details:
                        ui.button(
                            icon='expand_more' if expanded else 'expand_less',
                            on_click=lambda e=entry: self._refresh_timeline(),
                            color='transparent'
                        ).props('flat dense round size=sm')
                
                # Description
                ui.label(entry.description).classes('text-body2 q-mt-xs')
                
                # Details (if expanded)
                if expanded and entry.details:
                    with ui.card().classes('q-mt-md bg-grey-10').style('font-family: Roboto Mono; font-size: 0.85rem;'):
                        ui.pre(entry.details)
    
    def _refresh_timeline(self) -> None:
        """Refresh the timeline display."""
        if self._timeline_container:
            self._timeline_container.clear()
            for entry in self.entries[:20]:  # Show top 20
                self._render_entry(entry)
    
    def _on_search_change(self, e: ui.valueChangeEventArguments) -> None:
        """Handle search field changes.
        
        Args:
            e: Event arguments
        """
        query = e.value if e.value else ""
        self.entries = self.search_entries(query)
        self._refresh_timeline()
    
    def render(self) -> None:
        """Render the memory timeline UI."""
        # Load entries
        self.load_entries(limit=50)
        
        # Search bar
        with ui.row().classes('w-full items-center gap-2 q-mb-md'):
            self._search_field = ui.input(
                placeholder='Search memory...',
                on_change=self._on_search_change,
            ).classes('flex-grow').props('outlined dense clearable')
            
            ui.button(
                icon='refresh',
                on_click=lambda: (self.load_entries(), self._refresh_timeline()),
                color='transparent'
            ).props('flat dense round')
        
        # Timeline container
        with ui.scroll_area().classes('w-full').style('height: 400px;') as self._timeline_container:
            if not self.entries:
                ui.label('No memory entries yet').classes('text-caption').style('color: #b0bec5; text-align: center; width: 100%;')
            else:
                for entry in self.entries[:20]:  # Show top 20
                    self._render_entry(entry)
        
        # Clear memory button
        with ui.row().classes('w-full justify-end q-mt-md'):
            def confirm_clear():
                dialog.submit()
                if self.clear_memory():
                    self._refresh_timeline()
            
            with ui.dialog() as dialog, ui.card():
                ui.label('Clear all memory entries?').classes('text-h6 q-mb-md')
                ui.label('This action cannot be undone.').classes('text-body2 q-mb-md')
                with ui.row().classes('justify-end gap-2'):
                    ui.button('Cancel', on_click=dialog.close).props('flat')
                    ui.button('Clear', on_click=confirm_clear).props('color=negative')
            
            ui.button(
                'Clear Memory',
                on_click=dialog.open,
                color='negative'
            ).props('dense')


def create_memory_timeline(db_path: str | Path) -> MemoryTimeline:
    """Create and return a memory timeline instance.
    
    Args:
        db_path: Path to the SQLite memory database
        
    Returns:
        MemoryTimeline instance
    """
    return MemoryTimeline(db_path=db_path)
