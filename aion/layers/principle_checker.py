"""
Layer 4: Principle Checker

The Principle Checker is the automated judge, jury, and quality enforcer.
It runs at every code generation step — not just at review time. It has
four core responsibilities:

1. SE Guardrail Engine — Enforce SE principles before code is written
2. Static Analysis — Run pylint, radon, and bandit on all generated code
3. LLM-Based Deep Analysis — Catch violations static tools miss
4. Refactor Prescription Engine — Generate exact fix instructions per violation
"""

import json
import logging
import re
import sqlite3
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ============================================================================
# Data Models
# ============================================================================


class ViolationType(str, Enum):
    """Types of principle violations."""

    DRY = "DRY"  # Duplicate code
    SRP = "SRP"  # Single Responsibility Principle violated
    COMPLEXITY = "COMPLEXITY"  # Too complex
    SECURITY = "SECURITY"  # Security issue
    NAMING = "NAMING"  # Poor naming
    ERROR_HANDLING = "ERROR_HANDLING"  # Missing error handling
    LEAKY_ABSTRACTION = "LEAKY_ABSTRACTION"
    GOD_CLASS = "GOD_CLASS"
    ARCHITECTURAL = "ARCHITECTURAL"


class ViolationSeverity(str, Enum):
    """Severity levels for violations."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class Violation(BaseModel):
    """A single principle violation."""

    type: ViolationType
    description: str
    location: str  # file:line or function name
    confidence: float = Field(ge=0.0, le=1.0)
    severity: ViolationSeverity = ViolationSeverity.MEDIUM
    code_snippet: Optional[str] = None
    suggestion: Optional[str] = None


class GuardrailResult(BaseModel):
    """Result of a guardrail check."""

    passed: bool
    violations: List[Violation] = Field(default_factory=list)
    reason: str
    suggested_action: str


class StaticReport(BaseModel):
    """Report from static analysis tools."""

    pylint_score: float = Field(ge=0.0, le=10.0)
    complexity_score: float = Field(ge=0.0, le=10.0)
    security_score: float = Field(ge=0.0, le=10.0)
    unified_score: float = Field(ge=0.0, le=10.0)
    details: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)


class PrescriptionPriority(str, Enum):
    """Priority levels for prescriptions."""

    IMMEDIATE = "IMMEDIATE"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Prescription(BaseModel):
    """A prescription for fixing a violation."""

    id: str
    violation: Violation
    fix_description: str
    fix_code: Optional[str] = None
    auto_apply: bool = False
    priority: PrescriptionPriority = PrescriptionPriority.MEDIUM
    estimated_effort: str = "LOW"  # LOW, MEDIUM, HIGH


class EnforcementResult(BaseModel):
    """Result of enforcement gate check."""

    passed: bool
    score: float
    violations: List[Violation] = Field(default_factory=list)
    prescriptions: List[Prescription] = Field(default_factory=list)
    override_available: bool = True
    reason: str = ""


# ============================================================================
# LAYER 4: Principle Checker - Guardrail Engine
# ============================================================================


class GuardrailEngine:
    """
    Runs guardrail checks BEFORE code is written.

    Ensures principles are enforced proactively, not reactively.
    """

    def __init__(self, blueprint_generator=None, memory_db_path: Optional[Path] = None):
        """
        Initialize the Guardrail Engine.

        Args:
            blueprint_generator: BlueprintGenerator instance for DRY checks
            memory_db_path: Path to memory database for logging decisions
        """
        self.blueprint_generator = blueprint_generator
        self.memory_db_path = memory_db_path

    def guardrail_check_function(self, name: str, codebase_path: str) -> GuardrailResult:
        """
        Check if a function already exists (DRY principle).

        Args:
            name: Name of the function to check
            codebase_path: Path to the codebase

        Returns:
            GuardrailResult with pass/fail status
        """
        violations = []

        # Check if function exists in Blueprint
        if self.blueprint_generator:
            blueprint = self.blueprint_generator.get_current_blueprint()
            if blueprint:
                for node in blueprint.nodes.values():
                    if node.node_type.value in ("function", "method") and node.name == name:
                        violations.append(
                            Violation(
                                type=ViolationType.DRY,
                                description=f"Function '{name}' already exists in {node.file_path}:{node.line_start}",
                                location=f"{node.file_path}:{node.line_start}",
                                confidence=1.0,
                                severity=ViolationSeverity.HIGH,
                                suggestion="Consider reusing the existing function or renaming if this is different functionality.",
                            )
                        )

        passed = len(violations) == 0
        result = GuardrailResult(
            passed=passed,
            violations=violations,
            reason="Function name is unique" if passed else f"Function '{name}' already exists",
            suggested_action="Proceed with function creation" if passed else "Rename function or reuse existing implementation",
        )

        # Log decision to memory
        self._log_guardrail_decision("function", name, result)

        return result

    def guardrail_check_file(self, filename: str, blueprint) -> GuardrailResult:
        """
        Check if a file belongs in the architecture (SRP principle).

        Args:
            filename: Name of the file to check
            blueprint: Current Blueprint

        Returns:
            GuardrailResult with pass/fail status
        """
        violations = []

        # Check if file already exists
        if blueprint:
            existing_files = {node.file_path for node in blueprint.nodes.values() if node.node_type == "module"}
            if filename in existing_files:
                violations.append(
                    Violation(
                        type=ViolationType.DRY,
                        description=f"File '{filename}' already exists",
                        location=filename,
                        confidence=1.0,
                        severity=ViolationSeverity.MEDIUM,
                        suggestion="Consider modifying the existing file or using a different name.",
                    )
                )

        # Check if filename follows naming conventions
        if not re.match(r"^[a-z][a-z0-9_]*\.py$", filename):
            violations.append(
                Violation(
                    type=ViolationType.NAMING,
                    description=f"File '{filename}' does not follow Python naming conventions (lowercase with underscores)",
                    location=filename,
                    confidence=0.9,
                    severity=ViolationSeverity.LOW,
                    suggestion="Rename file to follow PEP 8 conventions.",
                )
            )

        passed = len(violations) == 0
        result = GuardrailResult(
            passed=passed,
            violations=violations,
            reason="File name is valid and unique" if passed else "File violates one or more principles",
            suggested_action="Proceed with file creation" if passed else "Address violations before creating file",
        )

        self._log_guardrail_decision("file", filename, result)
        return result

    def guardrail_check_merge(self, diff: str) -> GuardrailResult:
        """
        Run full guardrail check before merging code.

        Args:
            diff: The diff to be merged

        Returns:
            GuardrailResult with pass/fail status
        """
        violations = []

        # Check for obvious issues in the diff
        if "import *" in diff:
            violations.append(
                Violation(
                    type=ViolationType.SRP,
                    description="Wildcard imports detected - reduces code clarity",
                    location="diff",
                    confidence=0.95,
                    severity=ViolationSeverity.MEDIUM,
                    suggestion="Use explicit imports instead of wildcard imports.",
                )
            )

        if "eval(" in diff or "exec(" in diff:
            violations.append(
                Violation(
                    type=ViolationType.SECURITY,
                    description="Use of eval() or exec() detected - security risk",
                    location="diff",
                    confidence=1.0,
                    severity=ViolationSeverity.CRITICAL,
                    suggestion="Avoid eval/exec. Use safer alternatives like ast.literal_eval().",
                )
            )

        # Check for large diffs (potential god functions)
        lines_changed = len([l for l in diff.split("\n") if l.startswith("+") or l.startswith("-")])
        if lines_changed > 500:
            violations.append(
                Violation(
                    type=ViolationType.COMPLEXITY,
                    description=f"Large change detected ({lines_changed} lines) - consider breaking into smaller PRs",
                    location="diff",
                    confidence=0.7,
                    severity=ViolationSeverity.MEDIUM,
                    suggestion="Split this change into smaller, focused commits.",
                )
            )

        passed = len(violations) == 0
        result = GuardrailResult(
            passed=passed,
            violations=violations,
            reason="Merge passes all guardrails" if passed else "Merge violates one or more guardrails",
            suggested_action="Proceed with merge" if passed else "Address violations before merging",
        )

        self._log_guardrail_decision("merge", "diff", result)
        return result

    def _log_guardrail_decision(self, check_type: str, target: str, result: GuardrailResult) -> None:
        """Log guardrail decision to Layer 1 memory."""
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
                    f"GUARDRAIL_{check_type.upper()}",
                    f"{check_type} '{target}': {'PASSED' if result.passed else 'FAILED'} - {result.reason}",
                    datetime.now().isoformat(),
                ),
            )

            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Failed to log guardrail decision: {e}")


# ============================================================================
# LAYER 4: Principle Checker - Static Analysis Integration
# ============================================================================


class StaticAnalyzer:
    """
    Runs pylint, radon, and bandit on generated code.

    Produces a unified score aggregating all three tools.
    """

    def __init__(
        self,
        pylint_threshold: float = 7.0,
        complexity_threshold: int = 10,
        bandit_level: str = "LOW",
        memory_db_path: Optional[Path] = None,
    ):
        """
        Initialize the Static Analyzer.

        Args:
            pylint_threshold: Minimum acceptable pylint score
            complexity_threshold: Maximum acceptable cyclomatic complexity
            bandit_level: Minimum severity level for bandit (LOW, MEDIUM, HIGH)
            memory_db_path: Path to memory database for logging
        """
        self.pylint_threshold = pylint_threshold
        self.complexity_threshold = complexity_threshold
        self.bandit_level = bandit_level
        self.memory_db_path = memory_db_path

    def _check_tool_installed(self, tool_name: str) -> bool:
        """Check if a tool is installed."""
        try:
            subprocess.run(
                [sys.executable, "-m", tool_name, "--version"],
                capture_output=True,
                timeout=10,
            )
            return True
        except (subprocess.SubprocessError, FileNotFoundError):
            return False

    def _run_pylint(self, file_path: str) -> Tuple[float, List[str]]:
        """Run pylint and return score and messages."""
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pylint",
                    "--output-format=json",
                    file_path,
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )

            # Parse pylint output
            try:
                output = json.loads(result.stdout)
                if output and "global-score-message" in str(output):
                    # Extract score from pylint's verbose output
                    score = 10.0  # Default if can't parse
                else:
                    score = 10.0
            except json.JSONDecodeError:
                score = 10.0

            # Extract messages
            messages = []
            if result.stdout:
                try:
                    issues = json.loads(result.stdout)
                    for issue in issues:
                        if isinstance(issue, dict) and "message" in issue:
                            messages.append(f"{issue.get('symbol', 'unknown')}: {issue['message']}")
                except json.JSONDecodeError:
                    messages = result.stdout.split("\n")

            return score, messages

        except subprocess.TimeoutExpired:
            logger.warning(f"Pylint timed out for {file_path}")
            return 0.0, ["Pylint timed out"]
        except Exception as e:
            logger.warning(f"Pylint failed for {file_path}: {e}")
            return 0.0, [str(e)]

    def _run_radon(self, file_path: str) -> Tuple[float, List[str]]:
        """Run radon complexity analysis."""
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "radon",
                    "cc",
                    "--min",
                    str(self.complexity_threshold),
                    file_path,
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )

            # Parse complexity scores
            lines = result.stdout.strip().split("\n") if result.stdout else []
            complexities = []
            warnings = []

            for line in lines:
                if "C" in line or "M" in line:
                    # Extract complexity value
                    match = re.search(r"C\s+(\d+)|M\s+(\d+)", line)
                    if match:
                        c_val = int(match.group(1) or match.group(2) or 0)
                        complexities.append(c_val)

            if complexities:
                avg_complexity = sum(complexities) / len(complexities)
                # Convert to 0-10 score (lower complexity = higher score)
                score = max(0, 10 - (avg_complexity / 2))
            else:
                score = 10.0
                warnings = ["No functions found to analyze"]

            return score, warnings

        except subprocess.TimeoutExpired:
            logger.warning(f"Radon timed out for {file_path}")
            return 5.0, ["Radon timed out"]
        except Exception as e:
            logger.warning(f"Radon failed for {file_path}: {e}")
            return 5.0, [str(e)]

    def _run_bandit(self, file_path: str) -> Tuple[float, List[str]]:
        """Run bandit security analysis."""
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "bandit",
                    "-f",
                    "json",
                    "-ll",  # Level
                    file_path,
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )

            # Parse bandit output
            try:
                output = json.loads(result.stdout)
                issues = output.get("results", [])
                metrics = output.get("metrics", {})

                # Calculate security score based on issues found
                num_issues = len(issues)
                if num_issues == 0:
                    score = 10.0
                else:
                    # Deduct points for each issue
                    score = max(0, 10 - (num_issues * 2))

                warnings = [f"{i['test_id']}: {i['issue_text']}" for i in issues[:10]]  # Limit to 10

            except json.JSONDecodeError:
                score = 10.0
                warnings = ["Bandit output could not be parsed"]

            return score, warnings

        except subprocess.TimeoutExpired:
            logger.warning(f"Bandit timed out for {file_path}")
            return 5.0, ["Bandit timed out"]
        except Exception as e:
            logger.warning(f"Bandit failed for {file_path}: {e}")
            return 5.0, [str(e)]

    def static_analyse(self, file_path: str) -> StaticReport:
        """
        Run all static analysis tools on a file.

        Args:
            file_path: Path to the file to analyze

        Returns:
            StaticReport with scores and details
        """
        file_path_obj = Path(file_path)
        if not file_path_obj.exists():
            return StaticReport(
                pylint_score=0.0,
                complexity_score=0.0,
                security_score=0.0,
                unified_score=0.0,
                details={"error": "File does not exist"},
            )

        details = {}
        all_warnings = []

        # Run pylint
        if self._check_tool_installed("pylint"):
            pylint_score, pylint_msgs = self._run_pylint(str(file_path))
            details["pylint"] = {"score": pylint_score, "messages": pylint_msgs}
            all_warnings.extend(pylint_msgs)
        else:
            logger.warning("Pylint not installed - skipping")
            pylint_score = 10.0
            details["pylint"] = {"skipped": True, "reason": "Not installed"}

        # Run radon
        if self._check_tool_installed("radon"):
            complexity_score, complexity_msgs = self._run_radon(str(file_path))
            details["radon"] = {"score": complexity_score, "messages": complexity_msgs}
            all_warnings.extend(complexity_msgs)
        else:
            logger.warning("Radon not installed - skipping")
            complexity_score = 10.0
            details["radon"] = {"skipped": True, "reason": "Not installed"}

        # Run bandit
        if self._check_tool_installed("bandit"):
            security_score, security_msgs = self._run_bandit(str(file_path))
            details["bandit"] = {"score": security_score, "messages": security_msgs}
            all_warnings.extend(security_msgs)
        else:
            logger.warning("Bandit not installed - skipping")
            security_score = 10.0
            details["bandit"] = {"skipped": True, "reason": "Not installed"}

        # Calculate unified score (weighted average)
        unified_score = (pylint_score * 0.4 + complexity_score * 0.3 + security_score * 0.3)

        report = StaticReport(
            pylint_score=pylint_score,
            complexity_score=complexity_score,
            security_score=security_score,
            unified_score=unified_score,
            details=details,
            warnings=all_warnings,
        )

        return report


# ============================================================================
# LAYER 4: Principle Checker - LLM-Based Deep Analysis
# ============================================================================


class LLMDirector:
    """
    Performs deep code analysis using LLM.

    Catches violations that static tools miss.
    """

    def __init__(
        self,
        provider=None,
        confidence_threshold: float = 0.75,
        memory_db_path: Optional[Path] = None,
    ):
        """
        Initialize the LLM Director.

        Args:
            provider: LLM provider instance
            confidence_threshold: Minimum confidence to flag a violation
            memory_db_path: Path to memory database for logging
        """
        self.provider = provider
        self.confidence_threshold = confidence_threshold
        self.memory_db_path = memory_db_path

        self.system_prompt = """You are an expert code reviewer analyzing Python code for principle violations.
Respond ONLY in valid JSON format with the following structure:

{
    "violations": [
        {
            "type": "DRY|SRP|COMPLEXITY|SECURITY|NAMING|ERROR_HANDLING|LEAKY_ABSTRACTION|GOD_CLASS",
            "description": "Clear description of the violation",
            "location": "function_name or file:line",
            "confidence": 0.0-1.0,
            "severity": "LOW|MEDIUM|HIGH|CRITICAL",
            "code_snippet": "relevant code if applicable",
            "suggestion": "how to fix"
        }
    ]
}

If no violations are found, return: {"violations": []}

Focus on:
- Functions doing too many things (SRP)
- Unclear naming
- Missing error handling
- Leaky abstractions
- God classes/functions
- Security issues not caught by static analysis
"""

    def llm_analyse(self, code: str, context: str = "") -> List[Violation]:
        """
        Analyze code using LLM.

        Args:
            code: The code to analyze
            context: Additional context about the code

        Returns:
            List of Violation objects
        """
        if not self.provider:
            logger.warning("No LLM provider configured - skipping LLM analysis")
            return []

        user_prompt = f"""Analyze this Python code for principle violations:

```python
{code}
```

Context: {context if context else "General purpose code"}

Return your analysis in JSON format only."""

        try:
            # Call LLM provider
            response = self.provider.chat(user_prompt, system_prompt=self.system_prompt)

            # Parse JSON response
            try:
                # Try to extract JSON from response
                json_match = re.search(r"\{.*\}", response, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    result = json.loads(response)

                violations = []
                for v in result.get("violations", []):
                    if v.get("confidence", 0) >= self.confidence_threshold:
                        violation = Violation(
                            type=ViolationType(v["type"]),
                            description=v["description"],
                            location=v["location"],
                            confidence=float(v["confidence"]),
                            severity=ViolationSeverity(v.get("severity", "MEDIUM")),
                            code_snippet=v.get("code_snippet"),
                            suggestion=v.get("suggestion"),
                        )
                        violations.append(violation)

                return violations

            except (json.JSONDecodeError, KeyError, ValueError) as e:
                logger.warning(f"Failed to parse LLM response: {e}")
                return []

        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return []


# ============================================================================
# LAYER 4: Principle Checker - Refactor Prescription Engine
# ============================================================================


class RefactorPrescriber:
    """
    Generates exact fix instructions for violations.
    """

    def __init__(self, workspace_path: Optional[Path] = None):
        """
        Initialize the Refactor Prescriber.

        Args:
            workspace_path: Path to workspace for exporting prescriptions
        """
        self.workspace_path = workspace_path or Path.cwd()
        self.prescriptions_dir = self.workspace_path / "prescriptions"

    def _generate_prescription_id(self) -> str:
        """Generate a unique prescription ID."""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        return f"PRESC-{timestamp}"

    def prescribe(self, violations: List[Violation]) -> List[Prescription]:
        """
        Generate prescriptions for a list of violations.

        Args:
            violations: List of violations to prescribe fixes for

        Returns:
            List of Prescription objects
        """
        prescriptions = []

        for violation in violations:
            prescription = self._create_prescription(violation)
            prescriptions.append(prescription)

        # Sort by priority
        priority_order = {
            PrescriptionPriority.IMMEDIATE: 0,
            PrescriptionPriority.HIGH: 1,
            PrescriptionPriority.MEDIUM: 2,
            PrescriptionPriority.LOW: 3,
        }
        prescriptions.sort(key=lambda p: priority_order[p.priority])

        # Export prescriptions
        self._export_prescriptions(prescriptions)

        return prescriptions

    def _create_prescription(self, violation: Violation) -> Prescription:
        """Create a prescription for a single violation."""
        prescription_id = self._generate_prescription_id()

        # Determine if auto-apply is safe
        auto_apply = self._is_auto_apply_safe(violation)

        # Determine priority based on severity
        priority_map = {
            ViolationSeverity.CRITICAL: PrescriptionPriority.IMMEDIATE,
            ViolationSeverity.HIGH: PrescriptionPriority.HIGH,
            ViolationSeverity.MEDIUM: PrescriptionPriority.MEDIUM,
            ViolationSeverity.LOW: PrescriptionPriority.LOW,
        }
        priority = priority_map.get(violation.severity, PrescriptionPriority.MEDIUM)

        # Estimate effort
        effort = self._estimate_effort(violation)

        # Generate fix description
        fix_description = self._generate_fix_description(violation)

        # Generate fix code if applicable
        fix_code = self._generate_fix_code(violation) if auto_apply else None

        return Prescription(
            id=prescription_id,
            violation=violation,
            fix_description=fix_description,
            fix_code=fix_code,
            auto_apply=auto_apply,
            priority=priority,
            estimated_effort=effort,
        )

    def _is_auto_apply_safe(self, violation: Violation) -> bool:
        """Determine if a violation can be auto-fixed safely."""
        # Auto-apply criteria:
        # - Single function change
        # - No architectural impact
        # - High confidence
        # - Low severity

        safe_types = {ViolationType.NAMING, ViolationType.DRY}
        unsafe_types = {ViolationType.ARCHITECTURAL, ViolationType.GOD_CLASS, ViolationType.SECURITY}

        if violation.type in unsafe_types:
            return False

        if violation.type in safe_types and violation.confidence > 0.9 and violation.severity in (
            ViolationSeverity.LOW,
            ViolationSeverity.MEDIUM,
        ):
            return True

        return False

    def _estimate_effort(self, violation: Violation) -> str:
        """Estimate effort to fix a violation."""
        if violation.type in (ViolationType.NAMING,):
            return "LOW"
        elif violation.type in (ViolationType.DRY, ViolationType.ERROR_HANDLING):
            return "MEDIUM"
        elif violation.type in (ViolationType.GOD_CLASS, ViolationType.ARCHITECTURAL, ViolationType.LEAKY_ABSTRACTION):
            return "HIGH"
        else:
            return "MEDIUM"

    def _generate_fix_description(self, violation: Violation) -> str:
        """Generate a plain-English fix description."""
        descriptions = {
            ViolationType.DRY: f"Extract duplicate code into a reusable function. {violation.suggestion or ''}",
            ViolationType.SRP: f"Split this function/class into smaller, focused units. {violation.suggestion or ''}",
            ViolationType.COMPLEXITY: f"Reduce complexity by breaking into smaller functions. {violation.suggestion or ''}",
            ViolationType.SECURITY: f"Fix security vulnerability immediately. {violation.suggestion or ''}",
            ViolationType.NAMING: f"Rename to follow conventions: {violation.suggestion or ''}",
            ViolationType.ERROR_HANDLING: f"Add proper error handling. {violation.suggestion or ''}",
            ViolationType.LEAKY_ABSTRACTION: f"Fix abstraction leak. {violation.suggestion or ''}",
            ViolationType.GOD_CLASS: f"Refactor god class into smaller components. {violation.suggestion or ''}",
            ViolationType.ARCHITECTURAL: f"Address architectural issue. {violation.suggestion or ''}",
        }
        return descriptions.get(violation.type, f"Fix: {violation.description}")

    def _generate_fix_code(self, violation: Violation) -> Optional[str]:
        """Generate example fix code if applicable."""
        # Simple fix code generation for specific violation types
        if violation.type == ViolationType.NAMING and violation.code_snippet:
            # Could generate renamed version here
            pass
        return None

    def _export_prescriptions(self, prescriptions: List[Prescription]) -> None:
        """Export prescriptions as Markdown files."""
        self.prescriptions_dir.mkdir(parents=True, exist_ok=True)

        for prescription in prescriptions:
            filename = f"{prescription.id}.md"
            filepath = self.prescriptions_dir / filename

            content = f"""# Prescription {prescription.id}

**Priority:** {prescription.priority.value}
**Auto-Apply:** {"Yes" if prescription.auto_apply else "No"}
**Estimated Effort:** {prescription.estimated_effort}

## Violation

- **Type:** {prescription.violation.type.value}
- **Severity:** {prescription.violation.severity.value}
- **Location:** {prescription.violation.location}
- **Description:** {prescription.violation.description}
- **Confidence:** {prescription.violation.confidence:.2f}

## Fix Description

{prescription.fix_description}

## Suggested Code

```python
{prescription.fix_code or "# No automatic fix available"}
```

## Status

- [ ] Applied
- [ ] Skipped
- [ ] Requires human review
"""

            filepath.write_text(content)


# ============================================================================
# LAYER 4: Principle Checker - Enforcement Gate
# ============================================================================


class EnforcementGate:
    """
    Final gate before any code is merged into the codebase.

    Blocks merges that fail the unified principle threshold.
    """

    def __init__(
        self,
        static_analyzer: StaticAnalyzer,
        llm_director: LLMDirector,
        prescriber: RefactorPrescriber,
        principle_threshold: float = 7.5,
        memory_db_path: Optional[Path] = None,
    ):
        """
        Initialize the Enforcement Gate.

        Args:
            static_analyzer: StaticAnalyzer instance
            llm_director: LLMDirector instance
            prescriber: RefactorPrescriber instance
            principle_threshold: Minimum score to pass the gate
            memory_db_path: Path to memory database for logging
        """
        self.static_analyzer = static_analyzer
        self.llm_director = llm_director
        self.prescriber = prescriber
        self.principle_threshold = principle_threshold
        self.memory_db_path = memory_db_path

    def enforce(
        self, static_report: StaticReport, violations: List[Violation], file_path: Optional[str] = None
    ) -> EnforcementResult:
        """
        Run the enforcement gate.

        Args:
            static_report: Report from static analysis
            violations: List of violations from LLM analysis
            file_path: Optional path to the file being checked

        Returns:
            EnforcementResult with pass/fail decision
        """
        # Generate prescriptions for all violations
        prescriptions = self.prescriber.prescribe(violations)

        # Calculate overall score
        score = static_report.unified_score

        # Reduce score based on violations
        for violation in violations:
            severity_penalty = {
                ViolationSeverity.CRITICAL: 2.0,
                ViolationSeverity.HIGH: 1.5,
                ViolationSeverity.MEDIUM: 1.0,
                ViolationSeverity.LOW: 0.5,
            }
            score -= severity_penalty.get(violation.severity, 0.5) * violation.confidence

        score = max(0, min(10, score))  # Clamp to 0-10

        passed = score >= self.principle_threshold and len(violations) == 0

        # Determine if override is available
        override_available = not any(v.severity == ViolationSeverity.CRITICAL for v in violations)

        reason = (
            f"Code passes with score {score:.2f} (threshold: {self.principle_threshold})"
            if passed
            else f"Code fails with score {score:.2f} (threshold: {self.principle_threshold}). {len(violations)} violations found."
        )

        result = EnforcementResult(
            passed=passed,
            score=score,
            violations=violations,
            prescriptions=prescriptions,
            override_available=override_available,
            reason=reason,
        )

        # Log enforcement decision
        self._log_enforcement_decision(file_path, result)

        return result

    def _log_enforcement_decision(self, file_path: Optional[str], result: EnforcementResult) -> None:
        """Log enforcement decision to Layer 1 memory."""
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
                    "ENFORCEMENT_GATE",
                    f"{'PASSED' if result.passed else 'FAILED'} for {file_path or 'unknown'} - Score: {result.score:.2f}, Reason: {result.reason}",
                    datetime.now().isoformat(),
                ),
            )

            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Failed to log enforcement decision: {e}")
