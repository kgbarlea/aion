"""
Aion Code Intelligence Engine (ACIE) - Database Storage Layer.

This module provides SQLite-based persistent storage for the ACIE engine.
It supports two modes:
1. Local Deep Analysis: Indexes local .py files to help LLMs understand the codebase.
2. Web UI / Vibe Coding: Indexes specific code snippets from URLs to prevent LLMs from reading massive files.

It utilizes FTS5 for efficient full-text search on code documentation.
"""

import sqlite3
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
from urllib.parse import urlparse
import sqlite3 as sqlite_module
from sqlite3 import Error
import urllib.request

# Type aliases for clarity
FileRecord = Dict[str, Any]
FunctionRecord = Dict[str, Any]
ClassRecord = Dict[str, Any]
ImportRecord = Dict[str, Any]
CallRecord = Dict[str, Any]

# Constants
DEFAULT_DB_FILE = "acie_database.db"
WEB_UI_DB_FILE = ":memory:"  # Use in-memory DB for web UI to ensure no persistence
TABLES = ["files", "functions", "classes", "imports", "calls"]


class ACIEStore:
    """
    Manages the SQLite database for ACIE.

    Handles schema initialization, data insertion, and full-text search
    using FTS5 virtual tables.
    """

    def __init__(
        self, db_path: Optional[Union[Path, str]] = None, web_ui_mode: bool = False
    ):
        """
        Initialize the ACIEStore.

        Args:
            db_path: Path to the SQLite database file.
                     For web UI, you might pass None (uses default) or a temporary path.
                     For local analysis, pass the path to a directory or specific files.
            web_ui_mode: If True, uses an in-memory database to ensure isolation.
        """
        if web_ui_mode:
            self.db_path = Path(WEB_UI_DB_FILE)
        elif db_path:
            self.db_path = Path(db_path)
        else:
            self.db_path = Path(DEFAULT_DB_FILE)

        self.conn: Optional[sqlite_module.Connection] = None
        self.is_web_ui_mode = web_ui_mode
        self._ensure_connection()

        # Create tables on initialization if they don't exist
        # In web_ui_mode, we initialize a minimal schema ready for ingestion
        self._init_schema()

    def _ensure_connection(self) -> None:
        """Establish a connection to the SQLite database."""
        try:
            self.conn = sqlite_module.connect(str(self.db_path))
            self.conn.row_factory = sqlite_module.Row  # Enable dictionary-like access
            # For web UI mode, we might want to keep the connection open but short-lived
            if self.is_web_ui_mode:
                # Optional: Auto-close after use if not managed by context manager properly
                # But usually context manager handles this.
                pass
        except sqlite_module.Error as e:
            raise RuntimeError(f"Failed to open database at {self.db_path}: {e}")

    def _close_connection(self) -> None:
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None

    def _ensure_connection_context(self):
        """Context manager to ensure connection is open."""
        if not self.conn:
            self._ensure_connection()

    def _init_schema(self) -> None:
        """
        Initialize the database schema with required tables.
        """
        cursor = self.conn.cursor()

        # 1. Files Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS files (
                path TEXT PRIMARY KEY,
                size INTEGER,
                modified REAL,
                lines INTEGER
            )
        """)

        # 2. Functions Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS functions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                file TEXT NOT NULL,
                line INTEGER,
                args TEXT,
                complexity INTEGER,
                docstring TEXT
            )
        """)

        # Create FTS5 Virtual Table for functions (searchable on docstring)
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS functions_fts USING fts5(
                docstring, content='functions', content_rowid=id
            )
        """)
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS functions_fts_insert AFTER INSERT ON functions BEGIN
                INSERT INTO functions_fts(rowid, docstring) VALUES (new.id, new.docstring);
            END
        """)
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS functions_fts_delete AFTER DELETE ON functions BEGIN
                UPDATE functions_fts SET docstring='' WHERE rowid = old.id;
            END
        """)
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS functions_fts_update AFTER UPDATE ON functions BEGIN
                UPDATE functions_fts SET docstring=new.docstring WHERE rowid = new.id;
            END
        """)

        # 3. Classes Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS classes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                file TEXT NOT NULL,
                line INTEGER,
                bases TEXT,
                methods TEXT
            )
        """)

        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS classes_fts USING fts5(
                name, content='classes', content_rowid=id
            )
        """)
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS classes_fts_insert AFTER INSERT ON classes BEGIN
                INSERT INTO classes_fts(rowid, name) VALUES (new.id, new.name);
            END
        """)
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS classes_fts_delete AFTER DELETE ON classes BEGIN
                UPDATE classes_fts SET name='' WHERE rowid = old.id;
            END
        """)
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS classes_fts_update AFTER UPDATE ON classes BEGIN
                UPDATE classes_fts SET name=new.name WHERE rowid = new.id;
            END
        """)

        # 4. Imports Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS imports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                module TEXT NOT NULL,
                symbol TEXT
            )
        """)

        # 5. Calls Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                caller TEXT NOT NULL,
                callee TEXT NOT NULL,
                line INTEGER
            )
        """)

        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS imports_fts USING fts5(
                module || ' ' || symbol, content='imports', content_rowid=id
            )
        """)
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS imports_fts_insert AFTER INSERT ON imports BEGIN
                INSERT INTO imports_fts(rowid, row) VALUES (new.id, new.module || ' ' || new.symbol);
            END
        """)
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS imports_fts_delete AFTER DELETE ON imports BEGIN
                UPDATE imports_fts SET row='' WHERE rowid = old.id;
            END
        """)

        # Create indexes for faster lookups
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_functions_file ON functions(file)"
        )
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_classes_file ON classes(file)")
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_imports_source ON imports(source)"
        )
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_calls_caller ON calls(caller)")

        self.conn.commit()

    def _get_connection(self) -> sqlite_module.Connection:
        """Ensure connection is open and return it."""
        if not self.conn:
            self._ensure_connection()
        return self.conn

    def load_local_directory(self, directory: str) -> int:
        """
        Scan a local directory for .py files and index them.
        Use case 1: Local Deep Analysis.
        """
        import os

        count = 0
        dir_path = Path(directory)
        if not dir_path.is_dir():
            raise ValueError(f"Directory does not exist: {directory}")

        cursor = self.conn.cursor()

        # Drop and recreate tables to ensure clean state if needed,
        # or just clear existing data for this specific directory index.
        # For simplicity, we clear functions/classes/imports and re-index.
        clear_tables = ["functions", "classes", "imports"]
        for table in clear_tables:
            cursor.execute(f"DELETE FROM {table}")

        # Re-index functions
        py_files = list(dir_path.rglob("*.py"))

        for py_file in py_files:
            try:
                file_path = str(py_file)
                # Get file content (simple read)
                with open(py_file, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()

                lines = content.split("\n")
                num_lines = len(lines)

                cursor.execute(
                    "INSERT INTO files (path, size, modified, lines) VALUES (?, ?, ?, ?)",
                    (file_path, 0, 0.0, num_lines),
                )

                # Index functions
                func_cursor = self.conn.cursor()
                for line_idx, line in enumerate(lines):
                    if "def " in line or "async def " in line:
                        # Parse simple function signature
                        match = re.match(
                            r"(?:async\s+)?def\s+(\w+)\s*\((.*?)\)\s*:", line
                        )
                        if match:
                            name = match.group(1)
                            args_str = match.group(2)
                            line_num = line_idx + 1
                            # Simple complexity heuristic (e.g., count colons)

                            complexity = 0
                            try:
                                docstring_match = re.search(
                                    r'""".*?(?:^|$)',
                                    content[line_num - 1 : line_num + 20],
                                    re.DOTALL,
                                )
                                docstring = (
                                    docstring_match.group(0) if docstring_match else ""
                                )
                            except:
                                docstring = ""

                            func_cursor.execute(
                                """
                                    INSERT INTO functions (name, file, line, args, complexity, docstring)
                                    VALUES (?, ?, ?, ?, ?, ?)
                                """,
                                (
                                    name,
                                    file_path,
                                    line_num,
                                    args_str,
                                    complexity,
                                    docstring,
                                ),
                            )

                # Re-index classes
                class_cursor = self.conn.cursor()
                for line_idx, line in enumerate(lines):
                    if re.match(r"(class|async\s+)?class\s+(\w+)", line):
                        match = re.match(r"(async\s+)?class\s+(\w+)", line)
                        if match:
                            name = match.group(2)
                            line_num = line_idx + 1
                            class_cursor.execute(
                                """
                                INSERT INTO classes (name, file, line, bases, methods)
                                VALUES (?, ?, ?, '', '')
                            """,
                                (name, file_path, line_num),
                            )

                # Re-index imports
                import_cursor = self.conn.cursor()
                for line in lines:
                    if "import " in line or "from " in line:
                        if "import " in line:
                            module_match = re.match(r"^import\s+(\w+)", line)
                            sym_match = re.match(r"^from\s+\w+\s+import\s+(\w+)", line)
                            if module_match:
                                module = module_match.group(1)
                                sym = "*"
                                import_cursor.execute(
                                    """
                                    INSERT INTO imports (source, module, symbol)
                                    VALUES (?, ?, ?)
                                """,
                                    (file_path, module, sym),
                                )
                            elif sym_match:
                                module = sym_match.group(1)
                                sym = sym_match.group(2)
                                import_cursor.execute(
                                    """
                                    INSERT INTO imports (source, module, symbol)
                                    VALUES (?, ?, ?)
                                """,
                                    (file_path, module, sym),
                                )

                # Commit changes per file to save I/O
                self.conn.commit()
                count += 1

            except Exception as e:
                # Log error but continue with next file
                pass

        return count

    def load_url(self, url: str, max_lines: int = 5000) -> int:
        """
        Fetch a URL and index the content.
        Use case 2: Web UI / Vibe Coding (User pastes URL).
        """
        cursor = self.conn.cursor()
        count = 0
        try:
            # Clear tables for this session
            clear_tables = ["functions", "classes", "imports"]
            for table in clear_tables:
                cursor.execute(f"DELETE FROM {table}")

            # Fetch content
            with urllib.request.urlopen(url, timeout=10) as response:
                content = response.read().decode("utf-8", errors="ignore")

            # Limit content if too long (safety for vibe coding)
            if len(content) > 500000:  # 500KB limit
                content = content[:500000]

            lines = content.split("\n")

            # Add a marker to the file path for web UI
            web_source = "web_url_" + url.replace(" ", "_")

            cursor.execute(
                "INSERT INTO files (path, size, modified, lines) VALUES (?, ?, ?, ?)",
                (web_source, len(content), 0.0, len(lines)),
            )

            # Index functions
            for line_idx, line in enumerate(lines):
                if "def " in line or "async def " in line:
                    match = re.match(r"async? def\s+(\w+)\s*\((.*?)\)\s*:", line)
                    if match:
                        name = match.group(1)
                        args_str = match.group(2)
                        line_num = line_idx + 1
                        complexity = 0
                        try:
                            # Try to get docstring
                            docstring = ""
                            # Simple heuristic: look for next triple quote or end of line
                            if '"""' in line:
                                docstring = line
                            else:
                                # Look ahead in content
                                start = line_idx
                                end = min(line_idx + 5, len(lines))
                                snippet = "\n".join(lines[start:end])
                                if '"""' in snippet:
                                    idx = snippet.index('"""')
                                    end = snippet.index('"""', idx + 3) + 3
                                    docstring = snippet[idx:end]
                        except:
                            pass

                        cursor.execute(
                            """
                            INSERT INTO functions (name, file, line, args, complexity, docstring)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """,
                            (
                                name,
                                web_source,
                                line_num,
                                args_str,
                                complexity,
                                match := re.match(r"(?:async\s+)?class\s+(\w+)", line),
                            ),
                        )
                        count += 1

            # Index classes
            for line_idx, line in enumerate(lines):
                if re.match(r"(class|async\s+)?class\s+(\w+)", line):
                    match = re.match(r"(?:async\s+)?def\s+(\w+)\s*\((.*?)\)\s*:", line)
                    if match:
                        name = match.group(2)
                        line_num = line_idx + 1
                        cursor.execute(
                            """
                            INSERT INTO classes (name, file, line, bases, methods)
                            VALUES (?, ?, ?, '', '')
                        """,
                            (name, web_source, line_num),
                        )

            # Index imports
            for line in lines:
                if "import " in line or "from " in line:
                    if "import " in line:
                        module_match = re.match(r"^import\s+(\w+)", line)
                        sym_match = re.match(r"^from\s+\w+\s+import\s+(\w+)", line)
                        if module_match:
                            module = module_match.group(1)
                            sym = "*"
                            cursor.execute(
                                """
                                INSERT INTO imports (source, module, symbol)
                                VALUES (?, ?, ?)
                            """,
                                (web_source, module, sym),
                            )
                        elif sym_match:
                            module = sym_match.group(1)
                            sym = sym_match.group(2)
                            cursor.execute(
                                """
                                INSERT INTO imports (source, module, symbol)
                                VALUES (?, ?, ?)
                            """,
                                (web_source, module, sym),
                            )

            self.conn.commit()
            return count

        except Exception as e:
            raise RuntimeError(f"Failed to load URL {url}: {e}")

    def clear(self) -> None:
        """
        Wipe the entire database.
        Drops and recreates all tables and virtual tables.
        """
        cursor = self.conn.cursor()

        # Drop all tables (including virtual tables)
        for table in TABLES + ["functions_fts", "classes_fts", "imports_fts"]:
            cursor.execute(f"DROP TABLE IF EXISTS {table}")

        # Recreate schema
        self._init_schema()

        self.conn.commit()

    def execute_query(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """
        Execute a SELECT query and return results as dictionaries.
        """
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()

        result = []
        for row in rows:
            result.append(dict(row))
        return result

    def __enter__(self) -> "ACIEStore":
        """Enter the context manager."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit the context manager."""
        self._close_connection()


def init_acie_store(
    db_path: Optional[Union[Path, str]] = None, web_ui_mode: bool = False
) -> ACIEStore:
    """
    Factory function to create and initialize a new ACIEStore.
    """
    store = ACIEStore(db_path, web_ui_mode)
    return store
