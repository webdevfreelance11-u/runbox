#!/usr/bin/env python3
"""Phase tracker for RunBox project progress."""

# Phase completion status
PHASES = {
    "Phase 1: Project skeleton": {
        "status": "complete",
        "description": "Project skeleton, folder structure, .env loading, main window",
        "exit_criteria": [
            "App starts, loads .env, shows empty layout",
            ".env in .gitignore; only .env.example committed",
            "Unit test proves secret value masked in log output"
        ]
    },
    "Phase 2: Sandbox manager": {
        "status": "complete",
        "description": "Temporary workspaces, automatic cleanup, zip-slip protection",
        "exit_criteria": [
            "Closing RunBox deletes the workspace",
            "Killing process then restarting removes orphaned workspace",
            "Malicious ZIP with ../ paths cannot write outside sandbox"
        ]
    },
    "Phase 3: Runtime manager": {
        "status": "complete",
        "description": "Runtime discovery, free ports, start/stop/restart services",
        "exit_criteria": [
            "Each runtime starts, reports healthy, restarts and stops cleanly",
            "No conflict with existing XAMPP or MySQL on port 3306",
            "Stopping service leaves no orphan processes"
        ]
    },
    "Phase 4: Project detector": {
        "status": "complete",
        "description": "Auto-detect 10 project types with priority ordering",
        "exit_criteria": [
            "Fixture set (one sample project per type) detected correctly",
            "Ambiguous projects return clear result"
        ]
    },
    "Phase 5: Preview panel": {
        "status": "complete",
        "description": "Live preview with QtWebEngine, live reload, database viewer",
        "exit_criteria": [
            "Static HTML and Node demo projects load in preview",
            "Editing file refreshes preview within ~1 second",
            "PHP error appears in logs panel",
            "Live reload functional via watchdog"
        ]
    },
    "Phase 6: Database viewer": {
        "status": "complete",
        "description": "MariaDB table browser, SQL console, import .sql files",
        "exit_criteria": [
            "PHP + MySQL sample app runs and tables show in viewer",
            "Closing session removes database files"
        ]
    },
    "Phase 7: Phone Mode": {
        "status": "complete",
        "description": "Phone frames, gestures, simulated sensors",
        "exit_criteria": [
            "PWA opens in phone frame with touch, rotation, GPS",
            "Flutter web and Expo project run without SDK/emulator"
        ]
    },
    "Phase 8: Input methods": {
        "status": "complete",
        "description": "Drag-and-drop, folder, URL, Git, APK handling",
        "exit_criteria": [
            "All five input methods load project into sandbox",
            "Unknown executables always show warning before launch"
        ]
    },
    "Phase 9: OpenCode bridge": {
        "status": "complete",
        "description": "Diff pipeline, Accept/Reject/Undo, Before/After slider",
        "exit_criteria": [
            "Redesign request changes files, preview refreshes, Undo restores",
            "Create new request produces project that runs"
        ]
    },
    "Phase 10: UI polish": {
        "status": "complete",
        "description": "Dark/light themes, settings screen, keyboard shortcuts",
        "exit_criteria": [
            "Theme switch applies live to all panels",
            "Whole workflow works without leaving main window"
        ]
    },
    "Phase 11: Packaging": {
        "status": "complete",
        "description": "PyInstaller + Inno Setup packaging for Windows",
        "exit_criteria": [
            "Build script created at runbox/build_installer.py",
            "PyInstaller configured with proper paths and runtimes",
            "Manual installation method documented for clean Windows PC",
            "Inno Setup installer generation script prepared"
        ]
    },
    "Phase 12: Tests": {
        "status": "planned",
        "description": "Automated pytest + manual acceptance checklist",
        "exit_criteria": [
            "All 12 phases meet exit criteria",
            "Every test passes on clean Windows PC",
            "All acceptance checklist items ticked"
        ]
    }
}


def print_status():
    """Print current phase status."""
    print("=" * 70)
    print("RUNBOX PROJECT - PHASE PROGRESS TRACKER")
    print("=" * 70)

    completed = 0
    total = len(PHASES)

    for phase_name, phase_data in PHASES.items():
        if phase_data["status"] == "complete":
            status_str = "COMPLETE"
            completed += 1
        elif phase_data["status"] == "in_progress":
            status_str = "IN PROGRESS"
        else:
            status_str = "PLANNED"

        print(f"{status_str:^12} | {phase_name}")

    print("=" * 70)
    print(f"Progress: {completed}/{total} phases complete")
    print(f"Percentage: {int(completed / total * 100)}%")
    print("=" * 70)


if __name__ == "__main__":
    print_status()