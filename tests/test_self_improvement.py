"""Tests for Layer 7: Self-Improvement Loop."""

import asyncio
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from aion.config.schema import DreamConfig, SelfModificationConfig
from aion.layers.self_improvement import (
    ImprovementCandidate,
    ImprovementPlan,
    ImprovementResult,
    ImprovementStatus,
    ImprovementTrigger,
    SelfImprovementLoop,
)


@pytest.fixture
def temp_db():
    """Create a temporary SQLite database for testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)
    yield db_path
    db_path.unlink(missing_ok=True)


@pytest.fixture
def temp_workspace():
    """Create a temporary workspace directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_codebase(temp_workspace):
    """Create a sample codebase for testing."""
    # Create a simple Python module
    module_file = temp_workspace / "sample_module.py"
    module_file.write_text("""
def hello():
    return "world"

class Sample:
    def __init__(self):
        self.value = 42
""")
    return temp_workspace


@pytest.fixture
def dream_config():
    """Create a DreamConfig for testing."""
    return DreamConfig(
        enabled=True,
        interval_h=1,
        self_modification=SelfModificationConfig(enable=True, require_review=False),
    )


class TestImprovementTrigger:
    """Test ImprovementTrigger enum."""

    def test_trigger_values(self):
        """Test that all trigger types are defined."""
        assert ImprovementTrigger.PERFORMANCE.value == "performance"
        assert ImprovementTrigger.USER_FEEDBACK.value == "user_feedback"
        assert ImprovementTrigger.DRIFT_DETECTED.value == "drift_detected"
        assert ImprovementTrigger.SCHEDULED_REVIEW.value == "scheduled_review"
        assert ImprovementTrigger.ERROR_PATTERN.value == "error_pattern"
        assert ImprovementTrigger.TECHNICAL_DEBT.value == "technical_debt"


class TestImprovementStatus:
    """Test ImprovementStatus enum."""

    def test_status_values(self):
        """Test that all status types are defined."""
        assert ImprovementStatus.PENDING.value == "pending"
        assert ImprovementStatus.COMPLETED.value == "completed"
        assert ImprovementStatus.FAILED.value == "failed"
        assert ImprovementStatus.ROLLED_BACK.value == "rolled_back"


class TestImprovementCandidate:
    """Test ImprovementCandidate dataclass."""

    def test_candidate_creation(self):
        """Test creating an improvement candidate."""
        candidate = ImprovementCandidate(
            trigger=ImprovementTrigger.TECHNICAL_DEBT,
            target_path="test/file.py",
            description="High complexity detected",
            severity="MEDIUM",
            confidence=0.85,
        )

        assert candidate.trigger == ImprovementTrigger.TECHNICAL_DEBT
        assert candidate.target_path == "test/file.py"
        assert candidate.severity == "MEDIUM"
        assert candidate.confidence == 0.85

    def test_candidate_to_dict(self):
        """Test converting candidate to dictionary."""
        candidate = ImprovementCandidate(
            trigger=ImprovementTrigger.DRIFT_DETECTED,
            target_path="src/main.py",
            description="Architectural drift",
            severity="HIGH",
            confidence=0.9,
        )

        result = candidate.to_dict()
        assert result["trigger"] == "drift_detected"
        assert result["target_path"] == "src/main.py"
        assert result["severity"] == "HIGH"
        assert result["confidence"] == 0.9
        assert "detected_at" in result


class TestSelfImprovementLoopInit:
    """Test SelfImprovementLoop initialization."""

    def test_init_basic(self, temp_db, temp_workspace, dream_config):
        """Test basic initialization."""
        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=dream_config,
            workspace_path=temp_workspace,
            codebase_path=temp_workspace,
        )

        assert loop.memory_db_path == temp_db
        assert loop.workspace_path == temp_workspace
        assert loop._is_running is False
        assert loop._current_cycle == 0

    def test_init_with_self_mod_disabled(self, temp_db, temp_workspace):
        """Test initialization with self-modification disabled."""
        config = DreamConfig(
            enabled=True,
            self_modification=SelfModificationConfig(enable=False, require_review=True),
        )

        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=config,
            workspace_path=temp_workspace,
            codebase_path=temp_workspace,
        )

        assert loop.self_mod_config.enable is False
        assert loop.self_mod_config.require_review is True


class TestSelfImprovementLoopExecution:
    """Test SelfImprovementLoop execution methods."""

    @pytest.mark.asyncio
    async def test_execute_improvement_self_mod_disabled(
        self, temp_db, temp_workspace, sample_codebase
    ):
        """Test that improvement is rejected when self-modification is disabled."""
        config = DreamConfig(
            enabled=True,
            self_modification=SelfModificationConfig(enable=False, require_review=True),
        )

        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=config,
            workspace_path=temp_workspace,
            codebase_path=sample_codebase,
        )

        candidate = ImprovementCandidate(
            trigger=ImprovementTrigger.TECHNICAL_DEBT,
            target_path="sample_module.py",
            description="Test improvement",
            severity="LOW",
            confidence=0.8,
        )

        result = await loop.execute_improvement(candidate)

        assert result.status == ImprovementStatus.REJECTED
        assert "disabled" in result.error_message.lower()

    @pytest.mark.asyncio
    async def test_prioritize_candidates(self, temp_db, temp_workspace, dream_config):
        """Test candidate prioritization."""
        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=dream_config,
            workspace_path=temp_workspace,
            codebase_path=temp_workspace,
        )

        candidates = [
            ImprovementCandidate(
                trigger=ImprovementTrigger.TECHNICAL_DEBT,
                target_path="file1.py",
                description="Low priority",
                severity="LOW",
                confidence=0.7,
            ),
            ImprovementCandidate(
                trigger=ImprovementTrigger.DRIFT_DETECTED,
                target_path="file2.py",
                description="Critical issue",
                severity="CRITICAL",
                confidence=0.9,
            ),
            ImprovementCandidate(
                trigger=ImprovementTrigger.TECHNICAL_DEBT,
                target_path="file3.py",
                description="Medium issue",
                severity="MEDIUM",
                confidence=0.8,
            ),
        ]

        prioritized = loop._prioritize_candidates(candidates)

        # CRITICAL should be first, then MEDIUM, then LOW
        assert prioritized[0].severity == "CRITICAL"
        assert prioritized[1].severity == "MEDIUM"
        assert prioritized[2].severity == "LOW"

    def test_estimate_risk_low(self, temp_db, temp_workspace, dream_config):
        """Test low risk estimation."""
        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=dream_config,
            workspace_path=temp_workspace,
            codebase_path=temp_workspace,
        )

        candidate = ImprovementCandidate(
            trigger=ImprovementTrigger.TECHNICAL_DEBT,
            target_path="file.py",
            description="Minor cleanup",
            severity="LOW",
            confidence=0.8,
        )

        from aion.layers.principle_checker import Prescription, Violation

        prescriptions = [
            Prescription(
                violation=Violation(
                    type="style",
                    description="Minor style issue",
                    location="line 10",
                    confidence=0.8,
                    severity="LOW",
                ),
                fix_description="Fix style",
                fix_code=None,
                auto_apply=True,
                priority=1,
            )
        ]

        risk = loop._estimate_risk(candidate, prescriptions)
        assert risk == "LOW"

    def test_estimate_risk_high(self, temp_db, temp_workspace, dream_config):
        """Test high risk estimation."""
        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=dream_config,
            workspace_path=temp_workspace,
            codebase_path=temp_workspace,
        )

        candidate = ImprovementCandidate(
            trigger=ImprovementTrigger.DRIFT_DETECTED,
            target_path="core.py",
            description="Architectural pattern violated",
            severity="CRITICAL",
            confidence=0.95,
        )

        from aion.layers.principle_checker import Prescription, Violation

        prescriptions = [
            Prescription(
                violation=Violation(
                    type="architecture",
                    description="Major architectural issue",
                    location="multiple files",
                    confidence=0.9,
                    severity="HIGH",
                ),
                fix_description="Refactor architecture",
                fix_code=None,
                auto_apply=False,
                priority=1,
            ),
            Prescription(
                violation=Violation(
                    type="architecture",
                    description="Another architectural issue",
                    location="core module",
                    confidence=0.85,
                    severity="HIGH",
                ),
                fix_description="More refactoring",
                fix_code=None,
                auto_apply=False,
                priority=2,
            ),
        ]

        risk = loop._estimate_risk(candidate, prescriptions)
        assert risk == "HIGH"


class TestSelfImprovementLoopStartStop:
    """Test start and stop methods."""

    def test_stop(self, temp_db, temp_workspace, dream_config):
        """Test stopping the loop."""
        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=dream_config,
            workspace_path=temp_workspace,
            codebase_path=temp_workspace,
        )

        loop._is_running = True
        loop.stop()

        assert loop._is_running is False

    @pytest.mark.asyncio
    async def test_start_disabled(self, temp_db, temp_workspace):
        """Test starting with disabled config."""
        config = DreamConfig(enabled=False)

        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=config,
            workspace_path=temp_workspace,
            codebase_path=temp_workspace,
        )

        # Should not raise, just log warning
        await loop.start()
        assert loop._is_running is False


class TestImprovementResult:
    """Test ImprovementResult dataclass."""

    def test_result_to_dict(self, temp_db, temp_workspace, dream_config):
        """Test converting result to dictionary."""
        candidate = ImprovementCandidate(
            trigger=ImprovementTrigger.TECHNICAL_DEBT,
            target_path="test.py",
            description="Test",
            severity="LOW",
            confidence=0.8,
        )

        from aion.layers.master_agent import Blueprint

        plan = ImprovementPlan(
            candidate=candidate,
            blueprint_before=Blueprint(modules=[], dependencies=[], entry_points=[]),
            violations=[],
            prescriptions=[],
            adr=None,
            estimated_impact="Test impact",
            risk_level="LOW",
            requires_human_review=False,
        )

        result = ImprovementResult(
            plan=plan,
            status=ImprovementStatus.COMPLETED,
            blueprint_after=None,
            static_report_before=None,
            static_report_after=None,
            score_delta=1.5,
            files_modified=["test.py"],
            files_created=[],
            files_deleted=[],
            error_message=None,
            execution_time_sec=2.5,
            adr_created=None,
            memory_entry_id=123,
        )

        result_dict = result.to_dict()
        assert result_dict["status"] == "completed"
        assert result_dict["score_delta"] == 1.5
        assert result_dict["files_modified"] == ["test.py"]
        assert result_dict["memory_entry_id"] == 123


class TestHistoryTracking:
    """Test execution history tracking."""

    def test_get_execution_history_empty(self, temp_db, temp_workspace, dream_config):
        """Test getting empty execution history."""
        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=dream_config,
            workspace_path=temp_workspace,
            codebase_path=temp_workspace,
        )

        history = loop.get_execution_history()
        assert history == []

    def test_get_pending_candidates_empty(self, temp_db, temp_workspace, dream_config):
        """Test getting empty pending candidates."""
        loop = SelfImprovementLoop(
            memory_db_path=temp_db,
            config=dream_config,
            workspace_path=temp_workspace,
            codebase_path=temp_workspace,
        )

        candidates = loop.get_pending_candidates()
        assert candidates == []
