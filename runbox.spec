# RunBox PyInstaller Specification

block includes {{
    import os, sys
}}

# Add runtimes directory to the bundle
a = Analysis(
    ['main.py'],
    pathex=[{str(RUNBOX_DIR.resolve())}],
    binaries=[
        # Add runtimes binaries
        (str(RUNTIMES_DIR / "php" / "php.exe"), None),
        (str(RUNTIMES_DIR / "python" / "python.exe"), None),
        (str(RUNTIMES_DIR / "node" / "node.exe"), None),
        (str(RUNTIMES_DIR / "web-server" / "server.py"), None),
    ],
    noconfirm=True,
    workpath="build",
    distpath="dist",
    hiddenimports=[
        "PySide6",
        "PySide6.QtWebEngine",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "python_dotenv",
        "watchdog",
        "pymysql",
        "dulwich",
    ],
    includes=[
        "main_window",
        "preview_panel",
        "sandbox_manager",
        "runtime_manager",
        "service_controller",
        "project_detector",
        "db_viewer",
        "phone_mode",
        "input_methods",
        "opencode_bridge",
        "config",
        "db_viewer",
        "phase_tracker",
    ],
    ignore=["**/__pycache__"],
    copyNoneImports=False,
    strip=None,
    upx=False,
)