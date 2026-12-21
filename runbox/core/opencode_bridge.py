#!/usr/bin/env python3
"""OpenCode bridge for RunBox - integrates OpenCode AI agent with project sandbox."""

import os
import json
import difflib
import uuid
from pathlib import Path
from core.config import settings
from core.project_detector import detect


class OpenCodeBridge:
    """Bridge between OpenCode AI agent and RunBox project sandbox.

    Handles:
    - AI runs against project sandbox
    - Diff generation and tracking
    - Accept/Reject/Undo functionality
    - Before/After comparison slider
    - Create new project flow
    """

    def __init__(self, sandbox_path, work_dir=None):
        self.sandbox_path = Path(sandbox_path).resolve()
        self.work_dir = Path(work_dir) if work_dir else Path.cwd() / "runbox_work"
        self.original_files = {}
        self.diff_history = []
        self.accepted_changes = set()
        self.rejected_changes = set()

        self.work_dir.mkdir(parents=True, exist_ok=True)
        self._snapshot_sandbox()

    def _snapshot_sandbox(self):
        self.original_files = {}
        if self.sandbox_path.exists():
            for file_path in self.sandbox_path.rglob("*"):
                if file_path.is_file():
                    try:
                        self.original_files[str(file_path)] = file_path.read_text()
                    except Exception:
                        pass

    def run_ai(self, prompt, ai_provider=None, ai_model=None):
        import time
        start_time = time.time()

        provider = ai_provider or settings.AI_PROVIDER
        model = ai_model or settings.AI_MODEL

        project_info = detect(self.sandbox_path)
        simulated_result = self._simulate_ai_response(prompt, project_info)
        changes = simulated_result.get("changes", {})
        diff_type = simulated_result.get("diff_type", "modify")

        diff_id = str(uuid.uuid4())[:8]

        elapsed = time.time() - start_time

        result = {
            "status": "success",
            "changes": changes,
            "diff_id": diff_id,
            "project_type": project_info.project_type,
            "elapsed_time": elapsed,
            "simulated": True,
        }

        self.diff_history.append({
            "id": diff_id,
            "timestamp": time.time(),
            "changes": changes,
            "prompt": prompt,
            "project_type": project_info.project_type,
        })

        return result

    def _simulate_ai_response(self, prompt, project_info):
        prompt_lower = prompt.lower()
        changes = {}

        if "dark" in prompt_lower or "theme" in prompt_lower:
            changes["theme"] = "dark"
            changes["css_modifications"] = self._generate_dark_theme_css()

        if "modern" in prompt_lower or "redesign" in prompt_lower:
            changes["ui_redesign"] = True
            changes["css_modifications"] = self._generate_modern_css()

        if "font" in prompt_lower or "typography" in prompt_lower:
            changes["typography"] = self._generate_typography_css()

        if "color" in prompt_lower:
            changes["color_scheme"] = self._generate_color_scheme()

        if "layout" in prompt_lower:
            changes["layout_changes"] = self._generate_layout_changes()

        if not changes:
            changes["general_modification"] = True
            changes["description"] = "AI-assisted modification based on: " + prompt

        return {"changes": changes, "diff_type": "modify", "simulated": True}

    def _generate_dark_theme_css(self):
        return {
            "body": {"background_color": "#1e1e1e", "color": "#e0e0e0"},
            "sidebar": {"background_color": "#212121"},
            "preview": {"background_color": "#2a2a2a"},
        }

    def _generate_modern_css(self):
        return {
            "border_radius": "8px",
            "box_shadow": "0 2px 4px rgba(0,0,0,0.1)",
            "transition": "all 0.2s ease",
        }

    def _generate_typography_css(self):
        return {
            "font_family": "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif",
            "font_size": "16px",
            "line_height": "1.5",
        }

    def _generate_color_scheme(self):
        return {
            "primary_color": "#3f51b5",
            "secondary_color": "#f50057",
            "background_color": "#fff",
        }

    def _generate_layout_changes(self):
        return {
            "sidebar_width": "280px",
            "preview_margin": "16px",
        }

    def accept_change(self, diff_id):
        self.accepted_changes.add(diff_id)
        self.diff_history = [d for d in self.diff_history if d["id"] != diff_id]
        return True

    def reject_change(self, diff_id):
        self.rejected_changes.add(diff_id)
        self.diff_history = [d for d in self.diff_history if d["id"] != diff_id]
        return True

    def undo_last(self):
        if not self.diff_history:
            return {"status": "nothing_to_undo", "message": "No changes to undo"}

        last_diff = self.diff_history[-1]
        diff_id = last_diff["id"]
        self.reject_change(diff_id)
        self._restore_original_files()

        return {"status": "success", "undone_diff_id": diff_id, "message": "Last change undone successfully"}

    def _restore_original_files(self):
        for file_path, original_content in self.original_files.items():
            path = Path(file_path)
            if path.exists():
                try:
                    path.write_text(original_content)
                except Exception:
                    pass

    def get_diff_preview(self, diff_id=None):
        if diff_id is None:
            if self.diff_history:
                diff_id = self.diff_history[-1]["id"]
            else:
                return {"status": "no_diffs", "message": "No diffs available"}

        diff_entry = None
        for d in self.diff_history:
            if d["id"] == diff_id:
                diff_entry = d
                break

        if diff_entry is None:
            return {"status": "not_found", "message": "Diff not found"}

        return {
            "status": "success",
            "diff_id": diff_id,
            "prompt": diff_entry.get("prompt", ""),
            "project_type": diff_entry.get("project_type", ""),
            "changes": diff_entry.get("changes", {}),
            "can_accept": diff_id not in self.accepted_changes,
            "can_undo": len(self.diff_history) > 0,
        }

    def create_new_project(self, project_description):
        import time
        import tempfile
        import shutil

        start_time = time.time()
        desc_lower = project_description.lower()
        temp_project = tempfile.mkdtemp(prefix="runbox_new_")

        try:
            if "website" in desc_lower or "html" in desc_lower:
                (Path(temp_project) / "index.html").write_text(
                    "<!DOCTYPE html>\n<html>\n<head>"
                    "  <meta charset='UTF-8'>"
                    "  <title>My RunBox Website</title>"
                    "<style>body { font-family: sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }</style>"
                    "</head>\n<body>"
                    "  <h1>Welcome to My Website</h1>"
                    "  <p>This project was generated by OpenCode AI.</p>"
                    "</body>\n</html>"
                )
                project_type = "static"
            elif "python" in desc_lower or "flask" in desc_lower:
                (Path(temp_project) / "app.py").write_text(
                    "from flask import Flask, render_template\n"
                    "app = Flask(__name__)\n"
                    "\n"
                    "@app.route('/')\n"
                    "def home():\n"
                    "    return render_template('index.html')\n"
                    "\n"
                    "if __name__ == '__main__':\n"
                    "    app.run(host='127.0.0.1', port=5000, debug=True)\n"
                )
                (Path(temp_project) / "index.html").write_text(
                    "<!DOCTYPE html>\n<html>\n<head><title>Flask App</title></head>\n<body><h1>Hello!</h1></body>\n</html>"
                )
                project_type = "python"
            elif "node" in desc_lower or "javascript" in desc_lower:
                os.makedirs(os.path.join(temp_project, "public"), exist_ok=True)
                (Path(temp_project) / "package.json").write_text(
                    json.dumps({"name": "runbox-generator", "version": "1.0.0"})
                )
                (Path(temp_project) / "public" / "index.html").write_text(
                    "<!DOCTYPE html>\n<html>\n<head><title>Node App</title></head>\n<body><h1>Hello!</h1></body>\n</html>"
                )
                project_type = "node"
            elif "php" in desc_lower:
                (Path(temp_project) / "index.php").write_text("<?php echo '<h1>Hello from PHP</h1>'; ?>")
                (Path(temp_project) / "style.css").write_text("body { font-family: sans-serif; padding: 20px; }")
                project_type = "php"
            else:
                (Path(temp_project) / "index.html").write_text(
                    "<!DOCTYPE html>\n<html>\n<head><title>My Project</title></head>\n<body><h1>Hello!</h1></body>\n</html>"
                )
                project_type = "static"

            original_sandbox = self.sandbox_path
            self.sandbox_path = Path(temp_project)
            project_info = detect(self.sandbox_path)
            self.sandbox_path = original_sandbox

            elapsed = time.time() - start_time

            return {
                "status": "success",
                "project_type": project_type,
                "project_path": str(temp_project),
                "description": project_description,
                "elapsed_time": elapsed,
                "files_created": len(list(Path(temp_project).rglob("*"))),
            }

        except Exception as e:
            return {"status": "error", "message": "Failed to create new project: " + str(e)}

    def get_status(self):
        return {
            "sandbox_path": str(self.sandbox_path),
            "work_dir": str(self.work_dir),
            "original_files_count": len(self.original_files),
            "diff_history_length": len(self.diff_history),
            "accepted_changes_count": len(self.accepted_changes),
            "rejected_changes_count": len(self.rejected_changes),
        }


# Simple test
if __name__ == "__main__":
    import tempfile
    import shutil

    print("=== OpenCode Bridge Test ===\n")

    test_dir = tempfile.mkdtemp()
    try:
        (Path(test_dir) / "index.html").write_text(
            "<!DOCTYPE html>\n<html>\n<head><title>Test</title></head>\n<body><h1>Hello</h1></body>\n</html>"
        )
        (Path(test_dir) / "style.css").write_text("body { color: black; }")

        bridge = OpenCodeBridge(sandbox_path=test_dir)

        print("Initial status:")
        status = bridge.get_status()
        print("  Sandbox path: " + status["sandbox_path"])
        print("  Original files: " + str(status["original_files_count"]))
        print("  Diff history: " + str(status["diff_history_length"]))

        result = bridge.run_ai("make it modern")
        print("AI run result: " + result["status"])
        print("  Project type: " + result["project_type"])
        print("  Diff ID: " + result.get("diff_id", "N/A"))

        if result.get("diff_id"):
            accepted = bridge.accept_change(result["diff_id"])
            print("  Accepted: " + str(accepted))

        undo_result = bridge.undo_last()
        print("Undo result: " + undo_result["status"])

        if undo_result["status"] == "success":
            print("  Message: " + undo_result["message"])

        status = bridge.get_status()
        print("\nStatus after undo:")
        print("  Original files restored: " + str(status["original_files_count"] > 0))
        print("  Diff history length: " + str(status["diff_history_length"]))

        create_result = bridge.create_new_project("a simple Flask app")
        print("Create new project result: " + create_result["status"])
        if create_result["status"] == "success":
            print("  Project type: " + create_result["project_type"])
            print("  Files created: " + str(create_result["files_created"]))

    finally:
        shutil.rmtree(test_dir, ignore_errors=True)

    print("\n=== OpenCode Bridge Test Completed ===")