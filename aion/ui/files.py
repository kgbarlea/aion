"""WEBUI: File Output Panel

File output panel component for Aion NiceGUI WebUI.
Displays files written by the agent to WORKSPACE_PATH with preview and download.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from nicegui import ui


@dataclass
class FileInfo:
    """Represents file information."""
    
    path: Path
    name: str
    extension: str
    size: int
    modified: datetime
    icon: str


# File type to icon mapping
FILE_ICONS: dict[str, str] = {
    ".xlsx": "📊",
    ".xls": "📊",
    ".py": "🐍",
    ".md": "📝",
    ".json": "📋",
    ".txt": "📄",
    ".csv": "📊",
    ".html": "🌐",
    ".css": "🎨",
    ".js": "📜",
    ".ts": "📜",
    ".xml": "📋",
    ".yaml": "⚙️",
    ".yml": "⚙️",
    ".sh": "🔧",
    ".bash": "🔧",
    ".log": "📋",
    ".pdf": "📕",
    ".doc": "📘",
    ".docx": "📘",
}

# Text file extensions that can be previewed inline
TEXT_EXTENSIONS = {".txt", ".py", ".md", ".json", ".js", ".ts", ".html", ".css", ".xml", ".yaml", ".yml", ".sh", ".log", ".csv", ".ini", ".toml", ".cfg", ".conf"}


class FileOutputPanel:
    """NiceGUI file output panel component."""
    
    def __init__(self, workspace_path: str | Path):
        """Initialize the file output panel.
        
        Args:
            workspace_path: Path to the workspace directory
        """
        self.workspace_path = Path(workspace_path)
        self.files: list[FileInfo] = []
        self._file_list_container: ui.element | None = None
        self._preview_container: ui.element | None = None
        self._selected_file: FileInfo | None = None
    
    def _get_file_icon(self, extension: str) -> str:
        """Get the icon for a file type.
        
        Args:
            extension: File extension (lowercase with dot)
            
        Returns:
            Icon emoji or text
        """
        return FILE_ICONS.get(extension.lower(), "📁")
    
    def _format_size(self, size: int) -> str:
        """Format file size in human-readable form.
        
        Args:
            size: Size in bytes
            
        Returns:
            Formatted size string
        """
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size / 1024:.1f} KB"
        elif size < 1024 * 1024 * 1024:
            return f"{size / (1024 * 1024):.1f} MB"
        else:
            return f"{size / (1024 * 1024 * 1024):.1f} GB"
    
    def scan_files(self) -> list[FileInfo]:
        """Scan workspace for files.
        
        Returns:
            List of file info objects, sorted by modification time (newest first)
        """
        if not self.workspace_path.exists():
            return []
        
        self.files = []
        
        try:
            # Walk through workspace directory
            for root, dirs, files in os.walk(self.workspace_path):
                # Skip hidden directories
                dirs[:] = [d for d in dirs if not d.startswith('.')]
                
                for filename in files:
                    if filename.startswith('.'):
                        continue
                    
                    filepath = Path(root) / filename
                    try:
                        stat = filepath.stat()
                        ext = filepath.suffix.lower()
                        
                        self.files.append(FileInfo(
                            path=filepath,
                            name=filename,
                            extension=ext,
                            size=stat.st_size,
                            modified=datetime.fromtimestamp(stat.st_mtime),
                            icon=self._get_file_icon(ext),
                        ))
                    except (OSError, IOError):
                        continue
            
            # Sort by modification time (newest first)
            self.files.sort(key=lambda f: f.modified, reverse=True)
            
        except Exception as e:
            print(f"Failed to scan workspace: {e}")
        
        return self.files
    
    def _read_file_content(self, filepath: Path, max_chars: int = 50000) -> str | None:
        """Read file content for preview.
        
        Args:
            filepath: Path to the file
            max_chars: Maximum characters to read
            
        Returns:
            File content string or None if cannot read
        """
        try:
            # Check file size first
            if filepath.stat().st_size > max_chars:
                return None
            
            # Try to read as text
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read(max_chars)
        except (UnicodeDecodeError, IOError):
            return None
    
    def _get_excel_info(self, filepath: Path) -> str | None:
        """Get row/column count for Excel files.
        
        Args:
            filepath: Path to the Excel file
            
        Returns:
            Info string or None if cannot read
        """
        try:
            import openpyxl
            
            wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
            sheet = wb.active
            rows = sheet.max_row or 0
            cols = sheet.max_column or 0
            wb.close()
            
            return f"Rows: {rows}, Columns: {cols}"
        except ImportError:
            return "Install openpyxl for Excel preview"
        except Exception as e:
            return f"Error reading Excel: {e}"
    
    def _show_preview(self, file_info: FileInfo) -> None:
        """Show file preview.
        
        Args:
            file_info: File to preview
        """
        self._selected_file = file_info
        
        if not self._preview_container:
            return
        
        self._preview_container.clear()
        
        with self._preview_container:
            ui.label(file_info.name).classes('text-h6 q-mb-md')
            
            # File info
            with ui.row().classes('items-center gap-4 q-mb-md'):
                ui.label(f"{file_info.icon} {file_info.extension.upper() or 'FILE'}").classes('text-body2')
                ui.label(self._format_size(file_info.size)).classes('text-body2').style('color: #b0bec5;')
                ui.label(file_info.modified.strftime("%Y-%m-%d %H:%M")).classes('text-body2').style('color: #b0bec5;')
            
            # Download button
            ui.button(
                'Download',
                icon='download',
                on_click=lambda: ui.download(file_info.path),
                color='primary'
            ).classes('q-mb-md')
            
            # Preview content
            if file_info.extension.lower() in TEXT_EXTENSIONS:
                content = self._read_file_content(file_info.path)
                if content:
                    ui.label('Preview:').classes('text-subtitle2 q-mt-md')
                    with ui.card().classes('w-full').style('font-family: Roboto Mono; font-size: 0.85rem; max-height: 300px; overflow: auto;'):
                        ui.pre(content[:10000])  # Limit preview length
                else:
                    ui.label('File too large to preview').classes('text-caption').style('color: #b0bec5;')
            
            elif file_info.extension.lower() in {".xlsx", ".xls"}:
                excel_info = self._get_excel_info(file_info.path)
                if excel_info:
                    ui.label(excel_info).classes('text-body2')
            else:
                ui.label('Preview not available for this file type').classes('text-caption').style('color: #b0bec5;')
    
    def _open_workspace_folder(self) -> None:
        """Open workspace folder in file explorer."""
        try:
            if os.name == 'nt':  # Windows
                os.startfile(str(self.workspace_path))
            elif os.name == 'posix':  # macOS/Linux
                subprocess.run(['xdg-open' if os.uname().sysname == 'Linux' else 'open', str(self.workspace_path)], check=False)
        except Exception as e:
            print(f"Failed to open workspace folder: {e}")
            ui.notify(f"Workspace path: {self.workspace_path}", type='info')
    
    def _render_file_list(self) -> None:
        """Render the file list."""
        if not self._file_list_container:
            return
        
        self._file_list_container.clear()
        
        if not self.files:
            with self._file_list_container:
                ui.label('No files yet').classes('text-caption').style('color: #b0bec5; text-align: center; width: 100%;')
            return
        
        with self._file_list_container:
            for file_info in self.files[:50]:  # Limit to 50 files
                with ui.card().classes('q-ma-xs cursor-pointer hover:bg-grey-9').style('padding: 8px;'):
                    with ui.row().classes('items-center justify-between'):
                        with ui.row().classes('items-center gap-2'):
                            ui.label(file_info.icon).classes('text-body2')
                            with ui.column().classes('gap-0'):
                                ui.label(file_info.name).classes('text-body2')
                                ui.label(f"{self._format_size(file_info.size)} • {file_info.modified.strftime('%m-%d %H:%M')}").classes('text-xs').style('color: #b0bec5;')
                        
                        # Click to preview
                        ui.button(
                            icon='visibility',
                            on_click=lambda f=file_info: self._show_preview(f),
                            color='transparent'
                        ).props('flat dense round size=sm')
    
    def _refresh_file_list(self) -> None:
        """Refresh the file list."""
        self.scan_files()
        self._render_file_list()
    
    def render(self) -> None:
        """Render the file output panel UI."""
        # Initial scan
        self.scan_files()
        
        # Header with actions
        with ui.row().classes('w-full items-center justify-between q-mb-md'):
            ui.label('Files').classes('text-subtitle2')
            
            with ui.row().classes('items-center gap-1'):
                ui.button(
                    icon='folder_open',
                    on_click=self._open_workspace_folder,
                    color='transparent'
                ).props('flat dense round').tooltip('Open Workspace Folder')
                
                ui.button(
                    icon='refresh',
                    on_click=self._refresh_file_list,
                    color='transparent'
                ).props('flat dense round').tooltip('Refresh')
        
        # Two-column layout: file list and preview
        with ui.row().classes('w-full gap-4'):
            # File list
            with ui.column().classes('col-7'):
                with ui.scroll_area().classes('w-full').style('height: 350px; border: 1px solid rgba(79, 195, 247, 0.1); border-radius: 4px;') as self._file_list_container:
                    self._render_file_list()
            
            # Preview panel
            with ui.column().classes('col-5'):
                with ui.card().classes('w-full').style('height: 350px; overflow: auto;') as self._preview_container:
                    ui.label('Select a file to preview').classes('text-caption').style('color: #b0bec5; text-align: center; margin-top: 50px;')


def create_file_output_panel(workspace_path: str | Path) -> FileOutputPanel:
    """Create and return a file output panel instance.
    
    Args:
        workspace_path: Path to the workspace directory
        
    Returns:
        FileOutputPanel instance
    """
    return FileOutputPanel(workspace_path=workspace_path)
