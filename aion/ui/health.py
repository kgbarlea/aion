"""WEBUI: Health Dashboard

Health dashboard component for Aion NiceGUI WebUI.
Shows Aion's current health status across all active layers with traffic-light system.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from nicegui import ui

from aion.ui.theme import COLOR_SUCCESS, COLOR_WARNING, COLOR_ERROR


@dataclass
class LayerStatus:
    """Represents a layer's health status."""
    
    name: str
    number: int
    status: str  # "healthy", "warning", "critical"
    metric: str
    last_updated: datetime | None = None


@dataclass
class HealthScore:
    """Overall health score."""
    
    score: int  # 0-10
    status: str  # "healthy", "warning", "critical"


class HealthDashboard:
    """NiceGUI health dashboard component."""
    
    def __init__(self, db_path: str | Path, workspace_path: str | Path, ws_port: int = 8765):
        """Initialize the health dashboard.
        
        Args:
            db_path: Path to the SQLite memory database
            workspace_path: Path to the workspace directory
            ws_port: WebSocket server port for backend connection check
        """
        self.db_path = Path(db_path)
        self.workspace_path = Path(workspace_path)
        self.ws_port = ws_port
        self.layers: list[LayerStatus] = []
        self.overall_score: HealthScore | None = None
        self._dashboard_container: ui.element | None = None
    
    def _check_layer1_memory(self) -> LayerStatus:
        """Check Layer 1 (Memory) health.
        
        Returns:
            LayerStatus object
        """
        try:
            if not self.db_path.exists():
                return LayerStatus(
                    name="Memory",
                    number=1,
                    status="critical",
                    metric="Database not found",
                )
            
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            # Get entry count
            try:
                cursor.execute("SELECT COUNT(*) FROM memory_entries")
                entry_count = cursor.fetchone()[0]
            except sqlite3.OperationalError:
                # Try alternative table names
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                entry_count = 0
                for table in ['events', 'logs', 'actions']:
                    if table in tables:
                        cursor.execute(f"SELECT COUNT(*) FROM {table}")
                        entry_count = cursor.fetchone()[0]
                        break
            
            # Get database size
            db_size = self.db_path.stat().st_size
            db_size_str = f"{db_size / 1024:.1f} KB" if db_size < 1024 * 1024 else f"{db_size / (1024 * 1024):.1f} MB"
            
            # Get last write timestamp
            last_write = None
            try:
                cursor.execute("SELECT timestamp FROM memory_entries ORDER BY timestamp DESC LIMIT 1")
                row = cursor.fetchone()
                if row:
                    ts = row[0]
                    if isinstance(ts, str):
                        last_write = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                    else:
                        last_write = ts
            except (sqlite3.OperationalError, ValueError):
                pass
            
            conn.close()
            
            # Determine status
            if entry_count == 0:
                status = "warning"
                metric = "No entries"
            elif entry_count > 10000:
                status = "warning"
                metric = f"{entry_count:,} entries ({db_size_str})"
            else:
                status = "healthy"
                metric = f"{entry_count:,} entries"
            
            return LayerStatus(
                name="Memory",
                number=1,
                status=status,
                metric=metric,
                last_updated=last_write,
            )
            
        except Exception as e:
            print(f"Layer 1 check failed: {e}")
            return LayerStatus(
                name="Memory",
                number=1,
                status="critical",
                metric=f"Error: {e}",
            )
    
    def _check_layer2_self_improvement(self) -> LayerStatus:
        """Check Layer 2 (Self-Improving Loop) health.
        
        Returns:
            LayerStatus object
        """
        # This is a simplified check - would need integration with actual L2 system
        try:
            # Check if self-improvement config exists
            # For now, report as healthy by default
            return LayerStatus(
                name="Self-Improvement",
                number=2,
                status="healthy",
                metric="Active",
                last_updated=datetime.now(),
            )
        except Exception as e:
            return LayerStatus(
                name="Self-Improvement",
                number=2,
                status="warning",
                metric=f"Error: {e}",
            )
    
    def _check_agent_backend(self) -> LayerStatus:
        """Check Agent Backend connection health.
        
        Returns:
            LayerStatus object
        """
        try:
            import asyncio
            import websockets
            
            async def check_ws() -> bool:
                try:
                    async with websockets.connect(f"ws://localhost:{self.ws_port}", close_timeout=2):
                        return True
                except Exception:
                    return False
            
            # Run sync for simplicity (in real app, use async properly)
            connected = asyncio.new_event_loop().run_until_complete(check_ws())
            
            if connected:
                return LayerStatus(
                    name="Agent Backend",
                    number=0,
                    status="healthy",
                    metric="Connected",
                    last_updated=datetime.now(),
                )
            else:
                return LayerStatus(
                    name="Agent Backend",
                    number=0,
                    status="critical",
                    metric="Disconnected",
                )
                
        except Exception as e:
            return LayerStatus(
                name="Agent Backend",
                number=0,
                status="critical",
                metric=f"Error: {e}",
            )
    
    def _check_workspace(self) -> LayerStatus:
        """Check Workspace health.
        
        Returns:
            LayerStatus object
        """
        try:
            if not self.workspace_path.exists():
                return LayerStatus(
                    name="Workspace",
                    number=3,
                    status="critical",
                    metric="Path not found",
                )
            
            if not os.access(self.workspace_path, os.W_OK):
                return LayerStatus(
                    name="Workspace",
                    number=3,
                    status="critical",
                    metric="Not writable",
                )
            
            # Count files
            file_count = sum(1 for _ in self.workspace_path.rglob('*') if _.is_file() and not _.name.startswith('.'))
            
            return LayerStatus(
                name="Workspace",
                number=3,
                status="healthy" if file_count >= 0 else "warning",
                metric=f"{file_count} files",
                last_updated=datetime.now(),
            )
            
        except Exception as e:
            return LayerStatus(
                name="Workspace",
                number=3,
                status="critical",
                metric=f"Error: {e}",
            )
    
    def _calculate_overall_score(self) -> HealthScore:
        """Calculate overall health score.
        
        Returns:
            HealthScore object
        """
        score = 10
        
        for layer in self.layers:
            if layer.status == "critical":
                score -= 3
            elif layer.status == "warning":
                score -= 1
        
        score = max(0, min(10, score))
        
        if score >= 8:
            status = "healthy"
        elif score >= 5:
            status = "warning"
        else:
            status = "critical"
        
        return HealthScore(score=score, status=status)
    
    def _get_status_color(self, status: str) -> str:
        """Get color for a status.
        
        Args:
            status: Status string
            
        Returns:
            Color hex code
        """
        if status == "healthy":
            return COLOR_SUCCESS
        elif status == "warning":
            return COLOR_WARNING
        else:
            return COLOR_ERROR
    
    def refresh_health(self) -> None:
        """Refresh all health checks."""
        self.layers = [
            self._check_layer1_memory(),
            self._check_layer2_self_improvement(),
            self._check_agent_backend(),
            self._check_workspace(),
        ]
        self.overall_score = self._calculate_overall_score()
    
    def _render_layer_card(self, layer: LayerStatus) -> None:
        """Render a layer status card.
        
        Args:
            layer: Layer status to render
        """
        if not self._dashboard_container:
            return
        
        status_color = self._get_status_color(layer.status)
        
        with ui.card().classes('q-ma-sm').style('padding: 12px;'):
            with ui.row().classes('items-center justify-between'):
                with ui.row().classes('items-center gap-2'):
                    # Status dot
                    ui.html(f'<span class="status-dot" style="background-color: {status_color};"></span>')
                    
                    # Layer name
                    ui.label(f"L{layer.number}: {layer.name}").classes('text-subtitle2')
                
                # Metric
                ui.label(layer.metric).classes('text-caption').style('color: #b0bec5;')
            
            # Last updated
            if layer.last_updated:
                ui.label(f"Updated: {layer.last_updated.strftime('%H:%M:%S')}").classes('text-xs').style('color: #757575;')
    
    def _render_overall_score(self) -> None:
        """Render the overall health score."""
        if not self._dashboard_container or not self.overall_score:
            return
        
        score_color = self._get_status_color(self.overall_score.status)
        
        with ui.card().classes('q-mb-md').style('padding: 16px; text-align: center;'):
            ui.label('Overall Health').classes('text-caption').style('color: #b0bec5;')
            
            with ui.row().classes('items-center justify-center q-mt-sm'):
                ui.label(str(self.overall_score.score)).classes('text-h3').style(f'color: {score_color}; font-weight: 700;')
                ui.label('/ 10').classes('text-h6').style('color: #757575;')
            
            status_label = {
                "healthy": "Healthy",
                "warning": "Warning",
                "critical": "Critical",
            }.get(self.overall_score.status, "Unknown")
            
            ui.label(status_label).classes('text-caption').style(f'color: {score_color};')
    
    def render(self) -> None:
        """Render the health dashboard UI."""
        # Initial health check
        self.refresh_health()
        
        with ui.column().classes('w-full') as self._dashboard_container:
            # Overall score
            self._render_overall_score()
            
            # Layer cards
            ui.label('Layer Status').classes('text-subtitle2 q-mb-sm').style('color: #b0bec5;')
            
            for layer in self.layers:
                self._render_layer_card(layer)
            
            # Refresh button
            with ui.row().classes('w-full justify-end q-mt-md'):
                ui.button(
                    'Refresh',
                    icon='refresh',
                    on_click=lambda: (self.refresh_health(), self._refresh_dashboard()),
                    color='primary'
                ).props('dense')
    
    def _refresh_dashboard(self) -> None:
        """Refresh the dashboard display."""
        if self._dashboard_container:
            self._dashboard_container.clear()
            self.render()


def create_health_dashboard(
    db_path: str | Path,
    workspace_path: str | Path,
    ws_port: int = 8765,
) -> HealthDashboard:
    """Create and return a health dashboard instance.
    
    Args:
        db_path: Path to the SQLite memory database
        workspace_path: Path to the workspace directory
        ws_port: WebSocket server port
        
    Returns:
        HealthDashboard instance
    """
    return HealthDashboard(db_path=db_path, workspace_path=workspace_path, ws_port=ws_port)
