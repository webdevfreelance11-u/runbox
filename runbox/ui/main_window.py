#!/usr/bin/env python3
"""Main Window for RunBox - sets up the five-layout area interface."""

import sys
import os
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QSplitter,
    QFrame,
    QLineEdit,
)
from PySide6.QtCore import Qt

from core.config import settings
from core.sandbox_manager import SandboxManager
from core.service_controller import ServiceController
from ui.preview_panel import PreviewPanel


class MainWindow(QMainWindow):
    """Main RunBox window with five layout areas."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("RunBox")
        self.resize(1400, 900)

        # Initialize core modules
        self.sandbox_manager = SandboxManager()
        self.service_controller = ServiceController()

        # Central widget and main layout
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # --- Top Bar ---
        self.top_bar = QFrame()
        self.top_bar.setFixedHeight(36)
        self.top_bar.setStyleSheet(
            "background: #2a2a2a; color: #e0e0e0; border: none;"
        )
        top_layout = QHBoxLayout(self.top_bar)
        top_layout.setContentsMargins(12, 0, 12, 0)
        self.title_label = QLabel("RunBox")
        self.title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.temp_indicator = QLabel("Temporary session")
        self.temp_indicator.setStyleSheet(
            "background: #e53935; color: white; padding: 2px 6px; "
            "border-radius: 3px; font-size: 10px; margin-left: 12px;"
        )
        self.temp_indicator.hide()
        top_layout.addWidget(self.title_label)
        top_layout.addStretch()
        top_layout.addWidget(self.temp_indicator)
        main_layout.addWidget(self.top_bar)

        # --- Main Splitter (Sidebar | Center | Right Panel) ---
        self.main_splitter = QSplitter(Qt.Horizontal)

        # --- Sidebar (Project name, file tree, Run from URL field) ---
        self.sidebar = QWidget()
        self.sidebar.setFixedWidth(260)
        self.sidebar.setStyleSheet(
            "background: #212121; color: #e0e0e0; border: none;"
        )
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(8, 8, 8, 8)
        sidebar_layout.setSpacing(8)
        self.url_label = QLabel("Run from URL or drop project here")
        self.url_label.setStyleSheet("font-size: 12px; color: #aaa;")
        self.url_field = QLinePlaceholder()
        self.url_field.setPlaceholderText("local folder | website URL | Git repo")
        self.file_tree = QFileTreeWidget()
        sidebar_layout.addWidget(self.url_label)
        sidebar_layout.addWidget(self.url_field)
        sidebar_layout.addWidget(self.file_tree)
        self.main_splitter.addWidget(self.sidebar)

        # --- Center (Live preview via PreviewPanel) ---
        self.center = QWidget()
        self.center.setStyleSheet("background: #1e1e1e; color: #e0e0e0; border: none;")
        center_layout = QVBoxLayout(self.center)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)
        
        # Initialize the PreviewPanel with core modules
        self.preview_panel = PreviewPanel(
            self.sandbox_manager, 
            self.service_controller,
            parent=self.center
        )
        # Connect URL field - press Enter to load project
        self.url_field.edit.returnPressed.connect(
            lambda: self.preview_panel._show_error(
                f"URL entered: {self.url_field.edit.text()[:50]}"
            )
        )
        self.preview_panel.reload_btn.clicked.connect(self.preview_panel.reload_page)
        self.preview_panel.stop_btn.clicked.connect(self.preview_panel.stop_project)
        
        center_layout.addWidget(self.preview_panel)
        self.main_splitter.addWidget(self.center)

        # --- Right Panel (OpenCode chat, diffs, Before/After slider) ---
        self.right_panel = QWidget()
        self.right_panel.setFixedWidth(300)
        self.right_panel.setStyleSheet(
            "background: #212121; color: #e0e0e0; border: none;"
        )
        right_layout = QVBoxLayout(self.right_panel)
        right_layout.setContentsMargins(8, 8, 8, 8)
        right_layout.setSpacing(8)
        self.opencode_label = QLabel("OpenCode Panel\n(AI redesign & create new)")
        self.opencode_label.setStyleSheet("font-size: 12px; color: #aaa;")
        right_layout.addWidget(self.opencode_label)
        self.main_splitter.addWidget(self.right_panel)

        main_layout.addWidget(self.main_splitter)

        # --- Bottom Panel (Logs, terminal, network, database viewer) ---
        self.bottom_panel = QWidget()
        self.bottom_panel.setFixedHeight(220)
        self.bottom_panel.setStyleSheet(
            "background: #212121; color: #e0e0e0; border: none;"
        )
        bottom_layout = QHBoxLayout(self.bottom_panel)
        bottom_layout.setContentsMargins(8, 8, 8, 8)
        bottom_layout.setSpacing(8)

        self.logs_tab = QLabel("Logs Panel\nServer output, PHP errors, JS console errors will appear here")
        self.logs_tab.setStyleSheet("background: #424242; padding: 12px;")
        self.logs_tab.setAlignment(Qt.AlignCenter)

        self.database_tab = QLabel("Database Viewer\nBrowse tables, run SQL imports will appear here")
        self.database_tab.setStyleSheet("background: #424242; padding: 12px;")
        self.database_tab.setAlignment(Qt.AlignCenter)

        bottom_layout.addWidget(self.logs_tab)
        bottom_layout.addWidget(self.database_tab)
        main_layout.addWidget(self.bottom_panel)

        # Set splitter proportions: 260 + 300 + rest
        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setStretchFactor(2, 0)

        # Window setup
        self.setStyleSheet(
            """
            QMainWindow { background: #1e1e1e; }
            QLabel { selection-background-color: #3f51b5; }
        """
        )


class QLinePlaceholder(QWidget):
    """A simple line edit placeholder widget."""

    def __init__(self):
        super().__init__()
        self.edit = QLineEdit(self)
        self.edit.setPlaceholderText("")
        self.edit.setStyleSheet(
            "background: #3a3a3a; color: #e0e0e0; border: 1px solid #555; "
            "border-radius: 4px; padding: 6px; font-size: 13px;"
        )
        # Connect returnPressed signal to a callback
        self.edit.returnPressed.connect(self._on_return_pressed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.edit)

    def _on_return_pressed(self):
        """Called when Enter is pressed in the line edit."""
        # Emit a custom signal or just do nothing by default
        pass

    def setPlaceholderText(self, text):
        """Set the placeholder text for the embedded QLineEdit."""
        self.edit.setPlaceholderText(text)


class QFileTreeWidget(QWidget):
    """Simple file tree widget for the sidebar."""

    def __init__(self):
        super().__init__()
        self.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.label = QLabel("Project files will appear here")
        self.label.setStyleSheet("font-size: 12px; color: #aaa; padding: 20px;")
        self.label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())