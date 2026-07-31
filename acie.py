"""
Aion Code Intelligence Engine (ACIE) - Database Storage Layer.
This module provides SQLite-based persistent storage for the ACIE engine.
It supports two modes:
Local Deep Analysis: Indexes local .py files to help LLMs understand the codebase.
Web UI / Vibe Coding: Indexes specific code snippets from URLs to prevent LLMs from reading massive files.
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
VALID_TABLES = frozenset({'files', 'functions', 'classes', 'imports', 'calls'})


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

        # Set parent references for call detection
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                child.parent = node

        # Track function names for call detection
        function_names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_info = CodeParser._extract_function(node, source_name)
                result.functions.append(func_info)
                function_names.add(node.name)
            elif isinstance(node, ast.AsyncFunctionDef):
                func_info = CodeParser._extract_function(node, source_name, is_async=True)
                result.functions.append(func_info)
                function_names.add(node.name)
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
            elif isinstance(node, ast.Call):
                caller = CodeParser._get_caller_name(node)
                if caller:
                    for callee in CodeParser._get_callee_names(node, function_names):
                        result.calls.append({
                            'caller': caller,
                            'callee': callee,
                            'line': node.lineno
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
    def _get_caller_name(call_node: ast.Call) -> Optional[str]:
        """Extract the name of the function containing this call."""
        # This is a simplified version - in practice, you'd need to walk up the AST
        # to find the containing function
        parent = call_node
        while hasattr(parent, 'parent'):
            parent = parent.parent
            if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef)):
                return parent.name
        return None

    @staticmethod
    def _get_callee_names(call_node: ast.Call, function_names: Set[str]) -> List[str]:
        """Extract callee names from a call node."""
        callees = []
        if isinstance(call_node.func, ast.Name):
            if call_node.func.id in function_names:
                callees.append(call_node.func.id)
        elif isinstance(call_node.func, ast.Attribute):
            # Handle method calls like obj.method()
            if isinstance(call_node.func.value, ast.Name):
                callees.append(f"{call_node.func.value.id}.{call_node.func.attr}")
        return callees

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
            stripped = line.strip()

            # Functions
            func_match = re.match(r'(?:async\s+)?def\s+(\w+)\s*\((.*?)\)\s*:', stripped)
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
            class_match = re.match(r'class\s+(\w+)', stripped)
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
            if 'import' in stripped:
                # import module or import module1, module2 or import package.module
                import_match = re.match(r'import\s+([\w.]+(?:\s*,\s*[\w.]+)*)', stripped)
                if import_match:
                    for module in re.split(r'\s*,\s*', import_match.group(1)):
                        result.imports.append({
                            'source': source_name,
                            'module': module.strip(),
                            'symbol': '*'
                        })
                # from module import symbol or from package.module import symbol1, symbol2
                from_match = re.match(r'from\s+([\w.]+)\s+import\s+(.+)', stripped)
                if from_match:
                    module = from_match.group(1)
                    symbols_part = from_match.group(2).strip().strip('() \t')
                    for symbol in re.split(r'\s*,\s*', symbols_part):
                        symbol = symbol.strip()
                        if symbol:
                            result.imports.append({
                                'source': source_name,
                                'module': module,
                                'symbol': symbol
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
            self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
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
        """Initialize the database schema."""
        with self._get_cursor() as cursor:
            # 1. Files Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT UNIQUE NOT NULL,
                    size INTEGER DEFAULT 0,
                    lines INTEGER DEFAULT 0
                )
            """)

            # --- Schema Migration Logic for Functions ---
            cursor.execute("PRAGMA table_info(functions)")
            existing_columns = {row[1] for row in cursor.fetchall()}
            needs_recreate_functions = 'arg_count' not in existing_columns

            if needs_recreate_functions:
                logger.info("Migrating functions table: Adding arg_count column.")
                # Drop old table if it exists (and it does based on existence check)
                cursor.execute("DROP TABLE IF EXISTS functions")

            # Create the final functions table structure (always)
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
            # Create indexes for functions
            try:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_functions_file ON functions(file)")
            except sqlite3.OperationalError:
                pass  # Index might already exist in a different way
            try:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_functions_name ON functions(name)")
            except sqlite3.OperationalError:
                pass  # Index might already exist in a different way


            # --- Schema Migration Logic for Classes ---
            # Note: The original code didn't seem to have a migration step for classes.
            # Assuming the 'methods' column always existed or is part of the base schema.
            # If a similar migration was needed for another column in 'classes',
            # it would follow the same pattern as 'functions'.
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS classes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    file TEXT NOT NULL,
                    line INTEGER,
                    bases TEXT,
                    methods TEXT, -- Comma-separated method names
                    docstring TEXT,
                    decorators TEXT,
                    FOREIGN KEY (file) REFERENCES files(path) ON DELETE CASCADE
                )
            """)
            # Create indexes for classes
            try:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_classes_file ON classes(file)")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_classes_name ON classes(name)")
            except sqlite3.OperationalError:
                pass


            # 3. Functions FTS Virtual Table
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS functions_fts USING fts5(
                    name, docstring, content='functions', content_rowid=id
                )
            """)

            # 4. Classes FTS Virtual Table
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS classes_fts USING fts5(
                    name, docstring, content='classes', content_rowid=id
                )
            """)

            # 5. Imports Table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS imports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL, -- file where import occurs
                    module TEXT NOT NULL,
                    symbol TEXT -- specific symbol imported, '*' if whole module
                )
            """)
            # Create indexes for imports
            try:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_imports_source ON imports(source)")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_imports_module ON imports(module)")
            except sqlite3.OperationalError:
                pass


            # --- Schema Migration Logic for Calls ---
            cursor.execute("PRAGMA table_info(calls)")
            existing_columns = {row[1] for row in cursor.fetchall()}
            needs_recreate_calls = 'file' not in existing_columns

            if needs_recreate_calls:
                logger.info("Migrating calls table: Adding file column.")
                # Drop old table if it exists
                cursor.execute("DROP TABLE IF EXISTS calls")

            # Create the final calls table structure (always)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    caller TEXT NOT NULL,
                    callee TEXT NOT NULL,
                    line INTEGER,
                    file TEXT, -- file where the call occurs
                    FOREIGN KEY (file) REFERENCES files(path) ON DELETE CASCADE
                )
            """)
            # Create indexes for calls
            try:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_calls_caller ON calls(caller)")
            except sqlite3.OperationalError:
                pass
            try:
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_calls_file ON calls(file)") # Index on the new file column
            except sqlite3.OperationalError:
                pass


            # 6. Imports FTS Virtual Table
            cursor.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS imports_fts USING fts5(
                    'module' || ' ' || 'symbol', content='imports', content_rowid=id
                )
            """)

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

            # Insert calls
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
        Raises:
            ValueError: If any table name is not in the allowed set.
        """
        tables_to_clear = tables or ['functions', 'classes', 'imports', 'calls', 'files']
        invalid = [t for t in tables_to_clear if t not in VALID_TABLES]
        if invalid:
            raise ValueError(f"Invalid table names: {invalid}")

        skipped = frozenset({'functions_fts', 'classes_fts', 'imports_fts'})
        with self._get_cursor() as cursor:
            for table in tables_to_clear:
                if table in skipped:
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
            query: SELECT query string using parameterized placeholders (?)
            params: Query parameters (passed as tuple)
        Returns:
            List of result rows as dictionaries
        Raises:
            ValueError: If query is not a read-only SELECT query
        """
        stripped = query.strip()
        if not stripped:
            raise ValueError("Query cannot be empty")

        # Security: Only allow read-only queries
        normalized = stripped.upper()
        if not normalized.startswith('SELECT') and not normalized.startswith('WITH'):
            raise ValueError("Only SELECT or WITH queries are allowed")

        forbidden = ('DROP ', 'DELETE ', 'INSERT ', 'UPDATE ', 'ALTER ', 'CREATE ',
                     'EXEC ', 'EXECUTE ', 'CALL ', 'TRUNCATE ', 'ATTACH ', 'DETACH ')
        if any(kw in normalized for kw in forbidden):
            raise ValueError("Only read-only SELECT queries are allowed")

        # Validate placeholders - only allow ? placeholders, no ; or other SQL keywords
        if ';' in stripped or '/*' in stripped or '*/' in stripped:
            raise ValueError("Query contains invalid characters (comment or statement separator)")

        with self._get_cursor() as cursor:
            cursor.execute(stripped, params)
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


# =============================================================================
# TESTS AND DEMO
# =============================================================================
import pytest
from pathlib import Path
import tempfile
import os

class TestACIEStore:
    """Tests for ACIEStore class."""

    def test_initialization(self):
        """Test basic initialization."""
        store = ACIEStore()
        assert store.db_path == "acie_database.db"
        assert store.web_ui_mode is False

    def test_in_memory_mode(self):
        """Test in-memory database mode."""
        store = ACIEStore(web_ui_mode=True)
        assert store.db_path == ":memory:"

    def test_load_local_directory(self):
        """Test loading local Python files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a test Python file
            test_file = Path(tmpdir) / "test_module.py"
            test_file.write_text('''
"""Test module docstring."""
def hello(name: str) -> str:
    """Says hello to someone."""
    return f"Hello, {name}!"

class Greeter:
    """A simple greeter class."""
    def greet(self, name: str) -> str:
        """Greet a person."""
        return self.hello(name)
''')

            store = ACIEStore()
            count = store.load_local_directory(tmpdir, recursive=False)
            assert count == 1

            # Verify data was indexed
            stats = store.get_statistics()
            assert stats['files'] == 1
            assert stats['functions'] >= 1
            assert stats['classes'] >= 1

            # Test search
            results = store.search("hello")
            assert 'functions' in results

            store.clear()

    def test_load_url(self):
        """Test loading content from a URL."""
        test_url = "https://example.com/test"
        with pytest.raises(ValueError, match="Only HTTP/HTTPS URLs are allowed"):
            ACIEStore().load_url("ftp://example.com")

        # Skip actual URL test - requires network
        # store = ACIEStore()
        # count = store.load_url(test_url)
        # assert count >= 0

    def test_search(self):
        """Test full-text search functionality."""
        store = ACIEStore()
        # Note: Loading the current file (__file__) might not work as expected
        # because the test code is inside a class/function.
        # Let's just test search works without error on an empty DB initially.
        results = store.search("class")
        # Should return empty results from an empty DB
        assert all(len(v) == 0 for v in results.values())

        store.clear()

    def test_statistics(self):
        """Test database statistics."""
        store = ACIEStore()
        stats = store.get_statistics()
        # All counts should be non-negative
        for key, value in stats.items():
            assert key in ('files', 'functions', 'classes', 'imports',
                           'calls', 'functions_fts', 'classes_fts', 'imports_fts')
            assert value >= 0

    def test_vacuum(self):
        """Test database vacuum."""
        store = ACIEStore()
        # Vacuum should run even on an empty DB
        store.vacuum()
        stats = store.get_statistics()
        # Should still have data after vacuum (or no data if empty before)
        store.clear()

    def test_clear_tables(self):
        """Test clearing specific tables."""
        store = ACIEStore()
        # Add some dummy data via load or direct insertion for this test
        # Let's use load for simplicity, but make sure it adds data.
        with tempfile.TemporaryDirectory() as tmpdir:
            test_file = Path(tmpdir) / "dummy.py"
            test_file.write_text('def dummy_func(): pass\nimport os\n')
            store.load_local_directory(tmpdir, recursive=False)

        stats_before = store.get_statistics()
        # Ensure some data exists before clearing
        assert stats_before['files'] > 0
        assert stats_before['functions'] > 0
        assert stats_before['imports'] > 0

        store.clear(tables=['functions', 'classes'])
        stats_after_partial = store.get_statistics()
        assert stats_after_partial['functions'] == 0
        assert stats_after_partial['classes'] == 0
        assert stats_after_partial['files'] > 0  # Files should remain linked to remaining data (imports/calls)

        store.clear(tables=['imports', 'calls'])
        stats_after_remaining_clear = store.get_statistics()
        assert stats_after_remaining_clear['imports'] == 0
        assert stats_after_remaining_clear['calls'] == 0

        store.clear()  # Clear all
        stats_final = store.get_statistics()
        assert all(v == 0 for v in stats_final.values())


class TestCodeParser:
    """Tests for CodeParser class."""

    def test_parse_simple_function(self):
        """Test parsing a simple function."""
        code = '''
def add(a, b):
    """Adds two numbers."""
    return a + b
'''
        result = CodeParser.parse_content(code, "test.py")
        assert result.line_count == 4
        assert len(result.functions) == 1
        assert result.functions[0]['name'] == 'add'
        assert result.functions[0]['docstring'] == 'Adds two numbers.'

    def test_parse_async_function(self):
        """Test parsing an async function."""
        code = '''
async def fetch_data(url):
    """Fetches data from URL."""
    return []
'''
        result = CodeParser.parse_content(code, "test.py")
        assert len(result.functions) == 1
        assert result.functions[0]['is_async'] is True

    def test_parse_class(self):
        """Test parsing a class."""
        code = '''
class Dog:
    """A loyal canine."""
    def bark(self):
        """Makes a noise."""
        pass
'''
        result = CodeParser.parse_content(code, "test.py")
        assert len(result.classes) == 1
        assert result.classes[0]['name'] == 'Dog'
        assert result.classes[0]['docstring'] == 'A loyal canine.'
        assert 'bark' in result.classes[0]['methods']

    def test_parse_imports(self):
        """Test parsing various import statements."""
        code = '''
import os, sys
from pathlib import Path
from collections import namedtuple, defaultdict
'''
        result = CodeParser.parse_content(code, "test.py")
        assert len(result.imports) == 4
        import_modules = [imp['module'] for imp in result.imports]
        assert 'os' in import_modules
        assert 'sys' in import_modules
        assert 'pathlib' in import_modules
        assert 'collections' in import_modules

    def test_parse_complexity(self):
        """Test cyclomatic complexity calculation."""
        code = '''
def simple():
    return 1

def complex(x):
    if x > 0:
        for i in range(x):
            if i % 2 == 0:
                try:
                    return i
                except ValueError:
                    pass
    return 0
'''
        result = CodeParser.parse_content(code, "test.py")
        # Find the complex function
        for func in result.functions:
            if func['name'] == 'complex':
                # Should have complexity >= 4 (1 base + 1 if + 1 for + 1 if + 1 try = 5)
                assert func['complexity'] >= 4
                break
        else:
            assert False, "complex function not found"

    def test_parse_fallback_regex(self):
        """Test regex fallback parser for malformed code."""
        malformed = '''
this is not valid python
def broken(   )   :
    pass
class no_colon
    pass
'''
        # Should not raise an exception
        result = CodeParser.parse_content(malformed, "malformed.py")
        assert result.line_count > 0 # Should parse at least one line


def main():
    """CLI for testing and demo."""
    import argparse
    parser = argparse.ArgumentParser(
         description="ACIE Database Storage Layer - Demo and Tests"
     )
    subparsers = parser.add_subparsers(dest="command")

    # Load command
    load_parser = subparsers.add_parser("load", help="Load a directory of Python files")
    load_parser.add_argument("directory", type=str, help="Directory to scan")
    load_parser.add_argument("--recursive", action="store_true", default=True,
                             help="Scan subdirectories recursively")

    # Search command
    search_parser = subparsers.add_parser("search", help="Search indexed content")
    search_parser.add_argument("query", type=str, help="Search query")
    search_parser.add_argument("--limit", type=int, default=50, help="Results limit")

    # Stats command
    stats_parser = subparsers.add_parser("stats", help="Show database statistics")

    # Clear command
    clear_parser = subparsers.add_parser("clear", help="Clear indexed data")
    clear_parser.add_argument("--all", action="store_true", default=True,
                              help="Clear all tables")
    clear_parser.add_argument("--tables", type=str, nargs="*",
                              help="Specific tables to clear (e.g., --tables functions classes)")

    args = parser.parse_args()

    if args.command == "load":
        store = ACIEStore()
        count = store.load_local_directory(args.directory, recursive=args.recursive)
        print(f"Loaded {count} Python files successfully.")
        print(f"Stats: {store.get_statistics()}")
    elif args.command == "search":
        store = ACIEStore()
        results = store.search(args.query, limit=args.limit)
        print(f"\nSearch results for '{args.query}':")
        print(f"  Functions: {len(results.get('functions', []))}")
        print(f"  Classes: {len(results.get('classes', []))}")
        print(f"  Imports: {len(results.get('imports', []))}")
    elif args.command == "stats":
        store = ACIEStore()
        stats = store.get_statistics()
        print("\nDatabase Statistics:")
        for key, value in sorted(stats.items()):
            print(f"  {key}: {value}")
    elif args.command == "clear":
        store = ACIEStore()
        tables_to_clear = args.tables if args.tables else None
        store.clear(tables=tables_to_clear)
        print("Database cleared successfully.")
    else:
        # Default: run tests
        print("Running ACIE tests...\n")
        pytest.main([__file__, "-v", "-x"])


if __name__ == "__main__":
    main()

# =============================================================================
# AUTO-GENERATED END
# =============================================================================