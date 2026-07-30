"""Aion brand theme colors and CSS injection for NiceGUI.

This module defines the visual identity for Aion:
- Dark theme with deep blue backgrounds
- Electric blue accents
- Professional terminal feel
"""

from __future__ import annotations

from nicegui import ui

# Aion Brand Colors
COLOR_BACKGROUND = "#1a1a2e"  # Deep blue for backgrounds
COLOR_ACCENT = "#4fc3f7"  # Electric blue for highlights
COLOR_TEXT_PRIMARY = "#ffffff"  # Clean white for primary text
COLOR_TEXT_SECONDARY = "#b0bec5"  # Soft grey for secondary text
COLOR_SUCCESS = "#4caf50"  # Green for success states
COLOR_WARNING = "#ff9800"  # Amber for warnings
COLOR_ERROR = "#f44336"  # Red for errors
COLOR_CARD_BACKGROUND = "#252542"  # Slightly lighter than background for cards

# Font settings
FONT_FAMILY_UI = "Roboto, sans-serif"
FONT_FAMILY_CODE = "Roboto Mono, monospace"

# Layout dimensions
SIDEBAR_WIDTH = "250px"
RIGHT_PANEL_WIDTH = "300px"
BORDER_RADIUS = "4px"


def inject_theme() -> None:
    """Inject Aion brand CSS into the NiceGUI app.
    
    This should be called once during app initialization.
    Applies dark theme, custom colors, fonts, and layout styling.
    """
    # Add Google Fonts
    ui.add_head_html('<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700&family=Roboto+Mono:wght@300;400;500&display=swap" rel="stylesheet">')
    
    # Inject custom CSS
    ui.add_head_html(f"""
        <style>
            /* Global styles */
            body {{
                background-color: {COLOR_BACKGROUND} !important;
                color: {COLOR_TEXT_PRIMARY} !important;
                font-family: {FONT_FAMILY_UI};
            }}
            
            /* Override NiceGUI dark mode defaults */
            .body--dark {{
                background-color: {COLOR_BACKGROUND} !important;
            }}
            
            /* Card styling */
            .q-card {{
                background-color: {COLOR_CARD_BACKGROUND} !important;
                border-radius: {BORDER_RADIUS} !important;
                border: 1px solid rgba(79, 195, 247, 0.1) !important;
            }}
            
            /* Input fields */
            .q-field__native, .q-field__input {{
                color: {COLOR_TEXT_PRIMARY} !important;
            }}
            
            /* Buttons - accent color */
            .q-btn.primary {{
                background-color: {COLOR_ACCENT} !important;
                color: {COLOR_BACKGROUND} !important;
                font-weight: 500;
            }}
            
            /* Code blocks */
            code, pre {{
                font-family: {FONT_FAMILY_CODE} !important;
                background-color: #0f0f1a !important;
                border-radius: {BORDER_RADIUS} !important;
            }}
            
            /* Scrollbar styling */
            ::-webkit-scrollbar {{
                width: 8px;
                height: 8px;
            }}
            
            ::-webkit-scrollbar-track {{
                background: {COLOR_BACKGROUND};
            }}
            
            ::-webkit-scrollbar-thumb {{
                background: {COLOR_ACCENT};
                border-radius: 4px;
            }}
            
            ::-webkit-scrollbar-thumb:hover {{
                background: #29b6f6;
            }}
            
            /* Links */
            a {{
                color: {COLOR_ACCENT} !important;
            }}
            
            /* Badge styling */
            .badge-success {{
                background-color: {COLOR_SUCCESS};
                color: white;
                padding: 2px 8px;
                border-radius: {BORDER_RADIUS};
                font-size: 0.75rem;
            }}
            
            .badge-warning {{
                background-color: {COLOR_WARNING};
                color: white;
                padding: 2px 8px;
                border-radius: {BORDER_RADIUS};
                font-size: 0.75rem;
            }}
            
            .badge-error {{
                background-color: {COLOR_ERROR};
                color: white;
                padding: 2px 8px;
                border-radius: {BORDER_RADIUS};
                font-size: 0.75rem;
            }}
            
            /* Chat message bubbles */
            .chat-user {{
                background-color: {COLOR_ACCENT} !important;
                color: {COLOR_BACKGROUND} !important;
                border-radius: {BORDER_RADIUS} !important;
            }}
            
            .chat-agent {{
                background-color: {COLOR_CARD_BACKGROUND} !important;
                color: {COLOR_TEXT_PRIMARY} !important;
                border-radius: {BORDER_RADIUS} !important;
                border: 1px solid rgba(79, 195, 247, 0.2) !important;
            }}
            
            /* Sidebar */
            .q-drawer {{
                background-color: {COLOR_CARD_BACKGROUND} !important;
                border-right: 1px solid rgba(79, 195, 247, 0.1) !important;
            }}
            
            /* Right panel */
            .right-panel {{
                background-color: {COLOR_CARD_BACKGROUND} !important;
                border-left: 1px solid rgba(79, 195, 247, 0.1) !important;
            }}
            
            /* Top bar */
            .top-bar {{
                background-color: {COLOR_CARD_BACKGROUND} !important;
                border-bottom: 1px solid rgba(79, 195, 247, 0.1) !important;
            }}
            
            /* Status dot */
            .status-dot {{
                width: 8px;
                height: 8px;
                border-radius: 50%;
                display: inline-block;
            }}
            
            .status-connected {{
                background-color: {COLOR_SUCCESS};
            }}
            
            .status-disconnected {{
                background-color: {COLOR_ERROR};
            }}
            
            /* Thinking indicator animation */
            @keyframes pulse-accent {{
                0%, 100% {{ opacity: 1; }}
                50% {{ opacity: 0.5; }}
            }}
            
            .thinking-indicator {{
                animation: pulse-accent 1.5s ease-in-out infinite;
                color: {COLOR_ACCENT};
            }}
        </style>
    """)


def apply_dark_theme() -> None:
    """Apply NiceGUI dark mode globally."""
    ui.dark_mode(True)
