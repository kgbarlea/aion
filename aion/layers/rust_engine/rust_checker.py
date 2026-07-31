"""
Rust Safety Validator

Validates Rust code for safety violations before compilation.
Integrates with the Principle Checker (Layer 4) to enforce
memory safety, concurrency safety, and resource limits.
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class RustViolationType(str, Enum):
    """Types of Rust-specific violations."""

    UNSAFE_BLOCK = "UNSAFE_BLOCK"  # Use of unsafe keyword
    DATA_RACE = "DATA_RACE"  # Potential data race condition
    INFINITE_LOOP = "INFINITE_LOOP"  # Unbounded loop without break
    RESOURCE_LEAK = "RESOURCE_LEAK"  # File/socket not properly closed
    MEMORY_BOUNDS = "MEMORY_BOUNDS"  # Potential buffer overflow
    UNCHECKED_UNWRAP = "UNCHECKED_UNWRAP"  # .unwrap() without error handling
    PANIC_RISK = "PANIC_RISK"  # Code that may panic at runtime
    DEPENDENCY_RISK = "DEPENDENCY_RISK"  # Unsafe or deprecated dependencies


class ViolationSeverity(str, Enum):
    """Severity levels for Rust violations."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass
class RustViolation:
    """A single Rust safety violation."""

    type: RustViolationType
    description: str
    location: str  # file:line or function name
    confidence: float  # 0.0 to 1.0
    severity: ViolationSeverity = ViolationSeverity.MEDIUM
    code_snippet: Optional[str] = None
    suggestion: Optional[str] = None


@dataclass
class RustValidationResult:
    """Result of Rust code validation."""

    passed: bool
    violations: List[RustViolation] = field(default_factory=list)
    safe_blocks: int = 0
    unsafe_blocks: int = 0
    total_lines: int = 0
    complexity_score: float = 0.0
    reason: str = ""


class RustSafetyValidator:
    """
    Static analyzer for Rust code safety.

    Detects unsafe patterns before compilation and integration
    with the Aion framework.
    """

    # Patterns that indicate potential safety issues
    UNSAFE_PATTERNS = {
        RustViolationType.UNSAFE_BLOCK: (
            r'\bunsafe\s*\{',
            r'\bunsafe\s+fn\b',
            r'\bunsafe\s+impl\b',
        ),
        RustViolationType.UNCHECKED_UNWRAP: (
            r'\.unwrap\(\)',
            r'\.expect\([^)]*\)',
        ),
        RustViolationType.INFINITE_LOOP: (
            r'loop\s*\{(?![\s\S]*?break)',
            r'while\s+true\s*\{(?![\s\S]*?break)',
        ),
        RustViolationType.DATA_RACE: (
            r'Arc<Mutex<[^>]+>>',  # This is actually safe, but we flag complex nesting
            r'static\s+mut\b',
            r'unsafe\s+impl\s+Sync',
        ),
        RustViolationType.MEMORY_BOUNDS: (
            r'\[.*\]\.get_unchecked',
            r'as_mut_ptr\(\)',
            r'as_ptr\(\)',
        ),
        RustViolationType.PANIC_RISK: (
            r'\bpanic!\(',
            r'\bunreachable!\(',
            r'\btodo!\(',
        ),
    }

    def __init__(self):
        """Initialize the Rust Safety Validator."""
        self.violations: List[RustViolation] = []

    def validate_code(
        self,
        code: str,
        file_path: Optional[str] = None,
        max_unsafe_blocks: int = 0,
    ) -> RustValidationResult:
        """
        Validate Rust code for safety violations.

        Args:
            code: The Rust source code to validate
            file_path: Optional path for error reporting
            max_unsafe_blocks: Maximum allowed unsafe blocks (default: 0 for strict mode)

        Returns:
            RustValidationResult with pass/fail status and detailed violations
        """
        self.violations = []
        lines = code.split('\n')
        total_lines = len(lines)

        # Count safe/unsafe blocks
        safe_blocks = code.count('//') + code.count('///')
        unsafe_count = len(re.findall(r'\bunsafe\b', code))

        # Check for each violation pattern
        for violation_type, patterns in self.UNSAFE_PATTERNS.items():
            for pattern in patterns:
                self._check_pattern(code, pattern, violation_type, file_path or "<unknown>")

        # Enforce unsafe block limit
        if unsafe_count > max_unsafe_blocks:
            self.violations.append(
                RustViolation(
                    type=RustViolationType.UNSAFE_BLOCK,
                    description=f"Code contains {unsafe_count} unsafe blocks (max allowed: {max_unsafe_blocks})",
                    location=file_path or "<unknown>",
                    confidence=1.0,
                    severity=ViolationSeverity.CRITICAL,
                    suggestion="Refactor to use safe Rust constructs. Consider using smart pointers, Arc<Mutex<T>>, or safe abstractions.",
                )
            )

        # Check for resource leaks (file handles, sockets)
        self._check_resource_management(code, file_path or "<unknown>")

        # Calculate complexity score
        complexity = self._calculate_complexity(code)

        passed = len(self.violations) == 0

        return RustValidationResult(
            passed=passed,
            violations=self.violations,
            safe_blocks=safe_blocks,
            unsafe_blocks=unsafe_count,
            total_lines=total_lines,
            complexity_score=complexity,
            reason="All safety checks passed" if passed else f"Found {len(self.violations)} safety violations",
        )

    def _check_pattern(
        self,
        code: str,
        pattern: str,
        violation_type: RustViolationType,
        file_path: str,
    ) -> None:
        """Check code for a specific pattern and record violations."""
        matches = list(re.finditer(pattern, code, re.MULTILINE))

        for match in matches:
            # Find line number
            line_num = code[: match.start()].count('\n') + 1
            line_content = code.split('\n')[line_num - 1].strip()

            severity = self._get_severity_for_type(violation_type)
            suggestion = self._get_suggestion_for_type(violation_type)

            self.violations.append(
                RustViolation(
                    type=violation_type,
                    description=f"Potential {violation_type.value} detected",
                    location=f"{file_path}:{line_num}",
                    confidence=0.85,
                    severity=severity,
                    code_snippet=line_content,
                    suggestion=suggestion,
                )
            )

    def _check_resource_management(self, code: str, file_path: str) -> None:
        """Check for proper resource management (files, sockets, etc.)."""
        # Check for File::open without drop or RAII pattern
        file_opens = re.findall(r'File::open\([^)]+\)', code)
        file_creates = re.findall(r'File::create\([^)]+\)', code)

        # Simple heuristic: if there's an open/create, check for proper scoping
        if file_opens or file_creates:
            # Look for proper RAII (should be automatic in Rust, but check for leak patterns)
            if 'std::mem::forget' in code:
                self.violations.append(
                    RustViolation(
                        type=RustViolationType.RESOURCE_LEAK,
                        description="std::mem::forget used with file operations - potential resource leak",
                        location=file_path,
                        confidence=0.7,
                        severity=ViolationSeverity.HIGH,
                        suggestion="Use RAII patterns instead of mem::forget for file handles",
                    )
                )

    def _get_severity_for_type(self, violation_type: RustViolationType) -> ViolationSeverity:
        """Get default severity for a violation type."""
        severity_map = {
            RustViolationType.UNSAFE_BLOCK: ViolationSeverity.CRITICAL,
            RustViolationType.DATA_RACE: ViolationSeverity.CRITICAL,
            RustViolationType.INFINITE_LOOP: ViolationSeverity.HIGH,
            RustViolationType.RESOURCE_LEAK: ViolationSeverity.HIGH,
            RustViolationType.MEMORY_BOUNDS: ViolationSeverity.CRITICAL,
            RustViolationType.UNCHECKED_UNWRAP: ViolationSeverity.MEDIUM,
            RustViolationType.PANIC_RISK: ViolationSeverity.MEDIUM,
            RustViolationType.DEPENDENCY_RISK: ViolationSeverity.HIGH,
        }
        return severity_map.get(violation_type, ViolationSeverity.MEDIUM)

    def _get_suggestion_for_type(self, violation_type: RustViolationType) -> str:
        """Get fix suggestion for a violation type."""
        suggestions = {
            RustViolationType.UNSAFE_BLOCK: "Refactor to use safe Rust. Consider Box, Rc, Arc, or other safe abstractions.",
            RustViolationType.DATA_RACE: "Use Arc<Mutex<T>> or channels for thread-safe communication.",
            RustViolationType.INFINITE_LOOP: "Add a break condition or use iterator-based loops.",
            RustViolationType.RESOURCE_LEAK: "Ensure resources are dropped properly using RAII patterns.",
            RustViolationType.MEMORY_BOUNDS: "Use .get() instead of direct indexing or get_unchecked().",
            RustViolationType.UNCHECKED_UNWRAP: "Use match, if let, or ? operator for proper error handling.",
            RustViolationType.PANIC_RISK: "Return Result or Option types instead of panicking.",
            RustViolationType.DEPENDENCY_RISK: "Review dependency security advisories and update to safe versions.",
        }
        return suggestions.get(violation_type, "Review and refactor this code pattern.")

    def _calculate_complexity(self, code: str) -> float:
        """
        Calculate a simple complexity score for Rust code.

        Based on:
        - Nesting depth
        - Number of branches
        - Function length
        """
        lines = code.split('\n')
        max_depth = 0
        current_depth = 0
        branch_count = 0
        function_count = 0

        for line in lines:
            stripped = line.strip()
            current_depth += line.count('{') - line.count('}')
            max_depth = max(max_depth, current_depth)

            if re.match(r'(if|match|while|for)\b', stripped):
                branch_count += 1

            if stripped.startswith('fn '):
                function_count += 1

        # Normalize to 0-10 scale
        complexity = (max_depth * 2) + (branch_count / max(function_count, 1))
        return min(10.0, complexity)

    def validate_cargo_toml(self, cargo_toml_path: str) -> RustValidationResult:
        """
        Validate Cargo.toml for dependency risks.

        Args:
            cargo_toml_path: Path to Cargo.toml file

        Returns:
            RustValidationResult with dependency analysis
        """
        self.violations = []
        path = Path(cargo_toml_path)

        if not path.exists():
            return RustValidationResult(
                passed=False,
                violations=[
                    RustViolation(
                        type=RustViolationType.DEPENDENCY_RISK,
                        description="Cargo.toml not found",
                        location=cargo_toml_path,
                        confidence=1.0,
                        severity=ViolationSeverity.HIGH,
                    )
                ],
                reason="Cargo.toml not found",
            )

        content = path.read_text()

        # Check for known risky dependencies
        risky_deps = ['unsafe-libyaml', 'serde_yaml']  # Example: historical vulnerabilities

        for dep in risky_deps:
            if dep in content:
                self.violations.append(
                    RustViolation(
                        type=RustViolationType.DEPENDENCY_RISK,
                        description=f"Dependency '{dep}' has known security considerations",
                        location=cargo_toml_path,
                        confidence=0.6,
                        severity=ViolationSeverity.MEDIUM,
                        suggestion=f"Review security advisories for {dep} and consider alternatives",
                    )
                )

        return RustValidationResult(
            passed=len(self.violations) == 0,
            violations=self.violations,
            reason="Dependency check complete",
        )
