"""
Aion Code Intelligence Engine (ACIE) - Database Storage Layer.

This module provides SQLite-based persistent storage for the ACIE engine.
It supports two modes:
1. Local Deep Analysis: Indexes local .py files to help LLMs understand the codebase.
2. Web UI / Vibe Coding: Indexes specific code snippets from URLs to prevent LLMs from reading massive files.

It utilizes FTS5 for efficient full-text search on code documentation.
"""

import ast
import logging
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from urllib.parse import urlparse
import urllib.request

# Configure logging
logger = logging.getLogger(__name__)

# Type aliases for clarity
FileRecord = Dict[str, Any]
FunctionRecord = Dict[str, Any]
ClassRecord = Dict[str, Any]
ImportRecord = Dict[str, Any]
CallRecord = Dict[str, Any]

# Constants
DEFAULT_DB_FILE = "acie_database.db"
MAX_URL_SIZE = 5_000_000  # 5MB
MAX_LINES_PER_FILE = 10_000
COMMIT_BATCH_SIZE = 100
ALLOWED_URL_SCHEMES = {"http", "https"}


@dataclass
class ParsedCode:
    """Container for parsed code data."""
    file_path: str
    functions: List[Dict[str, Any]] = field(default_factory=list)
    classes: List[Dict[str, Any]] = field(default_factory=list)
    imports: List[Dict[str, Any]] = field(default_factory=list)
    calls: List[Dict[str, Any]] = field(default_factory=list)
    line_count: int = 0
    size: int = 0


class CodeParser:
    """
    Parses Python code using the AST module for accurate analysis.
    """
    
    @staticmethod
    def parse_file(file_path: Union[str, Path]) -> ParsedCode:
        """Parse a Python file using AST."""
        path = Path(file_path)
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        return CodeParser.parse_content(content, str(path))
    
    @staticmethod
    def parse_content(content: str, source_name: str) -> ParsedCode:
        """Parse Python code content using AST."""
        try:
            tree = ast.parse(content)
        except SyntaxError as e:
            logger.warning(f"Syntax error in {source_name}: {e}")
            # Fallback to basic parsing
            return CodeParser._parse_with_regex(content, source_name)
        
        result = ParsedCode(
            file_path=source_name,
            size=len(content),
            line_count=len(content.splitlines())
        )
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                result.functions.append(CodeParser._extract_function(node, source_name))
            elif isinstance(node, ast.AsyncFunctionDef):
                result.functions.append(CodeParser._extract_function(node, source_name, is_async=True))
            elif isinstance(node, ast.ClassDef):
                result.classes.append(CodeParser._extract_class(node, source_name))
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    result.imports.append({
                        'source': source_name,
                        'module': alias.name,
                        'symbol': alias.asname or '*'
                    })
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ''
                for alias in node.names:
                    result.imports.append({
                        'source': source_name,
                        'module': module,
                        'symbol': alias.name
                    })
        
        return result
    
    @staticmethod
    def _extract_function(node: ast.FunctionDef, source: str, is_async: bool = False) -> Dict[str, Any]:
        """Extract function information from AST node."""
        args = [arg.arg for arg in node.args.args]
        defaults = len(node.args.defaults)
        
        # Calculate cyclomatic complexity
        complexity = CodeParser._calculate_complexity(node)
        
        # Extract docstring
        docstring = ast.get_docstring(node) or ""
        
        return {
            'name': node.name,
            'file': source,
            'line': node.lineno,
            'args': ', '.join(args),
            'arg_count': len(args),
            'default_count': defaults,
            'complexity': complexity,
            'docstring': docstring,
            'is_async': is_async,
            'decorators': [CodeParser._get_decorator_name(d) for d in node.decorator_list]
        }
    
    @staticmethod
    def _extract_class(node: ast.ClassDef, source: str) -> Dict[str, Any]:
        """Extract class information from AST node."""
        bases = [CodeParser._get_base_name(base) for base in node.bases]
        
        # Find methods
        methods = []
        for item in node.body:
            if isinstance(item, ast.FunctionDef):
                methods.append(item.name)
        
        docstring = ast.get_docstring(node) or ""
        
        return {
            'name': node.name,
            'file': source,
            'line': node.lineno,
            'bases': ', '.join(bases),
            'methods': ', '.join(methods),
            'docstring': docstring,
            'decorators': [CodeParser._get_decorator_name(d) for d in node.decorator_list]
        }
    
    @staticmethod
    def _calculate_complexity(node: ast.AST) -> int:
        """Calculate cyclomatic complexity of a function."""
        complexity = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler,
                                  ast.With, ast.Try, ast.AsyncFor, ast.AsyncWith)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        return complexity
    
    @staticmethod
    def _get_decorator_name(decorator: ast.AST) -> str:
        """Extract decorator name from AST node."""
        if isinstance(decorator, ast.Name):
            return decorator.id
        elif isinstance(decorator, ast.Attribute):
            return f"{CodeParser._get_decorator_name(decorator.value)}.{decorator.attr}"
        elif isinstance(decorator, ast.Call):
            return CodeParser._get_decorator_name(decorator.func)
        return str(decorator)
    
    @staticmethod
    def _get_base_name(base: ast.AST) -> str:
        """Extract base class name from AST node."""
        if isinstance(base, ast.Name):
            return base.id
        elif isinstance(base, ast.Attribute):
            return f"{CodeParser._get_base_name(base.value)}.{base.attr}"
        return str(base)
    
    @staticmethod
    def _parse_with_regex(content: str, source_name: str) -> ParsedCode:
        """Fallback parser using regex for malformed code."""
        import re
        lines = content.split('\n')
        result = ParsedCode(
            file_path=source_name,
            size=len(content),
            line_count=len(lines)
        )
        
        # Simple regex-based parsing
        for idx, line in enumerate(lines):
            # Functions
            func_match = re.match(r'(?:async\s+)?def\s+(\w+)\s*\((.*?)\)\s*[:]', line.strip())
            if func_match:
                result.functions.append({
                    'name': func_match.group(1),
                    'file': source_name,
                    'line': idx + 1,
                    'args': func_match.group(2),
                    'arg_count': len(func_match.group(2).split(',')) if func_match.group(2) else 0,
                    'default_count': 0,
                    'complexity': 1,
                    'docstring': CodeParser._find_docstring(lines, idx),
                    'is_async': 'async' in line,
                    'decorators': []
                })
            
            # Classes
            class_match = re.match(r'(?:async\s+)?class\s+(\w+)', line.strip())
            if class_match:
                result.classes.append({
                    'name': class_match.group(1),
                    'file': source_name,
                    'line': idx + 1,
                    'bases': '',
                    'methods': '',
                    'docstring': CodeParser._find_docstring(lines, idx),
                    'decorators': []
                })
            
            # Imports
            if 'import' in line:
                import_match = re.match(r'import\s+(\w+)', line.strip())
                if import_match:
                    result.imports.append({
                        'source': source_name,
                        'module': import_match.group(1),
                        'symbol': '*'
                    })
                from_match = re.match(r'from\s+(\w+)\s+import\s+(\w+)', line.strip())
                if from_match:
                    result.imports.append({
                        'source': source_name,
                        'module': from_match.group(1),
                        'symbol': from_match.group(2)
                    })
        
        return result
    
    @staticmethod
    def _find_docstring(lines: List[str], start_idx: int, max_lookahead: int = 10) -> str:
        """Find docstring near the given line index."""
        import re
        for i in range(start_idx, min(start_idx + max_lookahead, len(lines))):
            line = lines[i].strip()
            if line.startswith('"""') or line.startswith("'''"):
                # Simple docstring extraction
                end_idx = i + 1
                while end_idx < len(lines) and '"""' not in lines[end_idx] and "'''" not in lines[end_idx]:
                    end_idx += 1
                if end_idx < len(lines):
                    return '\n'.join(lines[i:end_idx + 1])
        return ""


class ACIEStore:
    """
    Manages the SQLite database for ACIE.

    Handles schema initialization, data insertion, and full-text search
    using FTS5 virtual tables.
    """

    def __init__(
        self, 
        db_path: Optional[Union[Path, str]] = None, 
        web_ui_mode: bool = False,
        auto_vacuum: bool = False
    ):
        """
        Initialize the ACIEStore.

        Args:
            db_path: Path to the SQLite database file.
            web_ui_mode: If True, uses an in-memory database.
            auto_vacuum: If True, runs VACUUM on close.
        """
        self.web_ui_mode = web_ui_mode
        self.auto_vacuum = auto_vacuum
        
        if web_ui_mode:
            self.db_path = ":memory:"
        elif db_path:
            self.db_path = str(Path(db_path))
        else:
            self.db_path = str(Path(DEFAULT_DB_FILE))
        
        self._conn: Optional[sqlite3.Connection] = None
        self._batch_count = 0
        
        self._ensure_connection()
        self._init_schema()
    
    @contextmanager
    def _get_cursor(self):
        """Context manager for database cursors."""
        if not self._conn:
            self._ensure_connection()
        
        cursor = self._conn.cursor()
        try:
            yield cursor
        except Exception:
            if self._conn:
                self._conn.rollback()
            raise
        finally:
            cursor.close()
    
    def _ensure_connection(self) -> None:
        """Establish a connection to the SQLite database."""
        try:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.row_factory = sqlite3.Row
            
            # Enable foreign keys
            self._conn.execute("PRAGMA foreign_keys = ON")
            
            # Optimize for performance
            self._conn.execute("PRAGMA journal_mode = WAL")
            self._conn.execute("PRAGMA synchronous = NORMAL")
            self._conn.execute("PRAGMA cache_size = -10000")  # 10MB cache
            
        except sqlite3.Error as e:
            self._conn = None
            raise RuntimeError(f"Failed to open database at {self.db_path}: {e}")
    
    def _close_connection(self) -> None:
        """Close the database connection."""
        if self._conn:
            if self.auto_vacuum:
                try:
                    self._conn.execute("VACUUM")
                except sqlite3.Error as e:
                    logger.warning(f"Failed to vacuum database: {e}")
            self._conn.close()
            self._conn = None
    
    def _init_schema(self) -> None:
        """Initialize the database schema with required tables."""
        with self._get_cursor() as cursor:
            # Enable FTS5
            cursor.execute("PRAGMA foreign_keys = OFF")
            
            # 1. Files Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    path TEXT PRIMARY KEY,
                    size INTEGER,
                    modified REAL,
                    lines INTEGER,
                    hash TEXT,
                    indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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
                    arg_count INTEGER DEFAULT 0,
                    default_count INTEGER DEFAULT 0,
                    complexity INTEGER DEFAULT 0,
                    docstring TEXT,
                    is_async INTEGER DEFAULT 0,
                    decorators TEXT,
                    FOREIGN KEY (file) REFERENCES files(path) ON DELETE CASCADE
                )
            """)
            
            # FTS5 for functions
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS functions_fts USING fts5(
                    name,
                    docstring,
                    content='functions',
                    content_rowid=id,
                    prefix='2 3'
                )
            """)
            
            # 3. Classes Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS classes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    file TEXT NOT NULL,
                    line INTEGER,
                    bases TEXT,
                    methods TEXT,
                    docstring TEXT,
                    decorators TEXT,
                    FOREIGN KEY (file) REFERENCES files(path) ON DELETE CASCADE
                )
            """)
            
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS classes_fts USING fts5(
                    name,
                    docstring,
                    content='classes',
                    content_rowid=id,
                    prefix='2 3'
                )
            """)
            
            # 4. Imports Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS imports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    module TEXT NOT NULL,
                    symbol TEXT,
                    imported_from TEXT,
                    FOREIGN KEY (source) REFERENCES files(path) ON DELETE CASCADE
                )
            """)
            
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS imports_fts USING fts5(
                    module,
                    symbol,
                    content='imports',
                    content_rowid=id,
                    prefix='2 3'
                )
            """)
            
            # 5. Calls Table (for call graph)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    caller TEXT NOT NULL,
                    callee TEXT NOT NULL,
                    line INTEGER,
                    file TEXT,
                    FOREIGN KEY (file) REFERENCES files(path) ON DELETE CASCADE
                )
            """)
            
            # Create indexes for faster lookups
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_functions_file ON functions(file)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_functions_name ON functions(name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_classes_file ON classes(file)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_classes_name ON classes(name)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_imports_source ON imports(source)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_imports_module ON imports(module)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_calls_caller ON calls(caller)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_calls_file ON calls(file)")
            
            # FTS triggers
            self._create_fts_triggers(cursor)
            
            self._conn.commit()
    
    def _create_fts_triggers(self, cursor: sqlite3.Cursor) -> None:
        """Create triggers to keep FTS tables in sync."""
        
        # Functions FTS triggers
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS functions_fts_ai AFTER INSERT ON functions BEGIN
                INSERT INTO functions_fts(rowid, name, docstring) 
                VALUES (new.id, new.name, new.docstring);
            END
        """)
        
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS functions_fts_ad AFTER DELETE ON functions BEGIN
                DELETE FROM functions_fts WHERE rowid = old.id;
            END
        """)
        
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS functions_fts_au AFTER UPDATE ON functions BEGIN
                UPDATE functions_fts 
                SET name = new.name, docstring = new.docstring 
                WHERE rowid = new.id;
            END
        """)
        
        # Classes FTS triggers
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS classes_fts_ai AFTER INSERT ON classes BEGIN
                INSERT INTO classes_fts(rowid, name, docstring) 
                VALUES (new.id, new.name, new.docstring);
            END
        """)
        
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS classes_fts_ad AFTER DELETE ON classes BEGIN
                DELETE FROM classes_fts WHERE rowid = old.id;
            END
        """)
        
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS classes_fts_au AFTER UPDATE ON classes BEGIN
                UPDATE classes_fts 
                SET name = new.name, docstring = new.docstring 
                WHERE rowid = new.id;
            END
        """)
        
        # Imports FTS triggers
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS imports_fts_ai AFTER INSERT ON imports BEGIN
                INSERT INTO imports_fts(rowid, module, symbol) 
                VALUES (new.id, new.module, new.symbol);
            END
        """)
        
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS imports_fts_ad AFTER DELETE ON imports BEGIN
                DELETE FROM imports_fts WHERE rowid = old.id;
            END
        """)
        
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS imports_fts_au AFTER UPDATE ON imports BEGIN
                UPDATE imports_fts 
                SET module = new.module, symbol = new.symbol 
                WHERE rowid = new.id;
            END
        """)
    
    def _commit_if_needed(self) -> None:
        """Commit transaction if batch size is reached."""
        self._batch_count += 1
        if self._batch_count >= COMMIT_BATCH_SIZE:
            if self._conn:
                self._conn.commit()
            self._batch_count = 0
    
    def load_local_directory(self, directory: str, recursive: bool = True) -> int:
        """
        Scan a local directory for .py files and index them.
        
        Args:
            directory: Path to directory to scan
            recursive: If True, scan subdirectories recursively
        
        Returns:
            Number of files indexed
        """
        dir_path = Path(directory)
        if not dir_path.is_dir():
            raise ValueError(f"Directory does not exist: {directory}")
        
        # Collect Python files
        pattern = "**/*.py" if recursive else "*.py"
        py_files = list(dir_path.glob(pattern))
        
        if not py_files:
            logger.warning(f"No Python files found in {directory}")
            return 0
        
        indexed_count = 0
        failed_files = []
        
        for py_file in py_files:
            try:
                parsed = CodeParser.parse_file(py_file)
                self._index_parsed_code(parsed)
                indexed_count += 1
                self._commit_if_needed()
            except Exception as e:
                failed_files.append((str(py_file), str(e)))
                logger.error(f"Failed to index {py_file}: {e}")
        
        # Final commit
        if self._conn:
            self._conn.commit()
        
        if failed_files:
            logger.warning(f"Failed to index {len(failed_files)} files")
            for file_path, error in failed_files[:5]:  # Log first 5 failures
                logger.debug(f"  {file_path}: {error}")
        
        return indexed_count
    
    def load_url(self, url: str, max_size: int = MAX_URL_SIZE) -> int:
        """
        Fetch a URL and index the content.
        
        Args:
            url: URL to fetch and index
            max_size: Maximum content size in bytes
        
        Returns:
            Number of functions indexed
        """
        # Validate URL
        parsed = urlparse(url)
        if parsed.scheme not in ALLOWED_URL_SCHEMES:
            raise ValueError(f"Only HTTP/HTTPS URLs are allowed: {url}")
        
        if not parsed.netloc:
            raise ValueError(f"Invalid URL: {url}")
        
        try:
            # Fetch content with safety checks
            req = urllib.request.Request(
                url, 
                headers={'User-Agent': 'ACIE-Bot/1.0 (https://github.com/aion/acie)'}
            )
            
            with urllib.request.urlopen(req, timeout=30) as response:
                # Check content size
                content_length = response.headers.get('Content-Length')
                if content_length and int(content_length) > max_size:
                    raise ValueError(f"Content too large: {content_length} bytes")
                
                content = response.read().decode('utf-8', errors='ignore')
                
                # Limit content if too large
                if len(content) > max_size:
                    logger.warning(f"Truncating content from {len(content)} to {max_size} bytes")
                    content = content[:max_size]
                
                # Parse content
                source_name = f"web:{parsed.netloc}{parsed.path}"
                parsed_code = CodeParser.parse_content(content, source_name)
                
                # Index the parsed code
                self._index_parsed_code(parsed_code)
                
                if self._conn:
                    self._conn.commit()
                
                return len(parsed_code.functions)
                
        except urllib.error.URLError as e:
            raise RuntimeError(f"Failed to fetch URL {url}: {e}")
        except Exception as e:
            raise RuntimeError(f"Failed to process URL {url}: {e}")
    
    def _index_parsed_code(self, parsed: ParsedCode) -> None:
        """Index parsed code into the database."""
        with self._get_cursor() as cursor:
            # Insert file record
            cursor.execute("""
                INSERT OR REPLACE INTO files (path, size, lines)
                VALUES (?, ?, ?)
            """, (parsed.file_path, parsed.size, parsed.line_count))
            
            # Insert functions
            for func in parsed.functions:
                cursor.execute("""
                    INSERT INTO functions (
                        name, file, line, args, arg_count, default_count,
                        complexity, docstring, is_async, decorators
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    func['name'],
                    parsed.file_path,
                    func.get('line', 0),
                    func.get('args', ''),
                    func.get('arg_count', 0),
                    func.get('default_count', 0),
                    func.get('complexity', 0),
                    func.get('docstring', ''),
                    1 if func.get('is_async', False) else 0,
                    ','.join(func.get('decorators', []))
                ))
            
            # Insert classes
            for cls in parsed.classes:
                cursor.execute("""
                    INSERT INTO classes (
                        name, file, line, bases, methods, docstring, decorators
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    cls['name'],
                    parsed.file_path,
                    cls.get('line', 0),
                    cls.get('bases', ''),
                    cls.get('methods', ''),
                    cls.get('docstring', ''),
                    ','.join(cls.get('decorators', []))
                ))
            
            # Insert imports
            for imp in parsed.imports:
                cursor.execute("""
                    INSERT INTO imports (source, module, symbol)
                    VALUES (?, ?, ?)
                """, (
                    imp['source'],
                    imp['module'],
                    imp.get('symbol', '*')
                ))
            
            # Insert calls (if available)
            for call in parsed.calls:
                cursor.execute("""
                    INSERT INTO calls (caller, callee, line, file)
                    VALUES (?, ?, ?, ?)
                """, (
                    call.get('caller', ''),
                    call.get('callee', ''),
                    call.get('line', 0),
                    parsed.file_path
                ))
    
    def clear(self, tables: Optional[List[str]] = None) -> None:
        """
        Wipe specified tables from the database.
        
        Args:
            tables: List of table names to clear. If None, clears all tables.
        """
        tables_to_clear = tables or ['functions', 'classes', 'imports', 'calls', 'files']
        
        with self._get_cursor() as cursor:
            for table in tables_to_clear:
                if table in ['functions_fts', 'classes_fts', 'imports_fts']:
                    continue  # FTS tables are managed by triggers
                cursor.execute(f"DELETE FROM {table}")
            
            self._conn.commit()
    
    def search(self, query: str, limit: int = 50) -> Dict[str, List[Dict[str, Any]]]:
        """
        Search across all indexed content using FTS5.
        
        Args:
            query: Search query string
            limit: Maximum results per category
        
        Returns:
            Dictionary with search results by category
        """
        results = {
            'functions': [],
            'classes': [],
            'imports': []
        }
        
        # Search functions
        with self._get_cursor() as cursor:
            cursor.execute("""
                SELECT 
                    f.id, f.name, f.file, f.line, f.docstring,
                    f.arg_count, f.complexity,
                    fts.rank
                FROM functions_fts fts
                JOIN functions f ON fts.rowid = f.id
                WHERE functions_fts MATCH ?
                ORDER BY fts.rank
                LIMIT ?
            """, (query, limit))
            
            for row in cursor.fetchall():
                results['functions'].append(dict(row))
            
            # Search classes
            cursor.execute("""
                SELECT 
                    c.id, c.name, c.file, c.line, c.docstring,
                    c.bases, c.methods,
                    fts.rank
                FROM classes_fts fts
                JOIN classes c ON fts.rowid = c.id
                WHERE classes_fts MATCH ?
                ORDER BY fts.rank
                LIMIT ?
            """, (query, limit))
            
            for row in cursor.fetchall():
                results['classes'].append(dict(row))
            
            # Search imports
            cursor.execute("""
                SELECT 
                    i.id, i.source, i.module, i.symbol,
                    fts.rank
                FROM imports_fts fts
                JOIN imports i ON fts.rowid = i.id
                WHERE imports_fts MATCH ?
                ORDER BY fts.rank
                LIMIT ?
            """, (query, limit))
            
            for row in cursor.fetchall():
                results['imports'].append(dict(row))
        
        return results
    
    def get_file_contents(self, file_path: str) -> Optional[str]:
        """Get the original content of a file if available."""
        # Since we only store metadata, this would need the actual file
        # For web sources, the content is not stored
        return None
    
    def execute_query(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """
        Execute a read-only SELECT query and return results.
        
        Args:
            query: SELECT query string
            params: Query parameters
        
        Returns:
            List of result rows as dictionaries
        
        Raises:
            ValueError: If query is not a SELECT statement
        """
        # Security: Only allow SELECT queries
        normalized_query = query.strip().upper()
        if not normalized_query.startswith('SELECT') and not normalized_query.startswith('WITH'):
            raise ValueError("Only SELECT queries are allowed")
        
        with self._get_cursor() as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_statistics(self) -> Dict[str, int]:
        """Get database statistics."""
        stats = {}
        with self._get_cursor() as cursor:
            for table in ['files', 'functions', 'classes', 'imports', 'calls']:
                cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
                row = cursor.fetchone()
                stats[table] = row['count'] if row else 0
            
            # FTS statistics
            for fts_table in ['functions_fts', 'classes_fts', 'imports_fts']:
                cursor.execute(f"SELECT COUNT(*) as count FROM {fts_table}")
                row = cursor.fetchone()
                stats[fts_table] = row['count'] if row else 0
        
        return stats
    
    def vacuum(self) -> None:
        """Vacuum the database to reclaim space."""
        if self._conn:
            self._conn.execute("VACUUM")
    
    def __enter__(self) -> "ACIEStore":
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self._close_connection()


def init_acie_store(
    db_path: Optional[Union[Path, str]] = None,
    web_ui_mode: bool = False,
    auto_vacuum: bool = False
) -> ACIEStore:
    """
    Factory function to create and initialize a new ACIEStore.
    
    Args:
        db_path: Path to database file
        web_ui_mode: Use in-memory database for web UI
        auto_vacuum: Run VACUUM on connection close
    
    Returns:
        Configured ACIEStore instance
    """
    return ACIEStore(db_path, web_ui_mode, auto_vacuum)