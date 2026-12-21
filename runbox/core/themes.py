#!/usr/bin/env python3
"""Themes and settings for RunBox - dark and light theme support."""

import os
from pathlib import Path
from core.config import settings


class ThemeManager:
    """Manages dark and light themes for RunBox."""

    # CSS themes
    THEMES = {
        "dark": {
            "name": "Dark",
            "primary_bg": "#1e1e1e",
            "secondary_bg": "#212121",
            "accent": "#3f51b5",
            "text_primary": "#e0e0e0",
            "text_secondary": "#aaa",
            "error": "#e53935",
            "success": "#4caf50",
            "border": "#424242",
        },
        "light": {
            "name": "Light",
            "primary_bg": "#fafafa",
            "secondary_bg": "#eeeeee",
            "accent": "#3f51b5",
            "text_primary": "#212121",
            "text_secondary": "#666",
            "error": "#e53935",
            "success": "#4caf50",
            "border": "#e0e0e0",
        },
    }

    def __init__(self, initial_theme: str = None):
        """Initialize the theme manager.

        Args:
            initial_theme: Initial theme name ("dark" or "light")
        """
        self.current_theme = initial_theme or settings.THEME
        if self.current_theme not in self.THEMES:
            self.current_theme = "dark"

    def get_theme(self):
        """Get the current theme configuration.

        Returns:
            Dictionary with theme colors and settings
        """
        return self.THEMES.get(self.current_theme, self.THEMES["dark"])

    def switch_theme(self, theme_name: str):
        """Switch to a different theme.

        Args:
            theme_name: Theme name ("dark" or "light")
        """
        if theme_name in self.THEMES:
            self.current_theme = theme_name
            # In a full implementation, this would update the application's stylesheet
            settings.THEME = theme_name

    def apply_stylesheet(self, widget):
        """Apply the current theme's stylesheet to a widget.

        Args:
            widget: Qt widget to apply the stylesheet to
        """
        theme = self.get_theme()
        stylesheet = self._generate_stylesheet(theme)
        widget.setStyleSheet(stylesheet)

    def _generate_stylesheet(self, theme):
        """Generate a Qt stylesheet from the theme configuration.

        Args:
            theme: Theme dictionary

        Returns:
            Qt stylesheet string
        """
        primary_bg = theme["primary_bg"]
        secondary_bg = theme["secondary_bg"]
        accent = theme["accent"]
        text_primary = theme["text_primary"]
        text_secondary = theme["text_secondary"]
        border = theme["border"]
        error = theme["error"]
        success = theme["success"]

        stylesheet = """
            QWidget { background-color: """ + primary_bg + """; color: """ + text_primary + """; }
            QMainWindow { background-color: """ + primary_bg + """; }
            QPushButton {
                background-color: """ + accent + """; color: white; border: none; border-radius: 4px; padding: 6px 12px;
            }
            QPushButton:hover { background-color: """ + self._darken_color(accent) + """; }
            QLabel { color: """ + text_primary + """; }
            QLineEdit { border: 1px solid """ + border + """; border-radius: 4px; padding: 6px; background-color: """ + secondary_bg + """; }
            QFrame { border: none; background-color: """ + secondary_bg + """; }
            QSplitter::handle { background-color: """ + border + """; width: 2px; }
            QTabBar::tab { background-color: """ + secondary_bg + """; padding: 8px 12px; margin-right: 2px; }
            QTabBar::tab:selected { background-color: """ + primary_bg + """; }
        """

        return stylesheet

    @staticmethod
    def _darken_color(color_hex):
        """Darken a hex color by 20%.

        Args:
            color_hex: Hex color string (e.g., '#3f51b5')

        Returns:
            Darkened hex color string
        """
        # Remove # if present
        hex_color = color_hex.lstrip("#")
        # Parse RGB values
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        # Darken by 20%
        r = max(0, r - int(0.2 * 255))
        g = max(0, g - int(0.2 * 255))
        b = max(0, b - int(0.2 * 255))
        return "#" + format(r, "02x") + format(g, "02x") + format(b, "02x")


class SettingsManager:
    """Manages application settings persistence."""

    SETTINGS_FILE = "runbox_settings.json"

    @staticmethod
    def save_settings(settings_dict: dict):
        """Save settings to a JSON file.

        Args:
            settings_dict: Dictionary of settings to save
        """
        try:
            settings_path = Path(__file__).parent.parent / ".." / ".." / SETTINGS_FILE
            settings_path = settings_path.resolve()
            with open(settings_path, "w") as f:
                json.dump(settings_dict, f, indent=2)
        except Exception:
            # If we can't save to the expected location, try the current directory
            try:
                with open(SETTINGS_FILE, "w") as f:
                    json.dump(settings_dict, f, indent=2)
            except Exception:
                pass

    @staticmethod
    def load_settings() -> dict:
        """Load settings from a JSON file.

        Returns:
            Dictionary of loaded settings
        """
        try:
            settings_path = Path(__file__).parent.parent / ".." / ".." / SETTINGS_FILE
            settings_path = settings_path.resolve()
            with open(settings_path, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            # Return default settings
            return {
                "theme": "dark",
                "ai_provider": "openai",
                "ai_model": "gpt-4o",
                "default_device": "desktop",
            }

    @staticmethod
    def reset_settings():
        """Reset settings to defaults."""
        default_settings = {
            "theme": "dark",
            "ai_provider": "openai",
            "ai_model": "gpt-4o",
            "default_device": "desktop",
        }
        SettingsManager.save_settings(default_settings)


# Simple test
if __name__ == "__main__":
    print("=== Theme Manager Test ===\n")

    # Test dark theme
    tm = ThemeManager("dark")
    theme = tm.get_theme()
    print("Dark theme:")
    print("  Name: " + theme["name"])
    print("  Primary BG: " + theme["primary_bg"])
    print("  Accent: " + theme["accent"])
    print("  Text primary: " + theme["text_primary"])

    # Test light theme
    tm.switch_theme("light")
    theme = tm.get_theme()
    print("\nLight theme:")
    print("  Name: " + theme["name"])
    print("  Primary BG: " + theme["primary_bg"])
    print("  Accent: " + theme["accent"])

    # Test theme switch
    print("\nTheme switch test: dark -> light -> dark")
    tm.switch_theme("dark")
    theme = tm.get_theme()
    print("  Current theme: " + theme["name"])

    print("\n=== Theme Manager Test Completed ===")