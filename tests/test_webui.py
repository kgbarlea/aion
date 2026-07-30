"""Tests for the NiceGUI WebUI components.

Run with: pytest tests/test_webui.py -v
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


class TestThemeModule:
    """Tests for the theme module."""

    def test_theme_constants_defined(self):
        """Test that all theme constants are defined."""
        from aion.ui.theme import (
            COLOR_ACCENT,
            COLOR_BACKGROUND,
            COLOR_CARD_BACKGROUND,
            COLOR_ERROR,
            COLOR_SUCCESS,
            COLOR_TEXT_PRIMARY,
            COLOR_TEXT_SECONDARY,
            COLOR_WARNING,
        )

        assert COLOR_BACKGROUND == "#1a1a2e"
        assert COLOR_ACCENT == "#4fc3f7"
        assert COLOR_TEXT_PRIMARY == "#ffffff"
        assert COLOR_TEXT_SECONDARY == "#b0bec5"

    def test_inject_theme_function_exists(self):
        """Test that inject_theme function exists."""
        from aion.ui.theme import inject_theme

        assert callable(inject_theme)

    def test_apply_dark_theme_function_exists(self):
        """Test that apply_dark_theme function exists."""
        from aion.ui.theme import apply_dark_theme

        assert callable(apply_dark_theme)


class TestChatComponent:
    """Tests for the chat component."""

    def test_chat_component_creation(self):
        """Test creating a ChatComponent instance."""
        from aion.ui.chat import ChatComponent

        component = ChatComponent(ws_port=8765, chat_id="test")
        assert component.ws_port == 8765
        assert component.chat_id == "test"
        assert component.messages == []
        assert component.is_thinking is False

    def test_create_chat_component_factory(self):
        """Test the create_chat_component factory function."""
        from aion.ui.chat import create_chat_component

        component = create_chat_component(ws_port=9999, chat_id="factory-test")
        assert component.ws_port == 9999
        assert component.chat_id == "factory-test"

    def test_chat_message_dataclass(self):
        """Test the ChatMessage dataclass."""
        from aion.ui.chat import ChatMessage

        msg = ChatMessage(content="Hello", role="user")
        assert msg.content == "Hello"
        assert msg.role == "user"
        assert msg.is_streaming is False


class TestMemoryTimeline:
    """Tests for the memory timeline component."""

    def test_memory_timeline_creation(self):
        """Test creating a MemoryTimeline instance."""
        from aion.ui.memory import MemoryTimeline

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            timeline = MemoryTimeline(db_path=db_path)
            assert timeline.db_path == db_path
            assert timeline.entries == []

    def test_load_entries_empty_db(self):
        """Test loading entries from non-existent database."""
        from aion.ui.memory import MemoryTimeline

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "nonexistent.db"
            timeline = MemoryTimeline(db_path=db_path)
            entries = timeline.load_entries()
            assert entries == []

    def test_create_memory_timeline_factory(self):
        """Test the create_memory_timeline factory function."""
        from aion.ui.memory import create_memory_timeline

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            timeline = create_memory_timeline(db_path=db_path)
            assert isinstance(timeline, MemoryTimeline)


class TestFileOutputPanel:
    """Tests for the file output panel component."""

    def test_file_output_panel_creation(self):
        """Test creating a FileOutputPanel instance."""
        from aion.ui.files import FileOutputPanel

        with tempfile.TemporaryDirectory() as tmpdir:
            panel = FileOutputPanel(workspace_path=tmpdir)
            assert panel.workspace_path == Path(tmpdir)
            assert panel.files == []

    def test_scan_files_empty_workspace(self):
        """Test scanning an empty workspace."""
        from aion.ui.files import FileOutputPanel

        with tempfile.TemporaryDirectory() as tmpdir:
            panel = FileOutputPanel(workspace_path=tmpdir)
            files = panel.scan_files()
            assert files == []

    def test_scan_files_with_content(self):
        """Test scanning a workspace with files."""
        from aion.ui.files import FileOutputPanel

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test files
            Path(tmpdir).joinpath("test.txt").write_text("content")
            Path(tmpdir).joinpath("script.py").write_text("print('hello')")

            panel = FileOutputPanel(workspace_path=tmpdir)
            files = panel.scan_files()

            assert len(files) == 2
            filenames = [f.name for f in files]
            assert "test.txt" in filenames
            assert "script.py" in filenames

    def test_file_icon_mapping(self):
        """Test file icon mapping for different extensions."""
        from aion.ui.files import FILE_ICONS

        assert FILE_ICONS[".xlsx"] == "📊"
        assert FILE_ICONS[".py"] == "🐍"
        assert FILE_ICONS[".md"] == "📝"
        assert FILE_ICONS[".json"] == "📋"
        assert FILE_ICONS[".txt"] == "📄"

    def test_create_file_output_panel_factory(self):
        """Test the create_file_output_panel factory function."""
        from aion.ui.files import create_file_output_panel

        with tempfile.TemporaryDirectory() as tmpdir:
            panel = create_file_output_panel(workspace_path=tmpdir)
            assert isinstance(panel, FileOutputPanel)


class TestHealthDashboard:
    """Tests for the health dashboard component."""

    def test_health_dashboard_creation(self):
        """Test creating a HealthDashboard instance."""
        from aion.ui.health import HealthDashboard

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            workspace_path = Path(tmpdir) / "workspace"
            workspace_path.mkdir()

            dashboard = HealthDashboard(
                db_path=db_path,
                workspace_path=workspace_path,
                ws_port=8765,
            )

            assert dashboard.db_path == db_path
            assert dashboard.workspace_path == workspace_path
            assert dashboard.ws_port == 8765

    def test_layer_status_dataclass(self):
        """Test the LayerStatus dataclass."""
        from aion.ui.health import LayerStatus

        layer = LayerStatus(
            name="Test",
            number=1,
            status="healthy",
            metric="OK",
        )

        assert layer.name == "Test"
        assert layer.number == 1
        assert layer.status == "healthy"
        assert layer.metric == "OK"

    def test_health_score_dataclass(self):
        """Test the HealthScore dataclass."""
        from aion.ui.health import HealthScore

        score = HealthScore(score=8, status="healthy")
        assert score.score == 8
        assert score.status == "healthy"

    def test_create_health_dashboard_factory(self):
        """Test the create_health_dashboard factory function."""
        from aion.ui.health import create_health_dashboard

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            workspace_path = Path(tmpdir) / "workspace"
            workspace_path.mkdir()

            dashboard = create_health_dashboard(
                db_path=db_path,
                workspace_path=workspace_path,
                ws_port=8765,
            )

            assert isinstance(dashboard, HealthDashboard)


class TestSettingsPanel:
    """Tests for the settings panel component."""

    def test_settings_panel_creation(self):
        """Test creating a SettingsPanel instance."""
        from aion.ui.settings import SettingsPanel

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            panel = SettingsPanel(env_path=env_path)
            assert panel.env_path == env_path

    def test_load_env_values_empty(self):
        """Test loading values from non-existent .env file."""
        from aion.ui.settings import SettingsPanel

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            panel = SettingsPanel(env_path=env_path)
            values = panel._load_env_values()
            assert values == {}

    def test_save_env_value(self):
        """Test saving a value to .env file."""
        from aion.ui.settings import SettingsPanel

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            panel = SettingsPanel(env_path=env_path)

            result = panel._save_env_value("TEST_KEY", "test_value")
            assert result is True

            # Verify the value was saved
            values = panel._load_env_values()
            assert values.get("TEST_KEY") == "test_value"

    def test_mask_api_key(self):
        """Test API key masking."""
        from aion.ui.settings import SettingsPanel

        panel = SettingsPanel()
        masked = panel._mask_api_key("sk-very-long-api-key-12345")
        assert masked == "*******"

    def test_create_settings_panel_factory(self):
        """Test the create_settings_panel factory function."""
        from aion.ui.settings import create_settings_panel

        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / ".env"
            panel = create_settings_panel(env_path=env_path)
            assert isinstance(panel, SettingsPanel)


class TestModeSelector:
    """Tests for the mode selector component."""

    def test_mode_selector_creation(self):
        """Test creating a ModeSelector instance."""
        from aion.ui.modes import ModeSelector

        selector = ModeSelector()
        assert selector.current_mode == "BUILD"

    def test_toggle_mode(self):
        """Test toggling between modes."""
        from aion.ui.modes import ModeSelector

        selector = ModeSelector()
        assert selector.current_mode == "BUILD"

        selector._toggle_mode()
        assert selector.current_mode == "RESCUE"

        selector._toggle_mode()
        assert selector.current_mode == "BUILD"

    def test_mode_change_callback(self):
        """Test mode change callback."""
        from aion.ui.modes import ModeSelector

        callback_called = []

        def on_change(mode: str):
            callback_called.append(mode)

        selector = ModeSelector(on_mode_change=on_change)
        selector._toggle_mode()

        assert len(callback_called) == 1
        assert callback_called[0] == "RESCUE"

    def test_recent_item_dataclass(self):
        """Test the RecentItem dataclass."""
        from aion.ui.modes import RecentItem
        from datetime import datetime

        item = RecentItem(
            id="1",
            title="Test Build",
            timestamp=datetime.now(),
            status="completed",
        )

        assert item.id == "1"
        assert item.title == "Test Build"
        assert item.status == "completed"

    def test_create_mode_selector_factory(self):
        """Test the create_mode_selector factory function."""
        from aion.ui.modes import create_mode_selector

        selector = create_mode_selector()
        assert isinstance(selector, ModeSelector)


class TestSidebarNavigation:
    """Tests for the sidebar navigation component."""

    def test_sidebar_creation(self):
        """Test creating a SidebarNavigation instance."""
        from aion.ui.sidebar import SidebarNavigation

        sidebar = SidebarNavigation()
        assert sidebar.current_route == "chat"
        assert len(sidebar.nav_items) == 5

    def test_default_nav_items(self):
        """Test default navigation items."""
        from aion.ui.sidebar import DEFAULT_NAV_ITEMS

        expected_routes = ["chat", "memory", "files", "health", "settings"]
        actual_routes = [item[0] for item in DEFAULT_NAV_ITEMS]

        assert actual_routes == expected_routes

    def test_handle_navigation(self):
        """Test navigation handling."""
        from aion.ui.sidebar import SidebarNavigation

        callback_called = []

        def on_navigate(route: str):
            callback_called.append(route)

        sidebar = SidebarNavigation(on_navigate=on_navigate)
        sidebar._handle_navigation("memory")

        assert sidebar.current_route == "memory"
        assert len(callback_called) == 1
        assert callback_called[0] == "memory"

    def test_create_sidebar_factory(self):
        """Test the create_sidebar factory function."""
        from aion.ui.sidebar import create_sidebar

        sidebar = create_sidebar()
        assert isinstance(sidebar, SidebarNavigation)


class TestAppShell:
    """Tests for the application shell."""

    def test_app_config_loading(self):
        """Test that app can load configuration."""
        from aion.ui.app import get_config

        # Should not raise an exception
        config = get_config()
        assert config is not None

    def test_connection_status_update(self):
        """Test connection status update function."""
        from aion.ui.app import _connection_status, update_connection_status

        update_connection_status("connected")
        # Note: Due to global state, we verify the function exists and runs

    def test_mode_toggle(self):
        """Test mode toggle function."""
        from aion.ui.app import _current_mode, toggle_mode

        # Just verify the function exists and can be called
        toggle_mode()

    def test_run_webui_function_exists(self):
        """Test that run_webui function exists."""
        from aion.ui.app import run_webui

        assert callable(run_webui)


class TestEnvConfiguration:
    """Tests for environment configuration."""

    def test_webui_legacy_mode_in_env_example(self):
        """Test that WEBUI_LEGACY_MODE is documented in env.example."""
        env_example_path = Path(__file__).parent.parent / "env.example"

        if env_example_path.exists():
            content = env_example_path.read_text()
            assert "WEBUI_LEGACY_MODE" in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
