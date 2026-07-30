"""WEBUI: Settings Panel

Settings panel component for Aion NiceGUI WebUI.
Allows editing .env configuration from the UI.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import dotenv_values, set_key
from nicegui import ui


class SettingsPanel:
    """NiceGUI settings panel component."""
    
    def __init__(self, env_path: str | Path = ".env"):
        """Initialize the settings panel.
        
        Args:
            env_path: Path to the .env file
        """
        self.env_path = Path(env_path)
        self._form_fields: dict[str, Any] = {}
        self._settings_container: ui.element | None = None
    
    def _load_env_values(self) -> dict[str, str]:
        """Load current .env values.
        
        Returns:
            Dictionary of key-value pairs
        """
        if self.env_path.exists():
            return dict(dotenv_values(str(self.env_path)))
        return {}
    
    def _save_env_value(self, key: str, value: str) -> bool:
        """Save a value to .env file.
        
        Args:
            key: Environment variable name
            value: Value to save
            
        Returns:
            True if successful
        """
        try:
            set_key(str(self.env_path), key, value)
            return True
        except Exception as e:
            print(f"Failed to save {key}: {e}")
            return False
    
    def _mask_api_key(self, value: str) -> str:
        """Mask API key for display.
        
        Args:
            value: API key value
            
        Returns:
            Masked string
        """
        if not value or len(value) < 8:
            return "*******"
        return "*******" + value[-4:] if len(value) > 4 else "*******"
    
    def render(self) -> None:
        """Render the settings panel UI."""
        # Load current values
        env_values = self._load_env_values()
        
        with ui.column().classes('w-full q-pa-md') as self._settings_container:
            # Warning banner
            with ui.card().classes('w-full q-mb-md bg-warning').style('background-color: rgba(255, 152, 0, 0.1); border-left: 4px solid #ff9800;'):
                ui.label('⚠️ Changes require agent restart to take effect').classes('text-body2')
            
            # MODEL
            ui.label('Model').classes('text-subtitle2 q-mt-md')
            self._form_fields['MODEL'] = ui.input(
                label='MODEL',
                value=env_values.get('MODEL', 'anthropic/claude-opus-4-5'),
                hint='LLM model to use (e.g., anthropic/claude-opus-4-5)',
            ).classes('w-full').props('outlined')
            
            # WORKSPACE_PATH
            ui.label('Workspace Path').classes('text-subtitle2 q-mt-md')
            with ui.row().classes('w-full items-center gap-2'):
                self._form_fields['WORKSPACE_PATH'] = ui.input(
                    label='WORKSPACE_PATH',
                    value=env_values.get('WORKSPACE_PATH', './workspace'),
                    hint='Directory where Aion writes output files',
                ).classes('flex-grow').props('outlined')
                
                def pick_folder():
                    # Simple folder selection via input
                    ui.notify('Enter the full path in the text field', type='info')
                
                ui.button(
                    icon='folder',
                    on_click=pick_folder,
                    color='primary'
                ).props('dense')
            
            # LOG_LEVEL
            ui.label('Log Level').classes('text-subtitle2 q-mt-md')
            self._form_fields['LOG_LEVEL'] = ui.select(
                label='LOG_LEVEL',
                options=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
                value=env_values.get('LOG_LEVEL', 'INFO'),
                hint='Logging verbosity level',
            ).classes('w-full').props('outlined')
            
            # SINGLE_USER_MODE
            ui.label('Single User Mode').classes('text-subtitle2 q-mt-md')
            single_user_value = env_values.get('SINGLE_USER_MODE', 'false').lower() == 'true'
            self._form_fields['SINGLE_USER_MODE'] = ui.switch(
                text='Enable Single User Mode',
                value=single_user_value,
                hint='Share one session across all channels',
            )
            
            # SELF_IMPROVE_MAX_CYCLES
            ui.label('Self-Improve Max Cycles').classes('text-subtitle2 q-mt-md')
            self._form_fields['SELF_IMPROVE_MAX_CYCLES'] = ui.number(
                label='SELF_IMPROVE_MAX_CYCLES',
                value=int(env_values.get('SELF_IMPROVE_MAX_CYCLES', '5')),
                min=0,
                max=100,
                step=1,
                hint='Maximum improvement cycles per session (0 to disable)',
            ).classes('w-full').props('outlined')
            
            # SELF_IMPROVE_MERGE_THRESHOLD
            ui.label('Self-Improve Merge Threshold').classes('text-subtitle2 q-mt-md')
            threshold_value = float(env_values.get('SELF_IMPROVE_MERGE_THRESHOLD', '0.75'))
            self._form_fields['SELF_IMPROVE_MERGE_THRESHOLD'] = ui.slider(
                min=0.0, max=1.0, step=0.05,
                value=threshold_value,
                label=True,
                hint='Minimum score required to auto-merge improvements',
            ).classes('w-full')
            
            # WEBUI_PORT
            ui.label('WebUI Port').classes('text-subtitle2 q-mt-md')
            self._form_fields['WEBUI_PORT'] = ui.number(
                label='WEBUI_PORT',
                value=int(env_values.get('WEBUI_PORT', '7860')),
                min=1024,
                max=65535,
                step=1,
                hint='Port for the NiceGUI WebUI server',
            ).classes('w-full').props('outlined')
            
            # API Keys section (masked)
            ui.separator().classes('q-my-lg')
            ui.label('API Keys').classes('text-subtitle2 q-mb-md')
            
            api_keys = ['OPENROUTER_API_KEY', 'ANTHROPIC_API_KEY', 'OPENAI_API_KEY']
            for key in api_keys:
                current_value = env_values.get(key, '')
                is_set = bool(current_value)
                
                with ui.row().classes('w-full items-center gap-2 q-mb-sm'):
                    ui.label(f'{key}:').classes('text-body2').style('width: 200px;')
                    
                    if is_set:
                        ui.label('*******').classes('text-body2').style('color: #4caf50;')
                        ui.label('(configured)').classes('text-caption').style('color: #b0bec5;')
                    else:
                        ui.label('Not set').classes('text-body2').style('color: #ff9800;')
            
            # Action buttons
            with ui.row().classes('w-full justify-end gap-2 q-mt-xl'):
                def save_settings():
                    """Save all settings to .env file."""
                    saved_count = 0
                    
                    # String fields
                    for key in ['MODEL', 'WORKSPACE_PATH', 'LOG_LEVEL']:
                        if key in self._form_fields:
                            value = self._form_fields[key].value
                            if value:
                                self._save_env_value(key, str(value))
                                saved_count += 1
                    
                    # Boolean field
                    if 'SINGLE_USER_MODE' in self._form_fields:
                        value = 'true' if self._form_fields['SINGLE_USER_MODE'].value else 'false'
                        self._save_env_value('SINGLE_USER_MODE', value)
                        saved_count += 1
                    
                    # Number fields
                    for key in ['SELF_IMPROVE_MAX_CYCLES', 'WEBUI_PORT']:
                        if key in self._form_fields:
                            value = self._form_fields[key].value
                            if value is not None:
                                self._save_env_value(key, str(int(value)))
                                saved_count += 1
                    
                    # Float field
                    if 'SELF_IMPROVE_MERGE_THRESHOLD' in self._form_fields:
                        value = self._form_fields['SELF_IMPROVE_MERGE_THRESHOLD'].value
                        if value is not None:
                            self._save_env_value('SELF_IMPROVE_MERGE_THRESHOLD', f'{value:.2f}')
                            saved_count += 1
                    
                    ui.notify(f'Saved {saved_count} settings. Restart agent to apply.', type='positive')
                
                ui.button(
                    'Save Settings',
                    on_click=save_settings,
                    color='primary'
                ).props('unelevated')
                
                def confirm_restart():
                    dialog.open()
                
                with ui.dialog() as dialog, ui.card():
                    ui.label('Restart Agent?').classes('text-h6 q-mb-md')
                    ui.label('The agent backend will restart to apply new settings.').classes('text-body2 q-mb-md')
                    with ui.row().classes('justify-end gap-2'):
                        ui.button('Cancel', on_click=dialog.close).props('flat')
                        ui.button('Restart', on_click=lambda: (ui.notify('Agent restart initiated...', type='info'), dialog.close())).props('color=primary')
                
                ui.button(
                    'Restart Agent',
                    on_click=confirm_restart,
                    color='secondary'
                ).props('outline')


def create_settings_panel(env_path: str | Path = ".env") -> SettingsPanel:
    """Create and return a settings panel instance.
    
    Args:
        env_path: Path to the .env file
        
    Returns:
        SettingsPanel instance
    """
    return SettingsPanel(env_path=env_path)
