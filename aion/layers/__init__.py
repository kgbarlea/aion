"""
Aion Layers Architecture

This package contains the advanced layers of the Aion framework:
- Layer 3: Master Agent (Blueprint, ADRs, Drift Detection)
- Layer 4: Principle Checker (Guardrails, Static Analysis, LLM Analysis)
- Layer 5: Code Archaeologist (Rescue Mode)
- Layer 6: Project Scaffolder (Build Mode)
- Layer 7: Self-Improvement Loop (Safe autonomous code modification)

Each layer builds upon the previous ones, creating a robust foundation
for autonomous code generation and improvement.
"""

from .code_archaeologist import (
    CodebaseIngester,
    HealthScorer,
    RescueExecutor,
    RescuePlanner,
    ReverseBlueprintGenerator,
)
from .master_agent import ADRManager, BlueprintGenerator, DriftDetector
from .principle_checker import (
    EnforcementGate,
    GuardrailEngine,
    LLMDirector,
    RefactorPrescriber,
    StaticAnalyzer,
)
from .project_scaffolder import (
    BlueprintScaffolder,
    CodeGenerator,
    ProjectDefiner,
    ScaffoldOutputter,
)
from .self_improvement import (
    ImprovementCandidate,
    ImprovementPlan,
    ImprovementResult,
    ImprovementStatus,
    ImprovementTrigger,
    SelfImprovementLoop,
)

__all__ = [
    # Layer 3
    "BlueprintGenerator",
    "ADRManager",
    "DriftDetector",
    # Layer 4
    "GuardrailEngine",
    "StaticAnalyzer",
    "LLMDirector",
    "RefactorPrescriber",
    "EnforcementGate",
    # Layer 5
    "CodebaseIngester",
    "ReverseBlueprintGenerator",
    "HealthScorer",
    "RescuePlanner",
    "RescueExecutor",
    # Layer 6
    "ProjectDefiner",
    "BlueprintScaffolder",
    "CodeGenerator",
    "ScaffoldOutputter",
    # Layer 7
    "SelfImprovementLoop",
    "ImprovementTrigger",
    "ImprovementStatus",
    "ImprovementCandidate",
    "ImprovementPlan",
    "ImprovementResult",
]
