#!/usr/bin/env python3
"""
acie_v2.py - Aion Code Intelligence Engine v2
Minimal, working code indexer. No FTS5, no triggers, no corruption.
Just: parse → store → query.
"""

import ast
import sqlite3
import logging
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Set
from contextlib import contextmanager

logger = logging.getLogger(__name__)


@dataclass
class ParsedFile:
    path: str
    imports: List[Dict]  # {module, name, is_from}
    functions: List[Dict]  # {name, line, args, docstring}
    classes: List[Dict]  # {name, line, bases, docstring}
    calls: List[Dict]  # {caller, callee, line}


class SimpleParser:
    """Parse Python files using AST. No regex fallback."""
    
    def parse(self, file_path: Path) -> Optional[ParsedFile]:
        try:
            source = file_path.read_text(encoding='utf-8', errors='ignore')
            tree = ast.parse(source)
        except (SyntaxError, UnicodeDecodeError) as e:
            logger.warning(f"Cannot parse {file_path}: {e}")
            return None
        
        imports = []
        functions = []
        classes = []
        calls = []
        
        # Track function names in this file for call detection
        local_functions = set()
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append({
                    'name': node.name,
                    'line': node.lineno,
                    'args': [a.arg for a in node.args.args],
                    'docstring': ast.get_docstring(node) or '',
                })
                local_functions.add(node.name)
            elif isinstance(node, ast.ClassDef):
                classes.append({
                    'name': node.name,
                    'line': node.lineno,
                    'bases': [self._name(base) for base in node.bases],
                    'docstring': ast.get_docstring(node) or '',
                })
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append({
                        'module': alias.name,
                        'name': alias.asname or alias.name.split('.')[-1],
                        'is_from': False,
                    })
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ''
                for alias in node.names:
                    imports.append({
                        'module': module,
                        'name': alias.asname or alias.name,
                        'is_from': True,
                    })
            elif isinstance(node, ast.Call):
                callee = self._call_name(node.func)
                if callee:
                    calls.append({
                        'caller': '',  # Filled later
                        'callee': callee,
                        'line': node.lineno,
                    })
        
        # Second pass: assign callers
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for child in ast.walk(node):
                    if isinstance(child, ast.Call):
                        for call in calls:
                            if child.lineno == call['line']:
                                call['caller'] = node.name
        
        return ParsedFile(
            path=str(file_path),
            imports=imports,
            functions=functions,
            classes=classes,
            calls=calls,
        )
    
    def _name(self, node) -> str:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._name(node.value)}.{node.attr}"
        return ''
    
    def _call_name(self, node) -> str:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return f"{self._call_name(node.value)}.{node.attr}"
        return ''


class ACIEStoreV2:
    """Simple SQLite store. No WAL, no triggers, no vacuum on close."""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()
    
    def _init_schema(self):
        """Create tables if they don't exist."""
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS files (
                path TEXT PRIMARY KEY,
                indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            
            CREATE TABLE IF NOT EXISTS imports (
                id INTEGER PRIMARY KEY,
                file TEXT,
                module TEXT,
                name TEXT,
                is_from INTEGER,
                FOREIGN KEY (file) REFERENCES files(path)
            );
            
            CREATE TABLE IF NOT EXISTS functions (
                id INTEGER PRIMARY KEY,
                file TEXT,
                name TEXT,
                line INTEGER,
                args TEXT,
                docstring TEXT,
                FOREIGN KEY (file) REFERENCES files(path)
            );
            
            CREATE TABLE IF NOT EXISTS classes (
                id INTEGER PRIMARY KEY,
                file TEXT,
                name TEXT,
                line INTEGER,
                bases TEXT,
                docstring TEXT,
                FOREIGN KEY (file) REFERENCES files(path)
            );
            
            CREATE TABLE IF NOT EXISTS calls (
                id INTEGER PRIMARY KEY,
                file TEXT,
                caller TEXT,
                callee TEXT,
                line INTEGER,
                FOREIGN KEY (file) REFERENCES files(path)
            );
            
            CREATE INDEX IF NOT EXISTS idx_imports_file ON imports(file);
            CREATE INDEX IF NOT EXISTS idx_imports_module ON imports(module);
            CREATE INDEX IF NOT EXISTS idx_functions_file ON functions(file);
            CREATE INDEX IF NOT EXISTS idx_calls_file ON calls(file);
            CREATE INDEX IF NOT EXISTS idx_calls_callee ON calls(callee);
        """)
        self.conn.commit()
    
    def index_file(self, parsed: ParsedFile):
        """Store parsed file data."""
        self.conn.execute(
            "INSERT OR REPLACE INTO files (path) VALUES (?)",
            (parsed.path,)
        )
        
        # Clear old data for this file
        for table in ['imports', 'functions', 'classes', 'calls']:
            self.conn.execute(f"DELETE FROM {table} WHERE file = ?", (parsed.path,))
        
        # Insert new data
        for imp in parsed.imports:
            self.conn.execute(
                "INSERT INTO imports (file, module, name, is_from) VALUES (?, ?, ?, ?)",
                (parsed.path, imp['module'], imp['name'], int(imp['is_from']))
            )
        
        for func in parsed.functions:
            self.conn.execute(
                "INSERT INTO functions (file, name, line, args, docstring) VALUES (?, ?, ?, ?, ?)",
                (parsed.path, func['name'], func['line'], ','.join(func['args']), func['docstring'])
            )
        
        for cls in parsed.classes:
            self.conn.execute(
                "INSERT INTO classes (file, name, line, bases, docstring) VALUES (?, ?, ?, ?, ?)",
                (parsed.path, cls['name'], cls['line'], ','.join(cls['bases']), cls['docstring'])
            )
        
        for call in parsed.calls:
            self.conn.execute(
                "INSERT INTO calls (file, caller, callee, line) VALUES (?, ?, ?, ?)",
                (parsed.path, call['caller'], call['callee'], call['line'])
            )
        
        self.conn.commit()
    
    def index_directory(self, directory: Path, pattern: str = "*.py") -> int:
        """Index all matching files in a directory."""
        parser = SimpleParser()
        count = 0
        
        for file_path in directory.rglob(pattern):
            parsed = parser.parse(file_path)
            if parsed:
                self.index_file(parsed)
                count += 1
        
        return count
    
    def get_imports_from(self, file_path: str) -> List[Dict]:
        """What does this file import?"""
        cursor = self.conn.execute(
            "SELECT module, name, is_from FROM imports WHERE file = ?",
            (file_path,)
        )
        return [dict(row) for row in cursor.fetchall()]
    
    def get_imports_to(self, module: str) -> List[Dict]:
        """Who imports this module?"""
        cursor = self.conn.execute(
            "SELECT file, name FROM imports WHERE module = ?",
            (module,)
        )
        return [dict(row) for row in cursor.fetchall()]
    
    def get_functions(self, file_path: str) -> List[Dict]:
        """Get functions defined in a file."""
        cursor = self.conn.execute(
            "SELECT name, line, args, docstring FROM functions WHERE file = ?",
            (file_path,)
        )
        return [dict(row) for row in cursor.fetchall()]
    
    def get_callers(self, function_name: str) -> List[Dict]:
        """Who calls this function?"""
        cursor = self.conn.execute(
            "SELECT file, caller, line FROM calls WHERE callee = ?",
            (function_name,)
        )
        return [dict(row) for row in cursor.fetchall()]
    
    def get_callees(self, file_path: str) -> List[Dict]:
        """What does this file call?"""
        cursor = self.conn.execute(
            "SELECT caller, callee, line FROM calls WHERE file = ?",
            (file_path,)
        )
        return [dict(row) for row in cursor.fetchall()]
    
    def get_stats(self) -> Dict:
        """Database statistics."""
        stats = {}
        for table in ['files', 'imports', 'functions', 'classes', 'calls']:
            cursor = self.conn.execute(f"SELECT COUNT(*) as count FROM {table}")
            stats[table] = cursor.fetchone()['count']
        return stats
    
    def close(self):
        self.conn.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()


# CLI for indexing
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="ACIE v2 - Simple Code Indexer")
    parser.add_argument("command", choices=["index", "stats", "query"])
    parser.add_argument("--db", default="acie_v2.db", help="Database path")
    parser.add_argument("--dir", help="Directory to index")
    parser.add_argument("--file", help="File to query")
    
    args = parser.parse_args()
    
    db_path = Path(args.db)
    
    if args.command == "index":
        if not args.dir:
            print("Usage: python acie_v2.py index --dir <directory>")
            exit(1)
        
        with ACIEStoreV2(db_path) as store:
            count = store.index_directory(Path(args.dir))
            print(f"Indexed {count} files")
            print(f"Stats: {store.get_stats()}")
    
    elif args.command == "stats":
        with ACIEStoreV2(db_path) as store:
            print(f"Stats: {store.get_stats()}")
    
    elif args.command == "query":
        if not args.file:
            print("Usage: python acie_v2.py query --file <file_path>")
            exit(1)
        
        with ACIEStoreV2(db_path) as store:
            print(f"\nImports from {args.file}:")
            for imp in store.get_imports_from(args.file):
                print(f"  {imp['module']}.{imp['name']}")
            
            print(f"\nFunctions in {args.file}:")
            for func in store.get_functions(args.file):
                print(f"  {func['name']}({func['args']})")
            
            print(f"\nCalls from {args.file}:")
            for call in store.get_callees(args.file):
                print(f"  {call['caller']} -> {call['callee']}")