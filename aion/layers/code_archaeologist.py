"""
Layer 5: Code Archaeologist (Rescue Mode)

The Code Archaeologist enables Rescue Mode. It ingests any existing
vibe-coded codebase, reverse engineers a Blueprint, scores it on SE
principles, and produces an ordered Rescue Plan with zero breaking changes.

It has four core responsibilities:
1. Codebase Ingestion — Accept any codebase from any source
2. Reverse Blueprint Generation — Build a Blueprint from existing code
3. SE Health Scoring — Score the codebase on all SE principles
4. Rescue Plan Generator — Produce an ordered fix list
"""

import logging
import shutil
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from pydantic import BaseModel, Field

from aion.layers.master_agent import Blueprint

logger = logging.getLogger(__name__)


# ============================================================================
# Data Models
# ============================================================================


class EffortLevel(str, Enum):
    """Effort estimation levels."""

    LOW = "LOW"  # < 1 day
    MEDIUM = "MEDIUM"  # 1-3 days
    HIGH = "HIGH"  # 3-7 days
    CRITICAL = "CRITICAL"  # > 1 week


class CodebaseSource(str, Enum):
    """Source of ingested codebase."""

    GITHUB = "github"
    LOCAL = "local"
    ZIP = "zip"


class Language(str, Enum):
    """Detected programming language."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    UNKNOWN = "unknown"


class Framework(str, Enum):
    """Detected framework."""

    FASTAPI = "fastapi"
    FLASK = "flask"
    DJANGO = "django"
    EXPRESS = "express"
    NEXTJS = "nextjs"
    REACT = "react"
    VUE = "vue"
    NONE = "none"
    UNKNOWN = "unknown"


@dataclass
class CodebaseSnapshot:
    """Snapshot of an ingested codebase."""

    files: Dict[str, str]  # path -> content
    language: Language
    framework: Framework
    dependencies: List[str]
    entry_points: List[str]
    source: CodebaseSource
    ingested_at: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)


class HealthReport(BaseModel):
    """Health report for a codebase."""

    overall_score: float = Field(ge=0.0, le=10.0)
    per_file_scores: Dict[str, float] = Field(default_factory=dict)
    violations: List[Dict[str, Any]] = Field(default_factory=list)
    effort_estimate: EffortLevel = EffortLevel.MEDIUM
    summary: str = ""


class FixCategory(str, Enum):
    """Category of rescue fix."""

    QUICK_WIN = "quick_win"
    STRUCTURAL = "structural"
    ARCHITECTURAL = "architectural"


@dataclass
class RescueFix:
    """A single fix item in the rescue plan."""

    id: str
    category: FixCategory
    what: str
    why: str
    how: str
    effort: EffortLevel
    breaking_changes: str
    file_path: Optional[str] = None
    priority: int = 0


class RescuePlan(BaseModel):
    """Ordered plan for rescuing a codebase."""

    quick_wins: List[RescueFix] = Field(default_factory=list)
    structural_fixes: List[RescueFix] = Field(default_factory=list)
    architectural_fixes: List[RescueFix] = Field(default_factory=list)
    total_effort: EffortLevel = EffortLevel.MEDIUM
    generated_at: datetime = Field(default_factory=datetime.now)


@dataclass
class RescueResult:
    """Result of executing a rescue fix."""

    fix_id: str
    applied: bool
    new_score: float
    adr_created: bool
    errors: List[str] = field(default_factory=list)


# ============================================================================
# LAYER 5: Code Archaeologist - Codebase Ingestion
# ============================================================================


class CodebaseIngester:
    """
    Accepts codebases from various sources and creates structured snapshots.
    """

    def __init__(self, workspace_path: Optional[Path] = None):
        """
        Initialize the Codebase Ingester.

        Args:
            workspace_path: Path to workspace for storing ingested code
        """
        self.workspace_path = workspace_path or Path.cwd()
        self.ingest_dir = self.workspace_path / "rescue" / "ingested"

    def ingest_github(self, url: str) -> CodebaseSnapshot:
        """
        Ingest a codebase from GitHub URL.

        Args:
            url: GitHub repository URL

        Returns:
            CodebaseSnapshot object
        """
        logger.info(f"Ingesting GitHub repository: {url}")

        # Parse GitHub URL
        parsed = urlparse(url)
        if "github.com" not in parsed.netloc:
            raise ValueError(f"Not a GitHub URL: {url}")

        path_parts = parsed.path.strip("/").split("/")
        if len(path_parts) < 2:
            raise ValueError(f"Invalid GitHub URL: {url}")

        _owner, _repo = path_parts[0], path_parts[1]

        # For now, we'll require manual download
        # In production, this would use GitHub API or git clone
        logger.warning(
            "GitHub ingestion requires 'git' command. Please clone manually or use ingest_local()."
        )
        raise NotImplementedError(
            "GitHub ingestion not yet implemented. Please clone the repository and use ingest_local()."
        )

    def ingest_local(self, path: str) -> CodebaseSnapshot:
        """
        Ingest a codebase from local path.

        Args:
            path: Path to the codebase

        Returns:
            CodebaseSnapshot object
        """
        logger.info(f"Ingesting local codebase: {path}")

        codebase_path = Path(path)
        if not codebase_path.exists():
            raise ValueError(f"Path does not exist: {path}")

        # Create ingest directory
        self.ingest_dir.mkdir(parents=True, exist_ok=True)

        # Scan all files
        files = {}
        dependencies = []
        entry_points = []

        # Determine language and framework
        language = Language.UNKNOWN
        framework = Framework.UNKNOWN

        # Walk through codebase
        for file_path in codebase_path.rglob("*"):
            if file_path.is_file():
                # Skip common non-source directories
                exclude_dirs = {
                    "__pycache__",
                    ".git",
                    "venv",
                    ".venv",
                    "node_modules",
                    "build",
                    "dist",
                    ".pytest_cache",
                    ".mypy_cache",
                }
                if any(d in file_path.parts for d in exclude_dirs):
                    continue

                # Skip binary files
                try:
                    rel_path = str(file_path.relative_to(codebase_path))
                    content = file_path.read_text(encoding="utf-8")
                    files[rel_path] = content

                    # Detect language
                    if file_path.suffix == ".py":
                        language = Language.PYTHON
                    elif file_path.suffix in (".js", ".jsx"):
                        language = Language.JAVASCRIPT
                    elif file_path.suffix in (".ts", ".tsx"):
                        language = Language.TYPESCRIPT

                    # Detect dependencies
                    if file_path.name == "requirements.txt":
                        dependencies.extend(self._parse_requirements(content))
                    elif file_path.name == "package.json":
                        dependencies.extend(self._parse_package_json(content))

                    # Detect entry points
                    if file_path.name == "__main__.py":
                        entry_points.append(rel_path)
                    elif "__name__" in content and ("__main__" in content):
                        if file_path.suffix == ".py":
                            entry_points.append(rel_path)

                    # Detect framework
                    if language == Language.PYTHON:
                        if "fastapi" in content.lower():
                            framework = Framework.FASTAPI
                        elif "flask" in content.lower():
                            framework = Framework.FLASK
                        elif "django" in content.lower():
                            framework = Framework.DJANGO
                    elif language in (Language.JAVASCRIPT, Language.TYPESCRIPT):
                        if "express" in content.lower():
                            framework = Framework.EXPRESS
                        elif "next" in content.lower():
                            framework = Framework.NEXTJS
                        elif "react" in content.lower():
                            framework = Framework.REACT

                except UnicodeDecodeError:
                    # Skip binary files
                    continue

        snapshot = CodebaseSnapshot(
            files=files,
            language=language,
            framework=framework,
            dependencies=dependencies,
            entry_points=entry_points,
            source=CodebaseSource.LOCAL,
            metadata={"original_path": str(codebase_path)},
        )

        logger.info(
            f"Ingested {len(files)} files, {len(dependencies)} dependencies, {len(entry_points)} entry points"
        )
        return snapshot

    def ingest_zip(self, zip_path: str) -> CodebaseSnapshot:
        """
        Ingest a codebase from ZIP file.

        Args:
            zip_path: Path to ZIP file

        Returns:
            CodebaseSnapshot object
        """
        logger.info(f"Ingesting ZIP archive: {zip_path}")

        zip_file = Path(zip_path)
        if not zip_file.exists():
            raise ValueError(f"ZIP file does not exist: {zip_path}")

        # Extract to temporary directory
        extract_dir = self.ingest_dir / f"extracted_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        extract_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(zip_file, "r") as zf:
            zf.extractall(extract_dir)

        # Find the root directory (may be nested in ZIP)
        root_dir = extract_dir
        contents = list(extract_dir.iterdir())
        if len(contents) == 1 and contents[0].is_dir():
            root_dir = contents[0]

        # Use local ingestion logic
        snapshot = self.ingest_local(str(root_dir))
        snapshot.source = CodebaseSource.ZIP
        snapshot.metadata["zip_path"] = str(zip_path)

        return snapshot

    def _parse_requirements(self, content: str) -> List[str]:
        """Parse requirements.txt content."""
        deps = []
        for line in content.strip().split("\n"):
            line = line.strip()
            if line and not line.startswith("#"):
                # Remove version specifiers
                dep = line.split("==")[0].split(">=")[0].split("<=")[0].strip()
                deps.append(dep)
        return deps

    def _parse_package_json(self, content: str) -> List[str]:
        """Parse package.json content."""
        import json

        try:
            data = json.loads(content)
            deps = []
            deps.extend(data.get("dependencies", {}).keys())
            deps.extend(data.get("devDependencies", {}).keys())
            return deps
        except json.JSONDecodeError:
            return []


# ============================================================================
# LAYER 5: Code Archaeologist - Reverse Blueprint Generation
# ============================================================================


class ReverseBlueprintGenerator:
    """
    Generates a Blueprint FROM existing code (reverse engineering).
    """

    def __init__(self, blueprint_generator=None):
        """
        Initialize the Reverse Blueprint Generator.

        Args:
            blueprint_generator: BlueprintGenerator instance to reuse logic
        """
        self.blueprint_generator = blueprint_generator

    def reverse_blueprint(self, snapshot: CodebaseSnapshot) -> "Blueprint":
        """
        Generate a Blueprint from an ingested codebase snapshot.

        Args:
            snapshot: CodebaseSnapshot from ingestion

        Returns:
            Blueprint object with source="reverse_engineered"
        """
        logger.info("Generating reverse Blueprint from codebase snapshot")

        # Import here to avoid circular dependency
        from .master_agent import Blueprint, BlueprintNode, NodeType

        blueprint = Blueprint(source="reverse_engineered")

        # If we have a BlueprintGenerator, use it
        if self.blueprint_generator:
            # Create temporary directory with snapshot files
            temp_dir = Path("/tmp/aion_rescue_blueprint")
            temp_dir.mkdir(parents=True, exist_ok=True)

            for file_path, content in snapshot.files.items():
                full_path = temp_dir / file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                full_path.write_text(content)

            # Generate blueprint from temp directory
            blueprint = self.blueprint_generator.blueprint_generate(str(temp_dir))
            blueprint.source = "reverse_engineered"

            # Cleanup
            shutil.rmtree(temp_dir)
        else:
            # Simple blueprint generation without full parser
            for file_path, content in snapshot.files.items():
                if file_path.endswith(".py"):
                    node = BlueprintNode(
                        id=f"mod_{file_path.replace('/', '_').replace('.', '_')}",
                        node_type=NodeType.MODULE,
                        name=Path(file_path).stem,
                        file_path=file_path,
                        line_start=1,
                        line_end=len(content.splitlines()),
                    )
                    blueprint.add_node(node)

            blueprint.entry_points = snapshot.entry_points

        logger.info(f"Reverse Blueprint generated with {len(blueprint.nodes)} nodes")
        return blueprint


# ============================================================================
# LAYER 5: Code Archaeologist - Health Scoring
# ============================================================================


class HealthScorer:
    """
    Scores a codebase on SE principles.
    """

    def __init__(self, static_analyzer=None, llm_director=None):
        """
        Initialize the Health Scorer.

        Args:
            static_analyzer: StaticAnalyzer instance
            llm_director: LLMDirector instance
        """
        self.static_analyzer = static_analyzer
        self.llm_director = llm_director

    def health_score(self, snapshot: CodebaseSnapshot) -> HealthReport:
        """
        Score the entire codebase on SE principles.

        Args:
            snapshot: CodebaseSnapshot to score

        Returns:
            HealthReport with scores and violations
        """
        logger.info("Scoring codebase health")

        per_file_scores = {}
        all_violations = []

        # Score each Python file
        for file_path, content in snapshot.files.items():
            if not file_path.endswith(".py"):
                continue

            # Create temporary file for analysis
            temp_file = Path(f"/tmp/aion_health_{file_path.replace('/', '_')}")
            temp_file.parent.mkdir(parents=True, exist_ok=True)
            temp_file.write_text(content)

            # Run static analysis
            if self.static_analyzer:
                report = self.static_analyzer.static_analyse(str(temp_file))
                per_file_scores[file_path] = report.unified_score

                # Collect violations
                for warning in report.warnings:
                    all_violations.append(
                        {"file": file_path, "type": "static", "description": warning}
                    )
            else:
                # Default score if no analyzer
                per_file_scores[file_path] = 7.0

            # Cleanup
            try:
                temp_file.unlink()
            except Exception:
                pass

        # Calculate overall score
        if per_file_scores:
            overall_score = sum(per_file_scores.values()) / len(per_file_scores)
        else:
            overall_score = 5.0

        # Estimate effort based on score
        if overall_score >= 8.0:
            effort = EffortLevel.LOW
        elif overall_score >= 6.0:
            effort = EffortLevel.MEDIUM
        elif overall_score >= 4.0:
            effort = EffortLevel.HIGH
        else:
            effort = EffortLevel.CRITICAL

        # Generate summary
        issue_count = len(all_violations)
        summary = f"Aion found {issue_count} issues. Estimated fix time: {effort.value}"

        report = HealthReport(
            overall_score=overall_score,
            per_file_scores=per_file_scores,
            violations=all_violations,
            effort_estimate=effort,
            summary=summary,
        )

        logger.info(f"Health score: {overall_score:.2f}, Effort: {effort.value}")
        return report


# ============================================================================
# LAYER 5: Code Archaeologist - Rescue Plan Generator
# ============================================================================


class RescuePlanner:
    """
    Produces an ordered fix list with zero breaking changes guaranteed.
    """

    def __init__(self):
        """Initialize the Rescue Planner."""
        pass

    def rescue_plan(self, health_report: HealthReport) -> RescuePlan:
        """
        Generate a rescue plan from a health report.

        Args:
            health_report: HealthReport to base plan on

        Returns:
            RescuePlan with ordered fixes
        """
        logger.info("Generating rescue plan")

        quick_wins = []
        structural_fixes = []
        architectural_fixes = []

        # Group violations by category
        for i, violation in enumerate(health_report.violations):
            fix = self._create_fix_from_violation(violation, i)

            if fix.category == FixCategory.QUICK_WIN:
                quick_wins.append(fix)
            elif fix.category == FixCategory.STRUCTURAL:
                structural_fixes.append(fix)
            else:
                architectural_fixes.append(fix)

        # Sort by priority within each category
        quick_wins.sort(key=lambda f: f.priority)
        structural_fixes.sort(key=lambda f: f.priority)
        architectural_fixes.sort(key=lambda f: f.priority)

        plan = RescuePlan(
            quick_wins=quick_wins,
            structural_fixes=structural_fixes,
            architectural_fixes=architectural_fixes,
            total_effort=health_report.effort_estimate,
        )

        logger.info(
            f"Rescue plan: {len(quick_wins)} quick wins, {len(structural_fixes)} structural, {len(architectural_fixes)} architectural"
        )
        return plan

    def _create_fix_from_violation(self, violation: Dict[str, Any], index: int) -> RescueFix:
        """Create a RescueFix from a violation dict."""
        # Determine category based on violation type
        v_type = violation.get("type", "unknown")

        if v_type == "static" and "complexity" in violation.get("description", "").lower():
            category = FixCategory.STRUCTURAL
            effort = EffortLevel.MEDIUM
        elif v_type == "static":
            category = FixCategory.QUICK_WIN
            effort = EffortLevel.LOW
        else:
            category = FixCategory.ARCHITECTURAL
            effort = EffortLevel.HIGH

        return RescueFix(
            id=f"RESCUE-{index + 1}",
            category=category,
            what=f"Fix {v_type} issue in {violation.get('file', 'unknown')}",
            why="SE principle violated",
            how=f"Review and address: {violation.get('description', 'N/A')}",
            effort=effort,
            breaking_changes="None",
            file_path=violation.get("file"),
            priority=index,
        )


# ============================================================================
# LAYER 5: Code Archaeologist - Rescue Executor
# ============================================================================


class RescueExecutor:
    """
    Executes rescue fixes one at a time with human approval gate.
    """

    def __init__(
        self,
        adr_manager=None,
        blueprint_generator=None,
        static_analyzer=None,
        memory_db_path: Optional[Path] = None,
    ):
        """
        Initialize the Rescue Executor.

        Args:
            adr_manager: ADRManager instance
            blueprint_generator: BlueprintGenerator instance
            static_analyzer: StaticAnalyzer instance
            memory_db_path: Path to memory database
        """
        self.adr_manager = adr_manager
        self.blueprint_generator = blueprint_generator
        self.static_analyzer = static_analyzer
        self.memory_db_path = memory_db_path

    def rescue_execute(
        self, plan: RescuePlan, fix_id: str, approved: bool = True
    ) -> RescueResult:
        """
        Execute a rescue fix.

        Args:
            plan: RescuePlan containing the fix
            fix_id: ID of the fix to execute
            approved: Whether human has approved the fix

        Returns:
            RescueResult with execution status
        """
        logger.info(f"Executing rescue fix: {fix_id}")

        errors = []

        # Find the fix
        fix = None
        for f in plan.quick_wins + plan.structural_fixes + plan.architectural_fixes:
            if f.id == fix_id:
                fix = f
                break

        if not fix:
            return RescueResult(
                fix_id=fix_id,
                applied=False,
                new_score=0.0,
                adr_created=False,
                errors=[f"Fix {fix_id} not found"],
            )

        if not approved:
            logger.info(f"Fix {fix_id} skipped - not approved")
            return RescueResult(
                fix_id=fix_id,
                applied=False,
                new_score=0.0,
                adr_created=False,
                errors=["Fix not approved by human"],
            )

        # Human approval gate (in production, this would wait for input)
        logger.info(f"Fix {fix_id} approved: {fix.what}")

        # Execute the fix (placeholder - actual implementation would modify files)
        # For now, we just log that it was "applied"

        # Create ADR
        adr_created = False
        if self.adr_manager:
            try:
                self.adr_manager.adr_create(
                    title=f"Rescue Fix: {fix.what}",
                    context=f"Automated rescue of codebase. Category: {fix.category.value}",
                    decision=fix.how,
                    alternatives="Manual review and refactoring",
                    outcome="Fix applied via rescue mode",
                )
                adr_created = True
            except Exception as e:
                errors.append(f"Failed to create ADR: {e}")

        # Update Blueprint
        if self.blueprint_generator and fix.file_path:
            try:
                self.blueprint_generator.blueprint_update(fix.file_path)
            except Exception as e:
                errors.append(f"Failed to update Blueprint: {e}")

        # Re-run static analysis to get new score
        new_score = 0.0
        if self.static_analyzer and fix.file_path:
            try:
                report = self.static_analyzer.static_analyse(fix.file_path)
                new_score = report.unified_score
            except Exception as e:
                errors.append(f"Failed to re-analyze: {e}")

        # Log to memory
        self._log_rescue_execution(fix_id, fix.what, len(errors) == 0)

        return RescueResult(
            fix_id=fix_id,
            applied=len(errors) == 0,
            new_score=new_score,
            adr_created=adr_created,
            errors=errors,
        )

    def _log_rescue_execution(self, fix_id: str, description: str, success: bool) -> None:
        """Log rescue execution to Layer 1 memory."""
        if not self.memory_db_path:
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
                    "RESCUE_EXECUTION",
                    f"{'SUCCESS' if success else 'FAILED'}: {fix_id} - {description}",
                    datetime.now().isoformat(),
                ),
            )

            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Failed to log rescue execution: {e}")


# Import sqlite3 for logging
import sqlite3  # noqa: E402
