#!/usr/bin/env python3
"""Input methods for RunBox - drag-and-drop, folder browse, URL, APK handling."""

import os
import sys
import tempfile
import shutil
import json
import subprocess
from pathlib import Path
from core.sandbox_manager import SandboxManager
from core.project_detector import detect, ProjectType


class InputMethods:
    """Handles all input methods for loading projects into RunBox."""

    def __init__(self, sandbox_manager):
        """Initialize input methods.

        Args:
            sandbox_manager: SandboxManager instance for workspace handling
        """
        self.sandbox_manager = sandbox_manager

    def drop_project(self, file_path):
        """Handle drag-and-drop of a project file or folder.

        Args:
            file_path: Path to the dropped file or folder

        Returns:
            Dictionary with loading status and project info
        """
        file_path = Path(file_path)

        if not file_path.exists():
            return {
                "success": False,
                "error": "Path not found: " + str(file_path),
                "project_info": None,
            }

        # If it's a ZIP file, extract it
        if file_path.suffix.lower() == ".zip":
            return self._handle_zip(file_path)

        # If it's an APK file, show warning
        if file_path.suffix.lower() == ".apk":
            return self._handle_apk(file_path)

        # If it's a folder, load it directly
        if file_path.is_dir():
            return self._load_folder(file_path)

        # If it's a single file, load its parent folder
        return self._load_folder(file_path.parent)

    def _handle_zip(self, zip_path):
        """Handle ZIP file import.

        Args:
            zip_path: Path to the ZIP file

        Returns:
            Dictionary with loading status and project info
        """
        # Create a new workspace
        workspace = self.sandbox_manager.create_workspace("zip_import")

        # Extract the ZIP with zip-slip protection
        try:
            # Use shutil.unpack_archive which has some protection
            extract_to = workspace / "project"
            shutil.unpack_archive(str(zip_path), str(extract_to), "zip")

            # Load the extracted project
            return self._load_folder(extract_to)

        except Exception as e:
            return {
                "success": False,
                "error": "Failed to extract ZIP: " + str(e),
                "project_info": None,
            }

    def _handle_apk(self, apk_path):
        """Handle APK file import.

        Args:
            apk_path: Path to the APK file

        Returns:
            Dictionary with loading status and project info
        """
        # Create a workspace for the APK
        workspace = self.sandbox_manager.create_workspace("apk_import")

        # Copy the APK to the workspace
        try:
            shutil.copy2(str(apk_path), str(workspace / "app.apk"))
        except Exception as e:
            return {
                "success": False,
                "error": "Failed to copy APK: " + str(e),
                "project_info": None,
            }

        # Detect project type (APK detection)
        from core.project_detector import detect

        project_info = detect(workspace)

        return {
            "success": True,
            "warning": "APK file - best effort via Android runtime layer",
            "project_info": project_info,
            "mode": "phone_mode",
            "compatibility_warning": True,
        }

    def _load_folder(self, folder_path):
        """Load a project folder.

        Args:
            folder_path: Path to the project folder

        Returns:
            Dictionary with loading status and project info
        """
        # Create a new workspace
        workspace = self.sandbox_manager.create_workspace(folder_path.name)

        # Copy the project files into the sandbox
        try:
            self.sandbox_manager.copy_project(folder_path, workspace)
        except Exception as e:
            return {
                "success": False,
                "error": "Failed to copy project: " + str(e),
                "project_info": None,
            }

        # Detect project type
        project_info = detect(workspace)

        return {
            "success": True,
            "project_info": project_info,
            "workspace": str(workspace),
        }

    def browse_folder(self):
        """Handle folder browse button click.

        Returns:
            Dictionary with loading status and project info
        """
        # In a full GUI implementation, this would open a file dialog
        # For now, return a prompt message
        return {
            "success": False,
            "info": "Folder browse - select a project folder to load",
            "project_info": None,
        }

    def load_from_url(self, url):
        """Handle loading from a URL.

        Args:
            url: URL or local path

        Returns:
            Dictionary with loading status and project info
        """
        # If it's a local folder path
        if os.path.isdir(url):
            return self._load_folder(Path(url))

        # If it's a Git repository URL
        lower_url = url.lower()
        if lower_url.startswith("git:") or (lower_url.startswith("https://") and ".git" in lower_url):
            return self._load_git_repo(url)

        # If it's a website URL, load it directly
        if url.lower().startswith("http://") or url.lower().startswith("https://"):
            return {
                "success": True,
                "project_info": {
                    "project_type": "static",
                    "confidence": 0.5,
                    "reason": "Website URL - will load in preview",
                    "entry_point": url,
                    "launch_plan": {"mode": "static"},
                },
                "is_website": True,
            }

        # Otherwise treat as local path
        if os.path.exists(url):
            return self._load_folder(Path(url))

        return {
            "success": False,
            "error": "Cannot load from URL: " + url,
            "project_info": None,
        }

    def _load_git_repo(self, git_url):
        """Load a Git repository.

        Args:
            git_url: Git repository URL

        Returns:
            Dictionary with loading status and project info
        """
        # Create a new workspace
        workspace = self.sandbox_manager.create_workspace("git_import")

        try:
            # Clone the repository (shallow clone)
            result = subprocess.run(
                ["git", "clone", "--depth", "1", git_url, str(workspace)],
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode != 0:
                return {
                    "success": False,
                    "error": "Git clone failed: " + result.stderr,
                    "project_info": None,
                }

            # Load the cloned project
            project_info = detect(workspace)

            return {
                "success": True,
                "project_info": project_info,
                "workspace": str(workspace),
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Git clone timed out",
                "project_info": None,
            }
        except Exception as e:
            return {
                "success": False,
                "error": "Git clone error: " + str(e),
                "project_info": None,
            }


# Simple test
if __name__ == "__main__":
    import tempfile
    import shutil

    print("=== Input Methods Test ===\n")

    # Create a test sandbox manager (mock)
    class MockSandboxManager:
        def create_workspace(self, name):
            base = tempfile.mkdtemp()
            workspace = Path(base) / name
            workspace.mkdir(parents=True, exist_ok=True)
            return workspace

        def copy_project(self, source, destination):
            if source.is_dir():
                shutil.copytree(source, destination)

    sandbox = MockSandboxManager()
    input_methods = InputMethods(sandbox)

    # Test 1: Load a folder
    print("Test 1: Load folder")
    test_dir = tempfile.mkdtemp()
    try:
        Path(test_dir).joinpath("index.html").write_text("<html><body>Hello</body></html>")
        Path(test_dir).joinpath("style.css").write_text("body { color: black; }")

        result = input_methods._load_folder(Path(test_dir))
        print("  Success: " + str(result["success"]))
        if result.get("project_info"):
            proj = result["project_info"]
            print("  Project type: " + proj.project_type)
            print("  Confidence: " + str(proj.confidence))
    finally:
        shutil.rmtree(test_dir)

    # Test 2: Detect project type
    print("\nTest 2: Project detection")
    test_dir2 = tempfile.mkdtemp()
    try:
        Path(test_dir2).joinpath("package.json").write_text('{"name": "test"}')
        Path(test_dir2).joinpath("index.js").write_text("console.log('Hello');")

        result = input_methods._load_folder(Path(test_dir2))
        proj = result.get("project_info")
        if proj:
            print("  Project type: " + proj.project_type)
            print("  Reason: " + proj.reason)
    finally:
        shutil.rmtree(test_dir2)

    # Test 3: ZIP handling (simulated)
    print("\nTest 3: ZIP import (simulated)")
    result = input_methods._handle_zip(Path("/nonexistent/test.zip"))
    print("  Success: " + str(result["success"]))
    if "error" in result:
        print("  Error: " + result["error"][:50])

    # Test 4: APK handling
    print("\nTest 4: APK import (simulated)")
    result = input_methods._handle_apk(Path("/nonexistent/app.apk"))
    print("  Success: " + str(result["success"]))
    if "warning" in result:
        print("  Warning: " + result["warning"])

    print("\n=== Input Methods Test Completed ===")
    shutil.rmtree(tempfile.mkdtemp(), ignore_errors=True)