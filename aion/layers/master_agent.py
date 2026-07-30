"""
Layer 3: Master Agent

The Master Agent is the Caretaker of the entire codebase. It acts as the
Architect, Librarian, and Quality Assurer with three core responsibilities:

1. Blueprint Generation — Parse the codebase into a Living System Map
2. Architectural Decision Records (ADRs) — Document why decisions were made
3. Drift Detection — Compare current code against the Blueprint and flag changes
"""

import ast
import hashlib
import json
import logging
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ============================================================================
# Data Models
# ============================================================================


class NodeType(str, Enum):
    """Types of nodes in the Blueprint AST."""

    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    IMPORT = "import"
    VARIABLE = "variable"


@dataclass
class BlueprintNode:
    """A single node in the Blueprint."""

    id: str
    node_type: NodeType
    name: str
    file_path: str
    line_start: int
    line_end: int
    signature: Optional[str] = None
    docstring: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    children: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "node_type": self.node_type.value,
            "name": self.name,
            "file_path": self.file_path,
            "line_start": self.line_start,
            "line_end": self.line_end,
            "signature": self.signature,
            "docstring": self.docstring,
            "dependencies": self.dependencies,
            "children": self.children,
            "metadata": self.metadata,
        }


class Blueprint(BaseModel):
    """The Living System Map of the codebase."""

    id: str = Field(default_factory=lambda: hashlib.sha256(datetime.now().isoformat().encode()).hexdigest()[:16])
    version: str = "1.0.0"
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    source: str = "generated"  # generated, reverse_engineered, scaffolded
    nodes: Dict[str, BlueprintNode] = Field(default_factory=dict)
    entry_points: List[str] = Field(default_factory=list)
    dependencies: Dict[str, List[str]] = Field(default_factory=dict)

    class Config:
        arbitrary_types_allowed = True

    def add_node(self, node: BlueprintNode) -> None:
        """Add a node to the Blueprint."""
        self.nodes[node.id] = node
        self.updated_at = datetime.now()

    def get_node(self, node_id: str) -> Optional[BlueprintNode]:
        """Get a node by ID."""
        return self.nodes.get(node_id)

    def remove_node(self, node_id: str) -> None:
        """Remove a node from the Blueprint."""
        if node_id in self.nodes:
            del self.nodes[node_id]
            self.updated_at = datetime.now()

    def to_markdown(self) -> str:
        """Export Blueprint as Markdown."""
        lines = [
            "# Aion Blueprint",
            "",
            f"**Version:** {self.version}",
            f"**Created:** {self.created_at.isoformat()}",
            f"**Updated:** {self.updated_at.isoformat()}",
            f"**Source:** {self.source}",
            "",
            "## Entry Points",
            "",
        ]

        if self.entry_points:
            for ep in self.entry_points:
                lines.append(f"- `{ep}`")
        else:
            lines.append("*No entry points identified*")

        lines.extend(["", "## Modules", ""])

        # Group nodes by file
        files: Dict[str, List[BlueprintNode]] = {}
        for node in self.nodes.values():
            if node.node_type == NodeType.MODULE:
                files[node.file_path] = []
            elif node.file_path not in files:
                files[node.file_path] = []
            files[node.file_path].append(node)

        for file_path, nodes in sorted(files.items()):
            lines.append(f"### `{file_path}`")
            lines.append("")
            for node in sorted(nodes, key=lambda n: n.line_start):
                sig = node.signature or ""
                lines.append(f"- **{node.node_type.value}** `{node.name}{sig}` (lines {node.line_start}-{node.line_end})")
                if node.docstring:
                    lines.append(f"  > {node.docstring[:100]}...")
            lines.append("")

        return "\n".join(lines)


class ADRStatus(str, Enum):
    """Status of an Architectural Decision Record."""

    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"


class ADR(BaseModel):
    """Architectural Decision Record."""

    id: str
    title: str
    status: ADRStatus = ADRStatus.PROPOSED
    context: str
    decision: str
    alternatives: str
    outcome: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    conflicts_with: List[str] = Field(default_factory=list)

    def to_markdown(self) -> str:
        """Export ADR as Markdown."""
        return f"""# ADR-{self.id}: {self.title}

**Status:** {self.status.value}
**Date:** {self.timestamp.isoformat()}

## Context

{self.context}

## Decision

{self.decision}

## Alternatives Considered

{self.alternatives}

## Outcome

{self.outcome or "*Pending*"}

## Conflicts

{", ".join(self.conflicts_with) if self.conflicts_with else "*None*"}
"""


class DriftSeverity(str, Enum):
    """Severity levels for drift detection."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass
class DriftReport:
    """Report of detected drift between codebase and Blueprint."""

    drifted_files: List[str]
    severity: DriftSeverity
    description: str
    suggested_action: str
    timestamp: datetime = field(default_factory=datetime.now)

    def to_markdown(self) -> str:
        """Export drift report as Markdown."""
        return f"""# Drift Report

**Generated:** {self.timestamp.isoformat()}
**Severity:** {self.severity.value}

## Description

{self.description}

## Affected Files

{chr(10).join(f'- `{f}`' for f in self.drifted_files)}

## Suggested Action

{self.suggested_action}
"""


# ============================================================================
# LAYER 3: Master Agent - Blueprint Generator
# ============================================================================


class BlueprintGenerator:
    """
    Generates and maintains the Living System Map (Blueprint) of the codebase.

    Uses Python's ast module to parse code and extract structure information.
    """

    def __init__(self, db_path: Optional[Path] = None):
        """
        Initialize the Blueprint Generator.

        Args:
            db_path: Path to SQLite database for storing Blueprints.
                     If None, uses in-memory storage only.
        """
        self.db_path = db_path
        self._blueprint: Optional[Blueprint] = None
        if db_path:
            self._init_database()

    def _init_database(self) -> None:
        """Initialize SQLite database tables for Blueprint storage."""
        if not self.db_path:
            return

        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS blueprint_nodes (
                id TEXT PRIMARY KEY,
                node_type TEXT NOT NULL,
                name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                line_start INTEGER NOT NULL,
                line_end INTEGER NOT NULL,
                signature TEXT,
                docstring TEXT,
                dependencies TEXT,
                children TEXT,
                metadata TEXT,
                blueprint_id TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS blueprints (
                id TEXT PRIMARY KEY,
                version TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL,
                updated_at TIMESTAMP NOT NULL,
                source TEXT NOT NULL,
                entry_points TEXT,
                dependencies TEXT,
                exported_md_path TEXT
            )
        """)

        conn.commit()
        conn.close()

    def _generate_node_id(self, node_type: NodeType, name: str, file_path: str) -> str:
        """Generate a unique ID for a Blueprint node."""
        content = f"{node_type.value}:{name}:{file_path}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def _parse_file(self, file_path: Path, codebase_path: Path) -> List[BlueprintNode]:
        """
        Parse a single Python file and extract Blueprint nodes.

        Args:
            file_path: Path to the Python file
            codebase_path: Root path of the codebase for relative paths

        Returns:
            List of BlueprintNode objects
        """
        nodes: List[BlueprintNode] = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()
        except Exception as e:
            logger.warning(f"Could not read {file_path}: {e}")
            return nodes

        try:
            tree = ast.parse(source, filename=str(file_path))
        except SyntaxError as e:
            logger.warning(f"Syntax error in {file_path}: {e}")
            return nodes

        rel_path = str(file_path.relative_to(codebase_path))

        # Add module node
        module_id = self._generate_node_id(NodeType.MODULE, file_path.stem, rel_path)
        module_node = BlueprintNode(
            id=module_id,
            node_type=NodeType.MODULE,
            name=file_path.stem,
            file_path=rel_path,
            line_start=1,
            line_end=len(source.splitlines()),
            docstring=ast.get_docstring(tree),
        )
        nodes.append(module_node)

        # Walk the AST to find classes, functions, imports
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                class_id = self._generate_node_id(NodeType.CLASS, node.name, rel_path)
                class_node = BlueprintNode(
                    id=class_id,
                    node_type=NodeType.CLASS,
                    name=node.name,
                    file_path=rel_path,
                    line_start=node.lineno,
                    line_end=node.end_lineno or node.lineno,
                    signature=f"({', '.join(arg.arg for arg in node.bases)})",
                    docstring=ast.get_docstring(node),
                    children=[
                        self._generate_node_id(NodeType.METHOD, m.name, rel_path)
                        for m in node.body
                        if isinstance(m, ast.FunctionDef)
                    ],
                )
                nodes.append(class_node)

            elif isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                # Skip methods (they're handled as part of classes)
                func_type = NodeType.METHOD if any(
                    isinstance(parent, ast.ClassDef) for parent in []
                ) else NodeType.FUNCTION

                # Simple heuristic: if first arg is 'self' or 'cls', it's a method
                args = node.args
                is_method = len(args.args) > 0 and args.args[0].arg in ("self", "cls")

                if is_method:
                    func_type = NodeType.METHOD

                func_id = self._generate_node_id(func_type, node.name, rel_path)
                func_node = BlueprintNode(
                    id=func_id,
                    node_type=func_type,
                    name=node.name,
                    file_path=rel_path,
                    line_start=node.lineno,
                    line_end=node.end_lineno or node.lineno,
                    signature=f"({', '.join(arg.arg for arg in node.args.args)})",
                    docstring=ast.get_docstring(node),
                )
                nodes.append(func_node)

            elif isinstance(node, ast.Import):
                for alias in node.names:
                    import_id = self._generate_node_id(NodeType.IMPORT, alias.name, rel_path)
                    import_node = BlueprintNode(
                        id=import_id,
                        node_type=NodeType.IMPORT,
                        name=alias.name,
                        file_path=rel_path,
                        line_start=node.lineno,
                        line_end=node.lineno,
                        metadata={"asname": alias.asname},
                    )
                    nodes.append(import_node)

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    import_id = self._generate_node_id(NodeType.IMPORT, node.module, rel_path)
                    import_node = BlueprintNode(
                        id=import_id,
                        node_type=NodeType.IMPORT,
                        name=node.module,
                        file_path=rel_path,
                        line_start=node.lineno,
                        line_end=node.lineno,
                        metadata={
                            "names": [alias.name for alias in node.names],
                            "level": node.level,
                        },
                    )
                    nodes.append(import_node)

        return nodes

    def blueprint_generate(self, codebase_path: str) -> Blueprint:
        """
        Generate a complete Blueprint from a codebase.

        Args:
            codebase_path: Path to the root of the codebase

        Returns:
            Complete Blueprint object
        """
        codebase = Path(codebase_path)
        if not codebase.exists():
            raise ValueError(f"Codebase path does not exist: {codebase_path}")

        blueprint = Blueprint(source="generated")
        all_nodes: List[BlueprintNode] = []

        # Find all Python files
        py_files = list(codebase.rglob("*.py"))

        # Exclude common non-source directories
        exclude_dirs = {"__pycache__", ".git", "venv", ".venv", "node_modules", "build", "dist"}
        py_files = [f for f in py_files if not any(d in f.parts for d in exclude_dirs)]

        logger.info(f"Found {len(py_files)} Python files to parse")

        for py_file in py_files:
            nodes = self._parse_file(py_file, codebase)
            all_nodes.extend(nodes)

        # Add all nodes to blueprint
        for node in all_nodes:
            blueprint.add_node(node)

        # Identify entry points
        entry_points = self._identify_entry_points(codebase, all_nodes)
        blueprint.entry_points = entry_points

        # Build dependency graph
        blueprint.dependencies = self._build_dependency_graph(all_nodes)

        self._blueprint = blueprint

        # Save to database if configured
        if self.db_path:
            self._save_blueprint(blueprint)

        # Export to Markdown
        export_path = codebase / "blueprint.md"
        export_path.write_text(blueprint.to_markdown())
        logger.info(f"Blueprint exported to {export_path}")

        return blueprint

    def _identify_entry_points(self, codebase: Path, nodes: List[BlueprintNode]) -> List[str]:
        """Identify likely entry points in the codebase."""
        entry_points = []

        # Look for __main__.py files
        main_files = [n.file_path for n in nodes if n.file_path.endswith("__main__.py")]
        entry_points.extend(main_files)

        # Look for files with if __name__ == "__main__"
        # This would require parsing, so we'll use a simpler heuristic
        potential_mains = [n.file_path for n in nodes if n.node_type == NodeType.MODULE]
        for file_path in potential_mains:
            full_path = codebase / file_path
            if full_path.exists():
                try:
                    content = full_path.read_text()
                    if '__name__ == "__main__"' in content or "__name__=='__main__'" in content:
                        if file_path not in entry_points:
                            entry_points.append(file_path)
                except Exception:
                    pass

        return entry_points

    def _build_dependency_graph(self, nodes: List[BlueprintNode]) -> Dict[str, List[str]]:
        """Build a dependency graph from Blueprint nodes."""
        graph: Dict[str, List[str]] = {}

        for node in nodes:
            if node.node_type == NodeType.IMPORT:
                if node.file_path not in graph:
                    graph[node.file_path] = []
                graph[node.file_path].append(node.name)

        return graph

    def blueprint_update(self, changed_file: str) -> Blueprint:
        """
        Update the Blueprint when a file changes.

        Args:
            changed_file: Path to the changed file (relative to codebase)

        Returns:
            Updated Blueprint object
        """
        if not self._blueprint:
            raise RuntimeError("No existing Blueprint to update. Run blueprint_generate first.")

        changed_path = Path(changed_file)
        if not changed_path.exists():
            # File was deleted - remove its nodes
            nodes_to_remove = [
                node_id
                for node_id, node in self._blueprint.nodes.items()
                if node.file_path == str(changed_file)
            ]
            for node_id in nodes_to_remove:
                self._blueprint.remove_node(node_id)
            logger.info(f"Removed nodes for deleted file: {changed_file}")
        else:
            # File was modified - re-parse it
            # Find the codebase root (tricky without storing it)
            # For now, assume we can find it from existing nodes
            existing_paths = [Path(n.file_path) for n in self._blueprint.nodes.values()]
            if existing_paths:
                # Heuristic: find common parent
                codebase = existing_paths[0].parent
                while not all(p.is_relative_to(codebase) for p in existing_paths):
                    codebase = codebase.parent

                nodes = self._parse_file(changed_path, codebase)

                # Remove old nodes for this file
                nodes_to_remove = [
                    node_id
                    for node_id, node in self._blueprint.nodes.items()
                    if node.file_path == str(changed_file)
                ]
                for node_id in nodes_to_remove:
                    self._blueprint.remove_node(node_id)

                # Add new nodes
                for node in nodes:
                    self._blueprint.add_node(node)

        self._blueprint.updated_at = datetime.now()

        # Save and export
        if self.db_path:
            self._save_blueprint(self._blueprint)

        return self._blueprint

    def _save_blueprint(self, blueprint: Blueprint) -> None:
        """Save Blueprint to SQLite database."""
        if not self.db_path:
            return

        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        # Save blueprint metadata
        cursor.execute(
            """
            INSERT OR REPLACE INTO blueprints
            (id, version, created_at, updated_at, source, entry_points, dependencies)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
            (
                blueprint.id,
                blueprint.version,
                blueprint.created_at.isoformat(),
                blueprint.updated_at.isoformat(),
                blueprint.source,
                json.dumps(blueprint.entry_points),
                json.dumps(blueprint.dependencies),
            ),
        )

        # Save nodes
        for node in blueprint.nodes.values():
            cursor.execute(
                """
                INSERT OR REPLACE INTO blueprint_nodes
                (id, node_type, name, file_path, line_start, line_end,
                 signature, docstring, dependencies, children, metadata, blueprint_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    node.id,
                    node.node_type.value,
                    node.name,
                    node.file_path,
                    node.line_start,
                    node.line_end,
                    node.signature,
                    node.docstring,
                    json.dumps(node.dependencies),
                    json.dumps(node.children),
                    json.dumps(node.metadata),
                    blueprint.id,
                ),
            )

        conn.commit()
        conn.close()

    def get_current_blueprint(self) -> Optional[Blueprint]:
        """Get the current Blueprint."""
        return self._blueprint


# ============================================================================
# LAYER 3: Master Agent - ADR Manager
# ============================================================================


class ADRManager:
    """
    Manages Architectural Decision Records (ADRs).

    Stores ADRs in SQLite and exports them as Markdown files.
    """

    def __init__(self, db_path: Optional[Path] = None, workspace_path: Optional[Path] = None):
        """
        Initialize the ADR Manager.

        Args:
            db_path: Path to SQLite database
            workspace_path: Path to workspace for exporting ADRs
        """
        self.db_path = db_path
        self.workspace_path = workspace_path or Path.cwd()
        self.adr_dir = self.workspace_path / "adr"

        if db_path:
            self._init_database()

    def _init_database(self) -> None:
        """Initialize SQLite database tables for ADR storage."""
        if not self.db_path:
            return

        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS adrs (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                status TEXT NOT NULL,
                context TEXT NOT NULL,
                decision TEXT NOT NULL,
                alternatives TEXT NOT NULL,
                outcome TEXT,
                timestamp TIMESTAMP NOT NULL,
                conflicts_with TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create FTS5 virtual table for search
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS adrs_fts USING fts5(
                title, context, decision, alternatives, outcome,
                content='adrs',
                content_rowid='rowid'
            )
        """)

        # Triggers to keep FTS index in sync
        cursor.execute("""
            CREATE TRIGGER IF NOT EXISTS adrs_ai AFTER INSERT ON adrs BEGIN
                INSERT INTO adrs_fts(rowid, title, context, decision, alternatives, outcome)
                VALUES (new.rowid, new.title, new.context, new.decision, new.alternatives, new.outcome);
            END
        """)

        conn.commit()
        conn.close()

    def _generate_adr_id(self) -> str:
        """Generate a unique ADR ID."""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"{timestamp}"

    def adr_create(
        self,
        title: str,
        context: str,
        decision: str,
        alternatives: str,
        outcome: Optional[str] = None,
    ) -> ADR:
        """
        Create a new Architectural Decision Record.

        Args:
            title: Short title for the ADR
            context: Background and problem statement
            decision: The decision made
            alternatives: Other options considered
            outcome: Result of the decision (optional)

        Returns:
            Created ADR object
        """
        adr_id = self._generate_adr_id()

        # Check for conflicts before creating
        conflicts = self.adr_conflict_check(decision)

        adr = ADR(
            id=adr_id,
            title=title,
            status=ADRStatus.ACCEPTED,
            context=context,
            decision=decision,
            alternatives=alternatives,
            outcome=outcome,
            conflicts_with=[c.id for c in conflicts],
        )

        # Save to database
        if self.db_path:
            self._save_adr(adr)

        # Export to Markdown
        self._export_adr(adr)

        logger.info(f"Created ADR-{adr_id}: {title}")
        return adr

    def _save_adr(self, adr: ADR) -> None:
        """Save ADR to SQLite database."""
        if not self.db_path:
            return

        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT OR REPLACE INTO adrs
            (id, title, status, context, decision, alternatives, outcome, timestamp, conflicts_with)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                adr.id,
                adr.title,
                adr.status.value,
                adr.context,
                adr.decision,
                adr.alternatives,
                adr.outcome,
                adr.timestamp.isoformat(),
                json.dumps(adr.conflicts_with),
            ),
        )

        conn.commit()
        conn.close()

    def _export_adr(self, adr: ADR) -> None:
        """Export ADR as Markdown file."""
        self.adr_dir.mkdir(parents=True, exist_ok=True)

        slug = adr.title.lower().replace(" ", "-").replace("_", "-")[:50]
        filename = f"ADR-{adr.id}-{slug}.md"
        filepath = self.adr_dir / filename

        filepath.write_text(adr.to_markdown())
        logger.debug(f"Exported ADR to {filepath}")

    def adr_search(self, query: str) -> List[ADR]:
        """
        Search ADRs using FTS5.

        Args:
            query: Search query string

        Returns:
            List of matching ADR objects
        """
        if not self.db_path:
            return []

        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        # Use FTS5 search
        cursor.execute(
            """
            SELECT a.id, a.title, a.status, a.context, a.decision, a.alternatives,
                   a.outcome, a.timestamp, a.conflicts_with
            FROM adrs a
            JOIN adrs_fts fts ON a.rowid = fts.rowid
            WHERE adrs_fts MATCH ?
        """,
            (query,),
        )

        results = []
        for row in cursor.fetchall():
            adr = ADR(
                id=row[0],
                title=row[1],
                status=ADRStatus(row[2]),
                context=row[3],
                decision=row[4],
                alternatives=row[5],
                outcome=row[6],
                timestamp=datetime.fromisoformat(row[7]),
                conflicts_with=json.loads(row[8]) if row[8] else [],
            )
            results.append(adr)

        conn.close()
        return results

    def adr_conflict_check(self, new_decision: str) -> List[ADR]:
        """
        Check if a new decision conflicts with existing ADRs.

        Args:
            new_decision: The proposed decision text

        Returns:
            List of conflicting ADRs
        """
        # Simple keyword-based conflict detection
        # In production, this would use LLM-based semantic analysis
        conflicts = []

        keywords = set(new_decision.lower().split())
        stop_words = {"the", "a", "an", "to", "for", "of", "in", "on", "with", "and", "or", "not"}
        keywords -= stop_words

        if not self.db_path:
            return conflicts

        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        # Get all accepted ADRs
        cursor.execute("SELECT id, title, decision FROM adrs WHERE status = ?", (ADRStatus.ACCEPTED.value,))

        for row in cursor.fetchall():
            adr_id, title, decision = row
            existing_keywords = set(decision.lower().split()) - stop_words

            # Check for significant overlap
            overlap = keywords & existing_keywords
            if len(overlap) >= 3:  # Threshold for conflict
                # Load full ADR
                adr = self.adr_search(title)[0] if self.adr_search(title) else None
                if adr:
                    conflicts.append(adr)

        conn.close()
        return conflicts

    def get_all_adrs(self) -> List[ADR]:
        """Get all ADRs from the database."""
        if not self.db_path:
            return []

        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM adrs ORDER BY timestamp DESC")

        results = []
        for row in cursor.fetchall():
            adr = ADR(
                id=row[0],
                title=row[1],
                status=ADRStatus(row[2]),
                context=row[3],
                decision=row[4],
                alternatives=row[5],
                outcome=row[6],
                timestamp=datetime.fromisoformat(row[7]),
                conflicts_with=json.loads(row[8]) if row[8] else [],
            )
            results.append(adr)

        conn.close()
        return results


# ============================================================================
# LAYER 3: Master Agent - Drift Detector
# ============================================================================


class DriftDetector:
    """
    Detects drift between the current codebase state and the stored Blueprint.

    Flags changes that don't have corresponding ADRs and assigns severity levels.
    """

    def __init__(
        self,
        blueprint_generator: BlueprintGenerator,
        adr_manager: Optional[ADRManager] = None,
        memory_db_path: Optional[Path] = None,
    ):
        """
        Initialize the Drift Detector.

        Args:
            blueprint_generator: BlueprintGenerator instance
            adr_manager: Optional ADRManager for conflict checking
            memory_db_path: Path to memory database for logging warnings
        """
        self.blueprint_generator = blueprint_generator
        self.adr_manager = adr_manager
        self.memory_db_path = memory_db_path

    def drift_detect(self, codebase_path: str) -> DriftReport:
        """
        Detect drift between codebase and stored Blueprint.

        Args:
            codebase_path: Path to the codebase

        Returns:
            DriftReport with findings
        """
        current_blueprint = self.blueprint_generator.get_current_blueprint()
        if not current_blueprint:
            return DriftReport(
                drifted_files=[],
                severity=DriftSeverity.LOW,
                description="No existing Blueprint to compare against",
                suggested_action="Run blueprint_generate first",
            )

        # Re-generate blueprint from current code
        new_blueprint = self.blueprint_generator.blueprint_generate(codebase_path)

        # Compare the two blueprints
        drifted_files = self._compare_blueprints(current_blueprint, new_blueprint)

        if not drifted_files:
            return DriftReport(
                drifted_files=[],
                severity=DriftSeverity.LOW,
                description="No drift detected - codebase matches Blueprint",
                suggested_action="No action required",
            )

        # Determine severity
        severity = self._assess_severity(drifted_files, current_blueprint)

        # Generate description and suggested action
        description = self._generate_description(drifted_files, severity)
        suggested_action = self._generate_suggested_action(severity, drifted_files)

        report = DriftReport(
            drifted_files=drifted_files,
            severity=severity,
            description=description,
            suggested_action=suggested_action,
        )

        # Log CRITICAL drift to memory
        if severity == DriftSeverity.CRITICAL:
            self._log_critical_drift(report)

        # Export report
        export_path = Path(codebase_path) / "drift_report.md"
        export_path.write_text(report.to_markdown())

        return report

    def _compare_blueprints(self, old: Blueprint, new: Blueprint) -> List[str]:
        """Compare two Blueprints and return list of drifted files."""
        drifted = set()

        old_files = {node.file_path for node in old.nodes.values() if node.node_type == NodeType.MODULE}
        new_files = {node.file_path for node in new.nodes.values() if node.node_type == NodeType.MODULE}

        # Files added
        drifted.update(new_files - old_files)

        # Files removed
        drifted.update(old_files - new_files)

        # Files modified (check node hashes or signatures)
        common_files = old_files & new_files
        for file_path in common_files:
            old_nodes = [n for n in old.nodes.values() if n.file_path == file_path]
            new_nodes = [n for n in new.nodes.values() if n.file_path == file_path]

            # Simple comparison: check if node count or signatures changed
            if len(old_nodes) != len(new_nodes):
                drifted.add(file_path)
            else:
                old_sigs = {(n.name, n.signature) for n in old_nodes}
                new_sigs = {(n.name, n.signature) for n in new_nodes}
                if old_sigs != new_sigs:
                    drifted.add(file_path)

        return list(drifted)

    def _assess_severity(self, drifted_files: List[str], blueprint: Blueprint) -> DriftSeverity:
        """Assess the severity of detected drift."""
        if not drifted_files:
            return DriftSeverity.LOW

        # Check what kind of files changed
        critical_patterns = ["__main__.py", "config.py", "schema.py", "base.py"]
        high_patterns = ["provider", "manager", "service", "handler"]

        for file_path in drifted_files:
            # CRITICAL: Core architectural files
            if any(pattern in file_path for pattern in critical_patterns):
                return DriftSeverity.CRITICAL

            # HIGH: Core infrastructure files
            if any(pattern in file_path for pattern in high_patterns):
                return DriftSeverity.HIGH

        # Check if new dependencies were added (would be in imports)
        for file_path in drifted_files:
            nodes = [n for n in blueprint.nodes.values() if n.file_path == file_path]
            for node in nodes:
                if node.node_type == NodeType.IMPORT:
                    # New import could mean new dependency
                    return DriftSeverity.HIGH

        # MEDIUM: Function signature changes
        # (detected by node count changes)
        if len(drifted_files) > 0:
            return DriftSeverity.MEDIUM

        # LOW: Cosmetic changes
        return DriftSeverity.LOW

    def _generate_description(self, drifted_files: List[str], severity: DriftSeverity) -> str:
        """Generate plain-English description of drift."""
        count = len(drifted_files)

        severity_desc = {
            DriftSeverity.LOW: "minor",
            DriftSeverity.MEDIUM: "moderate",
            DriftSeverity.HIGH: "significant",
            DriftSeverity.CRITICAL: "critical",
        }

        if count == 1:
            return f"A {severity_desc[severity]} change was detected in 1 file without a corresponding ADR."
        else:
            return f"{severity_desc[severity].capitalize()} changes were detected in {count} files without corresponding ADRs."

    def _generate_suggested_action(self, severity: DriftSeverity, drifted_files: List[str]) -> str:
        """Generate suggested action based on severity."""
        actions = {
            DriftSeverity.LOW: "Review changes and create an ADR if this was intentional.",
            DriftSeverity.MEDIUM: "Review function signature changes and ensure backward compatibility.",
            DriftSeverity.HIGH: "Immediately review new dependencies and architectural changes. Create ADRs.",
            DriftSeverity.CRITICAL: "URGENT: Critical architectural drift detected. Halt merges and conduct full review.",
        }
        return actions[severity]

    def _log_critical_drift(self, report: DriftReport) -> None:
        """Log CRITICAL drift to Layer 1 memory."""
        if not self.memory_db_path:
            logger.warning("CRITICAL drift detected but no memory database configured")
            return

        try:
            conn = sqlite3.connect(str(self.memory_db_path))
            cursor = conn.cursor()

            cursor.execute(
                """
                INSERT INTO memory_entries (action_type, description, timestamp)
                VALUES (?, ?, ?)
            """,
                (
                    "CRITICAL_DRIFT",
                    f"Critical drift detected: {report.description}",
                    datetime.now().isoformat(),
                ),
            )

            conn.commit()
            conn.close()
            logger.warning(f"Logged CRITICAL drift to memory: {report.description}")
        except Exception as e:
            logger.error(f"Failed to log critical drift to memory: {e}")
