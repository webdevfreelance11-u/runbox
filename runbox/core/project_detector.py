#!/usr/bin/env python3
"""Project detector for RunBox - scans the sandbox and returns a project type plus
an entry point and launch plan.

Rules (priority order, highest first):
1. Mobile: .apk, pubspec.yaml, app.json, config.xml
2. PHP + MariaDB: .php files, composer.json, .sql dump
3. Node.js: package.json
4. Python: requirements.txt, app.py, manage.py
5. Static: index.html only (no server files)
6. Desktop: .exe, .jar
"""

import os
from pathlib import Path


class ProjectType:
    STATIC = "static"
    PHP = "php"
    NODE = "node"
    PYTHON = "python"
    MOBILE = "mobile"
    DESKTOP = "desktop"
    UNKNOWN = "unknown"


class ProjectInfo:
    def __init__(self, project_type, confidence, reason, entry_point=None, launch_plan=None):
        self.project_type = project_type
        self.confidence = confidence
        self.reason = reason
        self.entry_point = entry_point
        self.launch_plan = launch_plan or {}

    def __repr__(self):
        return f"ProjectInfo(type={self.project_type}, confidence={self.confidence:.2f})"


def _get_suffixes(dir_path):
    """Get set of lowercase file suffixes in directory."""
    suffixes = set()
    if dir_path.exists():
        for f in dir_path.rglob("*"):
            if f.is_file():
                suffixes.add(f.suffix.lower())
    return suffixes


def _get_file_names(dir_path):
    """Get set of lowercase file names in directory."""
    names = set()
    if dir_path.exists():
        for f in dir_path.rglob("*"):
            if f.is_file():
                names.add(f.name.lower())
    return names


def _has_no_server_files(file_names, server_indicators):
    """True if none of the server indicators are in file names."""
    return not any(ind in file_names for ind in server_indicators)


def detect(sandbox_dir):
    """Detect project type from sandbox directory.

    Returns ProjectInfo with type, confidence, reason, entry_point, launch_plan.
    """
    d = Path(sandbox_dir).resolve()

    if not d.exists():
        return ProjectInfo(ProjectType.UNKNOWN, 0.0, "Sandbox directory does not exist")

    if not any(d.iterdir()):
        return ProjectInfo(ProjectType.UNKNOWN, 0.0, "Sandbox directory is empty")

    suffixes = _get_suffixes(d)
    names = _get_file_names(d)

    # --- Priority 1: Mobile ---
    # .apk
    # Mobile .apk check (Priority 1)
    if ".apk" in suffixes or any(".apk" in n for n in names):
        return ProjectInfo(ProjectType.MOBILE, 0.95,
                          "APK file detected - best effort via Android runtime layer",
                          "APK file - best effort via Android runtime layer",
                          {"mode": "phone_mode", "compatibility_warning": True})

    # pubspec.yaml
    if "pubspec.yaml" in names:
        return ProjectInfo(ProjectType.MOBILE, 0.9,
                          "Flutter pubspec.yaml detected",
                          "Flutter web - runs in Phone Mode",
                          {"mode": "phone_mode", "type": "flutter_web"})

    # app.json
    if "app.json" in names:
        return ProjectInfo(ProjectType.MOBILE, 0.9,
                          "Expo app.json detected",
                          "Expo project - runs in Phone Mode",
                          {"mode": "phone_mode", "type": "expo"})

    # config.xml
    if "config.xml" in names:
        return ProjectInfo(ProjectType.MOBILE, 0.9,
                          "Cordova/Capacitor config.xml detected",
                          "Cordova - runs in Phone Mode",
                          {"mode": "phone_mode", "type": "cordova"})

    # --- Priority 2: PHP + MariaDB ---
    if "composer.json" in names:
        return ProjectInfo(ProjectType.PHP, 0.85,
                          "composer.json detected (PHP project)",
                          "composer install + PHP server",
                          {"mode": "php", "install_deps": True})

    if ".php" in suffixes:
        has_sql = ".sql" in suffixes
        if has_sql and ".php" not in [n for n in names if n.endswith(".php")]:
            # SQL dump without obvious .php
            # But we need to check more carefully
            pass

        # Check if .sql is also present
        if ".sql" in suffixes:
            # SQL dump WITH .php files
            return ProjectInfo(ProjectType.PHP, 0.8,
                              "PHP + MariaDB project files detected",
                              "PHP built-in server + MariaDB",
                              {"mode": "php_mysql"})

        # .php without .sql
        return ProjectInfo(ProjectType.PHP, 0.8,
                          "PHP + MariaDB project files detected",
                          "PHP built-in server + MariaDB",
                          {"mode": "php_mysql"})

    if ".sql" in suffixes and ".php" not in suffixes:
        return ProjectInfo(ProjectType.PHP, 0.7,
                          ".sql dump detected (may need PHP)",
                          "SQL dump import",
                          {"mode": "php_mysql", "requires_db": True})

    # --- Priority 3: Node.js ---
    if "package.json" in names:
        return ProjectInfo(ProjectType.NODE, 0.85,
                          "package.json detected",
                          "npm install + node dev server",
                          {"mode": "node", "start_command": "npm start"})

    # --- Priority 4: Python ---
    if "manage.py" in names:
        return ProjectInfo(ProjectType.PYTHON, 0.9,
                          "Django manage.py detected",
                          "python manage.py runserver",
                          {"mode": "python", "sub_type": "django"})

    if "app.py" in names:
        return ProjectInfo(ProjectType.PYTHON, 0.85,
                          "app.py detected (Flask/FastAPI)",
                          "python app.py",
                          {"mode": "python", "sub_type": "flask"})

    if "requirements.txt" in names:
        return ProjectInfo(ProjectType.PYTHON, 0.8,
                          "requirements.txt detected",
                          "python -m script or python app.py",
                          {"mode": "python"})

    # --- Priority 5: Static website ---
    if "index.html" in names:
        server_indicators = [".php", "composer.json", ".sql", "package.json",
                             "requirements.txt", "app.py", "manage.py"]
        if _has_no_server_files(names, server_indicators):
            return ProjectInfo(ProjectType.STATIC, 0.9,
                              "Static HTML site (index.html, no server files) detected",
                              "Built-in static server",
                              {"mode": "static"})

    # --- Priority 6: Desktop software ---
    if ".exe" in suffixes or any(n.endswith(".exe") for n in names):
        return ProjectInfo(ProjectType.DESKTOP, 0.75,
                          ".exe executable detected",
                          "Controlled sandbox launch of .exe",
                          {"mode": "desktop", "requires_warning": True})

    if ".jar" in suffixes or any(n.endswith(".jar") for n in names):
        return ProjectInfo(ProjectType.DESKTOP, 0.75,
                          ".jar executable detected",
                          "Controlled sandbox launch of .jar",
                          {"mode": "desktop", "requires_warning": True})

    # Unknown
    return ProjectInfo(ProjectType.UNKNOWN, 0.0,
                      "Could not determine project type",
                      None, {})


if __name__ == "__main__":
    import tempfile
    import shutil

    # Test 1: Static HTML
    test_dir = tempfile.mkdtemp()
    try:
        (Path(test_dir) / "index.html").write_text("<html><body>Hello</body></html>")
        (Path(test_dir) / "style.css").write_text("body { color: black; }")
        result = detect(test_dir)
        print(f"Test 1 - Static HTML: {result.project_type}, confidence={result.confidence}")
        print(f"  Reason: {result.reason}")
        print(f"  Entry: {result.entry_point}")
        print(f"  Launch plan: {result.launch_plan}")
    finally:
        shutil.rmtree(test_dir)

    # Test 2: PHP project
    test_dir2 = tempfile.mkdtemp()
    try:
        content = "<?php echo 'Hello'; ?>"
        (Path(test_dir2) / "index.php").write_text(content)
        (Path(test_dir2) / "style.css").write_text("body { color: black; }")
        result2 = detect(test_dir2)
        print(f"\nTest 2 - PHP: {result2.project_type}, confidence={result2.confidence}")
        print(f"  Reason: {result2.reason}")
        print(f"  Entry: {result2.entry_point}")
        print(f"  Launch plan: {result2.launch_plan}")
    finally:
        shutil.rmtree(test_dir2)

    # Test 3: PHP + SQL
    test_dir3 = tempfile.mkdtemp()
    try:
        (Path(test_dir3) / "index.php").write_text("<?php echo 'Hello'; ?>")
        (Path(test_dir3) / "database.sql").write_text("CREATE TABLE test (id INT);")
        result3 = detect(test_dir3)
        print(f"\nTest 3 - PHP + SQL: {result3.project_type}, confidence={result3.confidence}")
        print(f"  Reason: {result3.reason}")
        print(f"  Entry: {result3.entry_point}")
        print(f"  Launch plan: {result3.launch_plan}")
    finally:
        shutil.rmtree(test_dir3)

    # Test 4: Node.js
    test_dir4 = tempfile.mkdtemp()
    try:
        (Path(test_dir4) / "package.json").write_text('{"name": "test"}')
        (Path(test_dir4) / "index.js").write_text('console.log("Hello");')
        result4 = detect(test_dir4)
        print(f"\nTest 4 - Node.js: {result4.project_type}, confidence={result4.confidence}")
        print(f"  Reason: {result4.reason}")
        print(f"  Entry: {result4.entry_point}")
        print(f"  Launch plan: {result4.launch_plan}")
    finally:
        shutil.rmtree(test_dir4)

    # Test 5: Python (app.py)
    test_dir5 = tempfile.mkdtemp()
    try:
        (Path(test_dir5) / "app.py").write_text('print("Hello")')
        result5 = detect(test_dir5)
        print(f"\nTest 5 - Python (app.py): {result5.project_type}, confidence={result5.confidence}")
        print(f"  Reason: {result5.reason}")
        print(f"  Entry: {result5.entry_point}")
        print(f"  Launch plan: {result5.launch_plan}")
    finally:
        shutil.rmtree(test_dir5)

    # Test 6: Python (requirements.txt)
    test_dir6 = tempfile.mkdtemp()
    try:
        (Path(test_dir6) / "requirements.txt").write_text("flask>=2.0\n")
        result6 = detect(test_dir6)
        print(f"\nTest 6 - Python (req): {result6.project_type}, confidence={result6.confidence}")
        print(f"  Reason: {result6.reason}")
        print(f"  Entry: {result6.entry_point}")
        print(f"  Launch plan: {result6.launch_plan}")
    finally:
        shutil.rmtree(test_dir6)

    # Test 7: Django (manage.py)
    test_dir7 = tempfile.mkdtemp()
    try:
        (Path(test_dir7) / "manage.py").write_text("from django.core.management import execute_from_command_line")
        result7 = detect(test_dir7)
        print(f"\nTest 7 - Django: {result7.project_type}, confidence={result7.confidence}")
        print(f"  Reason: {result7.reason}")
        print(f"  Entry: {result7.entry_point}")
        print(f"  Launch plan: {result7.launch_plan}")
    finally:
        shutil.rmtree(test_dir7)

    # Test 8: Flutter
    test_dir8 = tempfile.mkdtemp()
    try:
        (Path(test_dir8) / "pubspec.yaml").write_text("name: test")
        result8 = detect(test_dir8)
        print(f"\nTest 8 - Flutter: {result8.project_type}, confidence={result8.confidence}")
        print(f"  Reason: {result8.reason}")
        print(f"  Entry: {result8.entry_point}")
        print(f"  Launch plan: {result8.launch_plan}")
    finally:
        shutil.rmtree(test_dir8)

    # Test 9: .exe
    test_dir9 = tempfile.mkdtemp()
    try:
        (Path(test_dir9) / "app.exe").write_text("")
        result9 = detect(test_dir9)
        print(f"\nTest 9 - .exe: {result9.project_type}, confidence={result9.confidence}")
        print(f"  Reason: {result9.reason}")
        print(f"  Entry: {result9.entry_point}")
        print(f"  Launch plan: {result9.launch_plan}")
    finally:
        shutil.rmtree(test_dir9)

    # Test 10: .jar
    test_dir10 = tempfile.mkdtemp()
    try:
        (Path(test_dir10) / "app.jar").write_text("")
        result10 = detect(test_dir10)
        print(f"\nTest 10 - .jar: {result10.project_type}, confidence={result10.confidence}")
        print(f"  Reason: {result10.reason}")
        print(f"  Entry: {result10.entry_point}")
        print(f"  Launch plan: {result10.launch_plan}")
    finally:
        shutil.rmtree(test_dir10)