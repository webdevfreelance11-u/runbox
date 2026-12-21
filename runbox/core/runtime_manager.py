#!/usr/bin/env python3
"""Runtime manager for RunBox - locates bundled runtimes and builds launch commands."""

import os
import socket
import subprocess
from pathlib import Path
from core.config import settings


def find_free_port(min_port: int = 3000, max_port: int = 9000) -> int:
    """Find a free TCP port in the given range.

    Args:
        min_port: Minimum port number to try.
        max_port: Maximum port number to try.

    Returns:
        A free port number.

    Raises:
        OSError: If no free port is found in the range.
    """
    for port in range(min_port, max_port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise OSError(f"No free port found in range {min_port}-{max_port}")


class RuntimeInfo:
    """Information about a bundled runtime."""

    def __init__(
        self,
        name: str,
        binary_path: Path,
        port: int | None = None,
        env_vars: dict | None = None,
    ):
        """Initialize runtime info.

        Args:
            name: Name of the runtime (e.g., "php", "node", "python").
            binary_path: Path to the runtime binary inside the bundled runtimes.
            port: Default port for the runtime, or None if auto-assigned.
            env_vars: Additional environment variables to pass to the runtime.
        """
        self.name = name
        self.binary_path = Path(binary_path)
        self.port = port
        self.env_vars = env_vars or {}

    def get_launch_command(
        self, sandbox_dir: Path, project_dir: Path, port: int | None = None
    ) -> list[str]:
        """Build the launch command for this runtime.

        Args:
            sandbox_dir: The sandbox temporary workspace directory.
            project_dir: The project directory inside the sandbox.
            port: Override port for the runtime.

        Returns:
            A list of command arguments to start the runtime.
        """
        raise NotImplementedError("Subclasses must implement this method")


class StaticServerRuntime(RuntimeInfo):
    """Runtime info for a static web server."""

    def get_launch_command(
        self, sandbox_dir: Path, project_dir: Path, port: int | None = None
    ) -> list[str]:
        """Start a simple static file server.

        Args:
            sandbox_dir: The sandbox temporary workspace directory.
            project_dir: The project directory inside the sandbox.
            port: Override port for the server.

        Returns:
            A list of command arguments.
        """
        port = port or find_free_port()
        # Use Python's built-in HTTP server
        project_dir = str(project_dir.resolve())
        return [
            str(self.binary_path) if self.binary_path else "python3",
            "-m",
            "http.server",
            str(port),
            "--directory",
            project_dir,
        ]


class PhpRuntime(RuntimeInfo):
    """Runtime info for PHP with embedded server."""

    def get_launch_command(
        self, sandbox_dir: Path, project_dir: Path, port: int | None = None
    ) -> list[str]:
        """Start PHP built-in web server.

        Args:
            sandbox_dir: The sandbox temporary workspace directory.
            project_dir: The project directory inside the sandbox.
            port: Override port for the server.

        Returns:
            A list of command arguments.
        """
        port = port or find_free_port()
        project_dir = str(project_dir.resolve())
        # PHP built-in web server: php -S host:port -t docroot
        cmd = [
            str(self.binary_path) if self.binary_path else "php",
            "-S",
            f"127.0.0.1:{port}",
            "-t",
            project_dir,
        ]
        return cmd


class NodeRuntime(RuntimeInfo):
    """Runtime info for Node.js."""

    def get_launch_command(
        self, sandbox_dir: Path, project_dir: Path, port: int | None = None
    ) -> list[str]:
        """Start Node.js Express dev server or serve.

        Args:
            sandbox_dir: The sandbox temporary workspace directory.
            project_dir: The project directory inside the sandbox.
            port: Override port for the server.

        Returns:
            A list of command arguments.
        """
        port = port or find_free_port()
        project_dir = str(project_dir.resolve())
        package_json = Path(project_dir) / "package.json"

        if package_json.exists():
            # Check for dev scripts
            import json
            try:
                with open(package_json) as f:
                    pkg = json.load(f)
                scripts = pkg.get("scripts", {})
                if "dev" in scripts:
                    return [
                        str(self.binary_path) if self.binary_path else "node",
                        str(project_dir) + "/index.js",
                    ]
                if "start" in scripts:
                    return [
                        str(self.binary_path) if self.binary_path else "node",
                        str(project_dir) + "/index.js",
                    ]
            except (json.JSONDecodeError, FileNotFoundError):
                pass

        # Fallback: use serve package or simple static server
        return [
            str(self.binary_path) if self.binary_path else "node",
            "-e",
            f"require('http').createServer((req, res) => "
            f"res.end('Hello from RunBox Node on port {port}')).listen({port}, "
            f"'127.0.0.1');"
        ]


class PythonRuntime(RuntimeInfo):
    """Runtime info for embedded Python (Flask, Django, FastAPI, scripts)."""

    def get_launch_command(
        self, sandbox_dir: Path, project_dir: Path, port: int | None = None
    ) -> list[str]:
        """Start a Python project using the embedded Python runtime.

        Args:
            sandbox_dir: The sandbox temporary workspace directory.
            project_dir: The project directory inside the sandbox.
            port: Override port for the server.

        Returns:
            A list of command arguments.
        """
        port = port or find_free_port()
        project_dir = str(project_dir.resolve())
        main_files = ["app.py", "manage.py", "wsgi.py"]

        # Check for a known main file
        main_file = None
        for mf in main_files:
            if (Path(project_dir) / mf).exists():
                main_file = mf
                break

        if main_file:
            return [
                str(self.binary_path) if self.binary_path else "python3",
                str(Path(project_dir) / main_file),
            ]

        # Fallback: run a simple Flask app
        import flask

        app = flask.Flask(__name__)

        @app.route("/")
        def index():
            return f"RunBox Python app from {project_dir}"

        return [
            str(self.binary_path) if self.binary_path else "python3",
            "-c",
            f"""
import sys
sys.path.insert(0, {project_dir!r})
from flask import Flask
app = Flask(__name__)
app.run(host='127.0.0.1', port={port})
""",
        ]


# Runtime registry - bundled runtimes located inside runtimes/
RUNTIME_REGISTRY = {
    "static": StaticServerRuntime(
        name="static",
        binary_path=str(Path(__file__).resolve().parent.parent / "runtimes" / "web-server" / "server.py"),
    ),
    "php": PhpRuntime(
        name="php",
        binary_path=str(
            Path(__file__).resolve().parent.parent / "runtimes" / "php" / "php.exe"
        ),
    ),
    "node": NodeRuntime(
        name="node",
        binary_path=str(
            Path(__file__).resolve().parent.parent / "runtimes" / "node" / "node.exe"
        ),
    ),
    "python": PythonRuntime(
        name="python",
        binary_path=str(
            Path(__file__).resolve().parent.parent / "runtimes" / "python" / "python.exe"
        ),
    ),
}


def get_runtime(runtime_type: str) -> RuntimeInfo:
    """Get a runtime info instance by type.

    Args:
        runtime_type: The type of runtime (static, php, node, python).

    Returns:
        RuntimeInfo instance for the requested type.

    Raises:
        KeyError: If the runtime type is not registered.
    """
    if runtime_type not in RUNTIME_REGISTRY:
        available = ", ".join(RUNTIME_REGISTRY.keys())
        raise KeyError(f"Unknown runtime type: {runtime_type}. Available: {available}")
    return RUNTIME_REGISTRY[runtime_type].__class__(
        name=RUNTIME_REGISTRY[runtime_type].name,
        binary_path=RUNTIME_REGISTRY[runtime_type].binary_path,
    )


def validate_runtime_available(runtime_type: str) -> bool:
    """Check if a runtime binary exists at the expected path.

    Args:
        runtime_type: The type of runtime to check.

    Returns:
        True if the binary exists, False otherwise.
    """
    runtime = RUNTIME_REGISTRY.get(runtime_type)
    if runtime:
        binary = Path(runtime.binary_path)
        return binary.exists()
    return False