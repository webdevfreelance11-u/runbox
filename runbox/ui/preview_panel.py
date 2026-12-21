#!/usr/bin/env python3
"""Preview panel for RunBox - displays the live project preview using QtWebEngine."""

import os
from pathlib import Path
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QLineEdit, QPushButton, QComboBox, QFrame, QSizePolicy)
from PySide6.QtCore import Qt, QUrl, QSize, QTimer
from PySide6.QtWebEngineWidgets import QWebEngineView
from core.project_detector import detect, ProjectType
from core.db_viewer import DBViewer
import watchdog.events
import watchdog.observers


class PreviewPanel(QWidget):
    """Preview panel that displays the live project running in a web view."""
    
    def __init__(self, sandbox_manager: 'SandboxManager', service_controller: 'ServiceController', 
                 parent=None):
        """Initialize the preview panel.
        
        Args:
            sandbox_manager: SandboxManager instance for project handling
            service_controller: ServiceController instance for starting/stopping services
            parent: Parent widget
        """
        super().__init__(parent)
        self.sandbox_manager = sandbox_manager
        self.service_controller = service_controller
        self.current_project_dir = None
        self.current_processes = []
        self.live_reload_observer = None
        self.db_viewer = DBViewer(sandbox_dir=self.sandbox_manager.base_dir if hasattr(self.sandbox_manager, 'base_dir') else None)
        
        self.setMinimumSize(800, 600)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Toolbar
        toolbar = QFrame()
        toolbar.setFixedHeight(40)
        toolbar.setStyleSheet("background: #2a2a2a; border: none;")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(8, 0, 8, 0)
        
        # URL bar
        self.url_label = QLabel("URL:")
        self.url_label.setStyleSheet("color: #e0e0e0; font-size: 12px;")
        toolbar_layout.addWidget(self.url_label)
        
        self.url_field = QLineEdit()
        self.url_field.setPlaceholderText("http://127.0.0.1:PORT or file:///path/index.html")
        self.url_field.setStyleSheet("""
            QLineEdit {
                background: #3a3a3a; color: #e0e0e0; border: 1px solid #555;
                border-radius: 4px; padding: 6px; font-size: 13px;
            }
        """)
        toolbar_layout.addWidget(self.url_field, 1)
        
        # Device selector
        self.device_label = QLabel("Device:")
        self.device_label.setStyleSheet("color: #e0e0e0; font-size: 12px; margin-left: 12px;")
        toolbar_layout.addWidget(self.device_label)
        
        self.device_selector = QComboBox()
        self.device_selector.addItems(["Desktop", "Tablet", "Mobile"])
        self.device_selector.setStyleSheet("""
            QComboBox {
                background: #3a3a3a; color: #e0e0e0; border: 1px solid #555;
                border-radius: 4px; padding: 6px; min-width: 100px;
            }
            QComboBox QAbstractItemView {
                background: #2a2a2a; color: #e0e0e0;
            }
        """)
        toolbar_layout.addWidget(self.device_selector)
        
        # Controls
        self.reload_btn = QPushButton("Reload")
        self.reload_btn.setStyleSheet("""
            QPushButton {
                background: #4a90e2; color: white; border: none; border-radius: 4px;
                padding: 6px 12px; font-size: 12px;
            }
            QPushButton:hover { background: #357abd; }
        """)
        self.reload_btn.clicked.connect(self.reload_page)
        toolbar_layout.addWidget(self.reload_btn)
        
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background: #e53935; color: white; border: none; border-radius: 4px;
                padding: 6px 12px; font-size: 12px; margin-left: 8px;
            }
            QPushButton:hover { background: #b71c1c; }
        """)
        self.stop_btn.clicked.connect(self.stop_project)
        toolbar_layout.addWidget(self.stop_btn)

        # Database viewer button
        self.db_btn = QPushButton("DB")
        self.db_btn.setStyleSheet("""
            QPushButton {
                background: #6a1b9a; color: white; border: none; border-radius: 4px;
                padding: 6px 8px; font-size: 11px;
            }
            QPushButton:hover { background: #7b1fa2; }
        """)
        self.db_btn.setToolTip("Open database viewer")
        self.db_btn.clicked.connect(self._open_db_viewer)
        toolbar_layout.addWidget(self.db_btn)
        
        main_layout.addWidget(toolbar)
        
        # Web view
        self.web_view = QWebEngineView()
        self.web_view.setStyleSheet("background: #424242;")
        self.web_view.setMinimumHeight(500)
        main_layout.addWidget(self.web_view, 1)
        
        # Status bar
        self.status_bar = QLabel("No project loaded - drop a project or use 'Open Folder'")
        self.status_bar.setStyleSheet("""
            QLabel {
                background: #212121; color: #aaa; padding: 8px;
                font-size: 12px; border: none;
            }
        """)
        self.status_bar.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.status_bar)
        
        # Set up live reload timer
        self.reload_timer = QTimer()
        self.reload_timer.timeout.connect(self._check_file_changes)
        self.reload_timer.start(1000)  # Check every second
        
        # File change tracking
        self.last_file_snapshot = set()
    
    def load_project(self, project_dir: Path):
        """Load a project into the preview panel.
        
        Args:
            project_dir: Path to the project directory in the sandbox
        """
        self.current_project_dir = Path(project_dir)
        self.status_bar.setText(f"Loading project: {self.current_project_dir.name}")
        
        # Detect project type
        project_info = detect(self.current_project_dir)
        self._update_status(f"Project type: {project_info.project_type}")
        
        # Determine how to run the project
        self._start_project(project_info)
    
    def _start_project(self, project_info):
        """Start the appropriate service for the project type.
        
        Args:
            project_info: ProjectInfo from the detector
        """
        # Stop any existing project
        self.stop_project()
        
        mode = project_info.project_type
        
        if mode == ProjectType.STATIC:
            self._start_static_server(project_info)
        elif mode == ProjectType.PHP:
            self._start_php_server(project_info)
        elif mode == ProjectType.NODE:
            self._start_node_server(project_info)
        elif mode == ProjectType.PYTHON:
            self._start_python_runtime(project_info)
        elif mode == ProjectType.MOBILE:
            self._open_in_phone_mode(project_info)
        else:
            self._show_error(f"Project detection: {project_info.reason}")
    
    def _start_static_server(self, project_info):
        """Start a static file server for the project."""
        try:
            sandbox_dir = self.sandbox_manager.base_dir
            # Find a free port
            port = self._find_free_port()
            
            # Build the launch command
            project_path = str(self.current_project_dir.resolve())
            cmd = [
                "python3", "-m", "http.server", str(port),
                "--directory", project_path
            ]
            
            # Start the process
            import subprocess
            proc = subprocess.Popen(
                cmd,
                cwd=str(sandbox_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.current_processes.append(proc)
            
            # Wait for it to start
            import time
            time.sleep(1)
            
            # Check if process is still running
            if proc.poll() is not None:
                self._show_error("Static server failed to start")
                return
            
            # Build the URL
            url = f"http://127.0.0.1:{port}"
            self.url_field.setText(url)
            self.web_view.load(QUrl(url))
            self.status_bar.setText(f"Static server running on port {port}")
            
            # Set up live reload
            self._setup_live_reload(project_path)
            
        except Exception as e:
            self._show_error(f"Failed to start static server: {str(e)}")
    
    def _start_php_server(self, project_info):
        """Start PHP built-in web server."""
        try:
            port = self._find_free_port()
            project_path = str(self.current_project_dir.resolve())
            
            cmd = ["php", "-S", f"127.0.0.1:{port}", "-t", project_path]
            import subprocess
            proc = subprocess.Popen(
                cmd,
                cwd=str(self.sandbox_manager.base_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.current_processes.append(proc)
            
            import time
            time.sleep(1)
            
            if proc.poll() is not None:
                self._show_error("PHP server failed to start")
                return
            
            url = f"http://127.0.0.1:{port}"
            self.url_field.setText(url)
            self.web_view.load(QUrl(url))
            self.status_bar.setText(f"PHP server running on port {port}")
            
            self._setup_live_reload(project_path)
            
        except Exception as e:
            self._show_error(f"Failed to start PHP server: {str(e)}")
    
    def _start_node_server(self, project_info):
        """Start Node.js development server."""
        try:
            port = self._find_free_port()
            project_path = str(self.current_project_dir.resolve())
            
            # Check for package.json and dev scripts
            import json
            pkg_path = Path(project_path) / "package.json"
            script_cmd = None
            
            if pkg_path.exists():
                try:
                    with open(pkg_path) as f:
                        pkg = json.load(f)
                    scripts = pkg.get("scripts", {})
                    if "dev" in scripts:
                        script_cmd = scripts["dev"]
                    elif "start" in scripts:
                        script_cmd = scripts["start"]
                except Exception:
                    pass
            
            import subprocess
            proc = None
            
            if script_cmd:
                # Use the defined script
                cmd = ["node", script_cmd]
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(self.sandbox_manager.base_dir),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
            else:
                # Simple inline server using a temp JS file
                js_file = Path(project_path) / "runbox_server.js"
                js_file.write_text(
                    f"const http = require('http');\n"
                    f"const server = http.createServer((req, res) => {{\n"
                    f"  res.writeHead(200, {{'Content-Type': 'text/html'}});\n"
                    f"  res.end('<h1>RunBox Node Preview</h1>');\n"
                    f"}});\n"
                    f"server.listen({port}, '127.0.0.1');\n"
                )
                cmd = ["node", str(js_file)]
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(self.sandbox_manager.base_dir),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
            
            self.current_processes.append(proc)
            
            import time
            time.sleep(1)
            
            if proc.poll() is not None:
                stdout, stderr = proc.communicate()
                self._show_error(f"Node server failed to start: {stderr.decode(errors='replace')}")
                # Clean up the temp JS file
                try:
                    js_file.unlink()
                except:
                    pass
                return
            
            url = f"http://127.0.0.1:{port}"
            self.url_field.setText(url)
            self.web_view.load(QUrl(url))
            self.status_bar.setText(f"Node server running on port {port}")
            
            # Clean up the temp JS file after starting
            try:
                js_file.unlink()
            except:
                pass
            
        except Exception as e:
            self._show_error(f"Failed to start Node server: {str(e)}")
    
    def _start_python_runtime(self, project_info):
        """Start Python Flask/Django/FastAPI app."""
        try:
            port = self._find_free_port()
            project_path = str(self.current_project_dir.resolve())
            
            # Check for common entry points
            app_file = None
            for fname in ["app.py", "manage.py", "wsgi.py"]:
                fpath = Path(project_path) / fname
                if fpath.exists():
                    app_file = fname
                    break
            
            cmd = ["python3"]
            if app_file == "manage.py":
                cmd.extend(["manage.py", "runserver", f"127.0.0.1:{port}"])
            elif app_file:
                cmd.extend([app_file])
            else:
                # Simple Flask app
                cmd = ["python3", "-c", f"""
import sys
sys.path.insert(0, {project_path!r})
from flask import Flask
app = Flask(__name__)
app.run(host='127.0.0.1', port={port})
"""]
            
            import subprocess
            proc = subprocess.Popen(
                cmd,
                cwd=str(self.sandbox_manager.base_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.current_processes.append(proc)
            
            import time
            time.sleep(1)
            
            if proc.poll() is not None:
                self._show_error("Python runtime failed to start")
                return
            
            url = f"http://127.0.0.1:{port}"
            self.url_field.setText(url)
            self.web_view.load(QUrl(url))
            self.status_bar.setText(f"Python runtime running on port {port}")
            
        except Exception as e:
            self._show_error(f"Failed to start Python runtime: {str(e)}")
    
    def _open_in_phone_mode(self, project_info):
        """Open project in phone mode display."""
        self.status_bar.setText("Phone Mode - opening in separate viewer")
        # TODO: Integrate with phone_frame.py
        self._show_error("Phone Mode not fully implemented in this preview")
    
    def _find_free_port(self):
        """Find a free TCP port."""
        import socket
        for port in range(3000, 9000):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(("127.0.0.1", port))
                    return port
                except OSError:
                    continue
        raise OSError("No free port available")
    
    def _setup_live_reload(self, project_path):
        """Set up file watcher for live reload."""
        # Import watchdog for file change detection
        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler
            
            class ReloadHandler(FileSystemEventHandler):
                def __init__(self, panel):
                    self.panel = panel
                
                def on_modified(self, event):
                    if event.is_directory:
                        return
                    # Debounce: only reload after 500ms of no changes
                    import threading
                    threading.Timer(0.5, self.panel._refresh_page).start()
                
                def on_created(self, event):
                    if event.is_directory:
                        return
                    import threading
                    threading.Timer(0.5, self.panel._refresh_page).start()
            
            event_handler = ReloadHandler(self)
            self.live_reload_observer = Observer()
            self.live_reload_observer.schedule(
                event_handler, 
                str(project_path), 
                recursive=True
            )
            self.live_reload_observer.start()
            
        except ImportError:
            pass  # watchdog not available, use timer-based check
    
    def _check_file_changes(self):
        """Check for file changes (fallback when watchdog not available)."""
        try:
            if self.current_project_dir and self.current_project_dir.exists():
                current_files = set()
                for f in self.current_project_dir.rglob("*"):
                    if f.is_file():
                        current_files.add(str(f))
                
                if self.last_file_snapshot and current_files != self.last_file_snapshot:
                    # Files changed, refresh
                    self._refresh_page()
                
                self.last_file_snapshot = current_files
        except Exception:
            pass
    
    def _refresh_page(self):
        """Reload the web page."""
        if self.url_field.text():
            self.reload_page()
    
    def reload_page(self):
        """Force reload the current page."""
        url = self.url_field.text()
        if url:
            self.web_view.load(QUrl(url))
            self.status_bar.setText("Page reloaded")
    
    def stop_project(self):
        """Stop the currently running project."""
        for proc in self.current_processes:
            try:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except:
                    proc.kill()
            except:
                pass
        self.current_processes = []
        
        # Stop live reload observer
        if self.live_reload_observer:
            self.live_reload_observer.stop()
            self.live_reload_observer.join()
            self.live_reload_observer = None

        self.url_field.clear()
        self.status_bar.setText("Project stopped")
        self.web_view.load(QUrl("about:blank"))

    def _open_db_viewer(self):
        """Open the database viewer dialog."""
        # In a full implementation, this would show a modal dialog
        # For now, show the database info in the status bar
        tables = self.db_viewer.get_tables()
        if tables:
            table_names = [t['name'] for t in tables]
            self._show_error(f"Database tables: {', '.join(table_names)}")
        else:
            self._show_error("No database loaded - start a PHP project with SQL dump")
    
    def _show_error(self, message):
        """Show an error message in the status bar."""
        self.status_bar.setStyleSheet("""
            QLabel {
                background: #e53935; color: white; padding: 8px;
                font-size: 12px; border: none;
            }
        """)
        self.status_bar.setText(message)
    
    def reset_style(self):
        """Reset status bar to default style."""
        self.status_bar.setStyleStream("""
            QLabel {
                background: #212121; color: #aaa; padding: 8px;
                font-size: 12px; border: none;
            }
        """)
        self.status_bar.setText("No project loaded - drop a project or use 'Open Folder'")


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication
    from core.config import settings
    from core.sandbox_manager import SandboxManager
    from core.service_controller import ServiceController
    
    app = QApplication(sys.argv)
    sandbox = SandboxManager()
    controller = ServiceController()
    
    # Create a test project
    test_dir = tempfile.mkdtemp()
    try:
        (Path(test_dir) / "index.html").write_text("<html><body><h1>Hello RunBox</h1></body></html>")
        (Path(test_dir) / "style.css").write_text("body { color: black; }")
        
        panel = PreviewPanel(sandbox, controller)
        panel.load_project(test_dir)
        panel.show()
        sys.exit(app.exec())
    finally:
        shutil.rmtree(test_dir)