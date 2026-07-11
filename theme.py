"""
theme.py
Simple light/dark theme manager for the task management app.
"""

LIGHT_COLORS = {
    "app_bg": "#f4f6fb",
    "panel_bg": "#ffffff",
    "toolbar_bg": "#2f4b7c",
    "toolbar_fg": "#ffffff",
    "btn_bg": "#e8eef7",
    "btn_fg": "#1f2d3d",
    "accent": "#3b6fd1",
    "accent_fg": "#ffffff",
    "text": "#1f2d3d",
    "muted_text": "#6b7785",
    "selected_bg": "#3b6fd1",
    "selected_fg": "#ffffff",
    "status_bg": "#f0f2f7",
    "status_fg": "#1f2d3d",
}

DARK_COLORS = {
    "app_bg": "#1f2430",
    "panel_bg": "#282f42",
    "toolbar_bg": "#171b25",
    "toolbar_fg": "#f4f6fb",
    "btn_bg": "#3a4160",
    "btn_fg": "#f4f6fb",
    "accent": "#7aa7ff",
    "accent_fg": "#1f2430",
    "text": "#f4f6fb",
    "muted_text": "#a3b0d1",
    "selected_bg": "#7aa7ff",
    "selected_fg": "#1f2430",
    "status_bg": "#232936",
    "status_fg": "#f4f6fb",
}


class ThemeManager:
    def __init__(self, mode="light"):
        self.mode = mode
        self.colors = LIGHT_COLORS if mode == "light" else DARK_COLORS

    def toggle(self):
        self.mode = "dark" if self.mode == "light" else "light"
        self.colors = LIGHT_COLORS if self.mode == "light" else DARK_COLORS
