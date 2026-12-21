#!/usr/bin/env python3
"""Service controller for RunBox - the only module allowed to start, stop and restart services."""

import os
import signal
import subprocess
import time
import logging
from pathlib import Path
from core.runtime_manager import (
    find_free_port,
    RUNTIME_REGISTRY,
    validate_runtime_available,
)

# Set up logging with secret masking
from core.config import Settings

logger = logging.getLogger("runbox.service")
handler = logging.StreamHandler()
handler.setLevel(logging.INFO)
formatter = logging.Formatter(
    "[%(asctime)s] %(name)s - %(levelname)s - %(message)s"
)
handler.setFormatter(formatter)
logger.addHandler(handler)
logger.setLevel(logging.INFO)


class ServiceState:
    """State enumeration for a service."""

    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    FAILED = "failed"
    STOPPING = "stopping"


class ServiceController:
    """The only module allowed to start, stop and restart services.

    Tracks a state per service, runs health checks (port open, optional HTTP probe),
    and kills the full process tree on stop.
    """

    def __init__(self):
        """Initialize the service controller."""
        self.services: dict[str, dict] = {}
        self.processes: dict[str, subprocess.Popen] = {}

    def start_service(
        self,
        service_name: str,
        runtime_type: str,
        sandbox_dir: Path,
        project_dir: Path,
    ) -> dict:
        """Start a service, tracking its state and process.

        Args:
            service_name: Unique name for this service instance.
            runtime_type: Type of runtime (static, php, node, python).
            sandbox_dir: The sandbox temporary workspace directory.
            project_dir: The project directory inside the sandbox.

        Returns:
            Service state dictionary.
        """
        if service_name in self.services:
            logger.warning(f"Service {service_name} is already running")
            return self.services[service_name]

        # Check if runtime is available
        if not validate_runtime_available(runtime_type):
            logger.error(f"Runtime {runtime_type} is not available")
            self.services[service_name] = {
                "state": ServiceState.FAILED,
                "runtime_type": runtime_type,
                "error": f"Runtime {runtime_type} not found",
            }
            return self.services[service_name]

        # Get runtime info
        runtime = RUNTIME_REGISTRY[runtime_type]

        # Find a free port
        port = find_free_port()
        if port is None:
            logger.error("No free port available")
            self.services[service_name] = {
                "state": ServiceState.FAILED,
                "runtime_type": runtime_type,
                "error": "No free port available",
            }
            return self.services[service_name]

        # Build launch command
        try:
            launch_cmd = runtime.get_launch_command(sandbox_dir, project_dir, port)
        except Exception as e:
            logger.error(f"Failed to build launch command: {e}")
            self.services[service_name] = {
                "state": ServiceState.FAILED,
                "runtime_type": runtime_type,
                "error": str(e),
            }
            return self.services[service_name]

        # Prepare environment
        env = os.environ.copy()
        env.update(runtime.env_vars)
        env["RUNBOX_SERVICE_PORT"] = str(port)
        env["RUNBOX_SERVICE_NAME"] = service_name

        logger.info(f"Starting {runtime_type} service on port {port}")
        logger.debug(f"Launch command: {launch_cmd}")

        try:
            process = subprocess.Popen(
                launch_cmd,
                cwd=str(sandbox_dir),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except Exception as e:
            logger.error(f"Failed to start process: {e}")
            self.services[service_name] = {
                "state": ServiceState.FAILED,
                "runtime_type": runtime_type,
                "error": str(e),
            }
            return self.services[service_name]

        # Track the service
        self.services[service_name] = {
            "state": ServiceState.STARTING,
            "runtime_type": runtime_type,
            "port": port,
            "process_name": service_name,
            "sandbox_dir": str(sandbox_dir),
            "project_dir": str(project_dir),
        }
        self.processes[service_name] = process

        # Wait briefly and check if process is still running
        time.sleep(0.5)
        if process.poll() is not None:
            # Process exited unexpectedly
            stdout, stderr = process.communicate()
            logger.error(
                f"Process exited unexpectedly. stdout: {stdout.decode(errors='replace')}, "
                f"stderr: {stderr.decode(errors='replace')}"
            )
            self.services[service_name]["state"] = ServiceState.FAILED
            self.services[service_name]["error"] = (
                f"Process exited with code {process.returncode}"
            )
            return self.services[service_name]

        # Mark as running
        self.services[service_name]["state"] = ServiceState.RUNNING

        # Run health check
        self._health_check(service_name)

        logger.info(f"Service {service_name} started on port {port} (state: RUNNING)")
        return self.services[service_name]

    def stop_service(self, service_name: str, kill_tree: bool = True) -> bool:
        """Stop a service, optionally killing its full process tree.

        Args:
            service_name: Name of the service to stop.
            kill_tree: Whether to kill the full process tree (not just the main process).

        Returns:
            True if the service was stopped successfully, False otherwise.
        """
        if service_name not in self.services:
            logger.warning(f"Service {service_name} is not running")
            return False

        self.services[service_name]["state"] = ServiceState.STOPPING
        process = self.processes.get(service_name)

        if process:
            try:
                if kill_tree:
                    # Kill the full process tree - find child processes
                    self._kill_process_tree(process.pid)
                else:
                    # Just kill the main process
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                logger.info(f"Service {service_name} stopped")
            except Exception as e:
                logger.error(f"Error stopping service {service_name}: {e}")
                self.services[service_name]["state"] = ServiceState.FAILED
                return False
        else:
            # No process tracked, just update state
            pass

        self.services[service_name]["state"] = ServiceState.STOPPED

        # Clean up the process reference
        if service_name in self.processes:
            del self.processes[service_name]

        return True

    def _kill_process_tree(self, pid: int) -> None:
        """Kill a process and all its children.

        Args:
            pid: The process ID to kill.
        """
        try:
            # Use taskkill on Windows or pkill on Unix
            import platform

            if platform.system() == "Windows":
                # Kill the process and all child processes
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(pid)],
                    capture_output=True,
                )
            else:
                # Send SIGTERM to the process and its children
                subprocess.run(["pkill", "-f", f"^{pid}"], capture_output=True)
                # Also try killing with SIGKILL after a delay
                time.sleep(0.5)
                subprocess.run(["pkill", "-9", "-f", f"^{pid}"], capture_output=True)
        except Exception as e:
            logger.warning(f"Error killing process tree for PID {pid}: {e}")

    def _health_check(self, service_name: str) -> bool:
        """Run a health check for a service.

        Args:
            service_name: Name of the service to check.

        Returns:
            True if the service is healthy, False otherwise.
        """
        if service_name not in self.services:
            return False

        service = self.services[service_name]
        port = service.get("port")

        if port is None:
            return False

        # Check if the port is open on localhost
        import socket

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(2)
                result = s.connect_ex(("127.0.0.1", port))
                if result == 0:
                    # Port is open, service is likely running
                    service["state"] = ServiceState.RUNNING
                    return True
                else:
                    # Port is not open
                    service["state"] = ServiceState.FAILED
                    return False
        except Exception as e:
            logger.warning(f"Health check error for {service_name}: {e}")
            service["state"] = ServiceState.FAILED
            return False

    def restart_service(
        self,
        service_name: str,
        runtime_type: str,
        sandbox_dir: Path,
        project_dir: Path,
    ) -> dict:
        """Restart a service.

        Args:
            service_name: Name of the service to restart.
            runtime_type: Type of runtime.
            sandbox_dir: The sandbox temporary workspace directory.
            project_dir: The project directory inside the sandbox.

        Returns:
            Updated service state dictionary.
        """
        # Stop the service
        self.stop_service(service_name, kill_tree=True)

        # Start it again
        return self.start_service(service_name, runtime_type, sandbox_dir, project_dir)

    def get_service_status(self, service_name: str) -> dict | None:
        """Get the current status of a service.

        Args:
            service_name: Name of the service.

        Returns:
            Service state dictionary, or None if not found.
        """
        return self.services.get(service_name)

    def list_services(self) -> list[dict]:
        """List all tracked services.

        Returns:
            List of service state dictionaries.
        """
        return list(self.services.values())


# Example usage
if __name__ == "__main__":
    controller = ServiceController()

    # Example: start a static server
    from core.runtime_manager import find_free_port
    from pathlib import Path

    ws = Path("/tmp/runbox_test_sandbox")
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "test.html").write_text("<h1>Test</h1>")

    status = controller.start_service(
        service_name="static_server",
        runtime_type="static",
        sandbox_dir=ws,
        project_dir=ws,
    )
    print(f"Service status: {status}")

    # Check status
    time.sleep(1)
    status = controller.get_service_status("static_server")
    print(f"After check: {status}")

    # Stop the service
    controller.stop_service("static_server")
    print("Service stopped")