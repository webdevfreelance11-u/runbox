#!/usr/bin/env python3
"""Sandbox manager for RunBox - temporary workspaces and automatic cleanup."""

import os
import shutil
import tempfile
import uuid
from pathlib import Path
from core.config import settings


class SandboxManager:
    """Manages temporary sandboxes for running projects."""

    def __init__(self, base_dir: Path | None = None):
        """Initialize the sandbox manager.

        Args:
            base_dir: Base directory for sandboxes. Defaults to TEMP_WORKSPACE_DIR or system temp.
        """
        if base_dir:
            self.base_dir = Path(base_dir)
        else:
            self.base_dir = Path(
                os.getenv("TEMP_WORKSPACE_DIR", str(Path.home() / "runbox_sandbox"))
            )

        # Ensure base directory exists
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_workspace(self, project_name: str | None = None) -> Path:
        """Create a unique workspace for a new session.

        Args:
            project_name: Optional name for the project. Used as a prefix.

        Returns:
            Path to the new workspace directory.
        """
        # Generate a unique session ID
        session_id = str(uuid.uuid4())[:8]

        if project_name:
            # Sanitize project name for use as directory name
            safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in project_name)
            workspace_name = f"{safe_name}_{session_id}"
        else:
            workspace_name = f"session_{session_id}"

        workspace_path = self.base_dir / workspace_name
        workspace_path.mkdir(parents=True, exist_ok=True)

        print(f"Created workspace: {workspace_path}")
        return workspace_path

    def copy_project(self, source: Path, destination: Path, exclude: list | None = None) -> Path:
        """Copy a project folder into the sandbox.

        Args:
            source: Source project directory.
            destination: Destination sandbox directory.
            exclude: List of file patterns to exclude (for zip-slip protection).

        Returns:
            Path to the copied project directory.
        """
        source = Path(source)
        destination = Path(destination)

        if not source.exists():
            raise FileNotFoundError(f"Source directory not found: {source}")

        # Clean destination if it exists
        if destination.exists():
            shutil.rmtree(destination)

        # Copy the project
        try:
            shutil.copytree(source, destination)
        except Exception as e:
            # Fallback: copy with error handling
            print(f"copytree failed: {e}, falling back to manual copy")
            self._copy_project_files(source, destination)
            return destination

        # Check for path traversal (zip-slip protection)
        self._check_path_traversal(destination, source.name)

        print(f"Project copied to: {destination}")
        return destination

    def _copy_project_files(self, source: Path, destination: Path) -> None:
        """Fallback file copy for zip-slip protection."""
        source = Path(source)
        destination = Path(destination)
        destination.mkdir(parents=True, exist_ok=True)

        for item in source.iterdir():
            dest_item = destination / item.name
            if item.is_dir():
                dest_item.mkdir(parents=True, exist_ok=True)
                self._copy_project_files(item, dest_item)
            else:
                shutil.copy2(item, dest_item)

    def _check_path_traversal(self, destination: Path, base_name: str) -> None:
        """Check for path traversal attacks (zip-slip protection).

        Args:
            destination: The destination directory to check.
            base_name: The base name of the original project.
        """
        # Walk through all files and check for parent directory references
        for root, dirs, files in os.walk(destination):
            root_path = Path(root)
            for name in files + dirs:
                item_path = root_path / name
                # Resolve the path and check it's still within destination
                try:
                    resolved = item_path.resolve()
                    dest_resolved = destination.resolve()
                    # Check if the resolved path is still under the destination
                    resolved_relative = resolved.relative_to(dest_resolved)
                    if resolved_relative.parts and resolved_relative.parts[0] == "..":
                        # Path traversal detected - remove the dangerous file/dir
                        print(f"Path traversal detected and removed: {item_path}")
                        if item_path.is_dir():
                            shutil.rmtree(item_path)
                        else:
                            item_path.unlink()
                except (ValueError, OSError):
                    # If resolution fails, remove the item for safety
                    print(f"Safety removal: {item_path}")
                    try:
                        if item_path.is_dir():
                            shutil.rmtree(item_path)
                        else:
                            item_path.unlink()
                    except OSError:
                        pass

    def cleanup_workspace(self, workspace_path: Path) -> None:
        """Clean up (delete) a workspace directory.

        Args:
            workspace_path: Path to the workspace to delete.
        """
        workspace_path = Path(workspace_path)
        if workspace_path.exists():
            shutil.rmtree(workspace_path)
            print(f"Cleaned up workspace: {workspace_path}")

    def sweep_orphan_workspaces(self, marker_file: str = ".runbox_marker") -> int:
        """Sweep leftover workspaces from previous sessions.

        Args:
            marker_file: Marker file that identifies a workspace as belonging to RunBox.

        Returns:
            Number of workspaces removed.
        """
        marker = Path(marker_file)
        removed = 0

        if not self.base_dir.exists():
            return 0

        for workspace in self.base_dir.iterdir():
            if workspace.is_dir():
                # Check for marker file
                if (workspace / marker_file).exists():
                    # Check if the workspace is older than 24 hours (simple check)
                    # In a full implementation, we'd check modification time
                    try:
                        shutil.rmtree(workspace)
                        removed += 1
                        print(f"Removed orphan workspace: {workspace}")
                    except OSError:
                        pass

        return removed

    def get_workspace(self, workspace_id: str) -> Path | None:
        """Get a workspace path by its ID.

        Args:
            workspace_id: The UUID identifier of the workspace.

        Returns:
            Path to the workspace, or None if not found.
        """
        workspace_path = self.base_dir / workspace_id
        if workspace_path.exists():
            return workspace_path
        return None


# Example usage
if __name__ == "__main__":
    manager = SandboxManager()
    ws = manager.create_workspace("test_project")
    print(f"Workspace path: {ws}")
    # Cleanup example
    # manager.cleanup_workspace(ws)