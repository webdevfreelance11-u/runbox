#!/usr/bin/env python3
"""Test script for input methods."""
import sys
import os

# Add the runbox directory to the path
sys.path.insert(0, r'E:\D\uxui\runbox')

from core.input_methods import InputMethods
from pathlib import Path
import tempfile
import shutil
import json

# Create a mock sandbox manager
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
    test_path = Path(test_dir)
    test_path.joinpath("index.html").write_text("<html><body>Hello</body></html>")
    test_path.joinpath("style.css").write_text("body { color: black; }")

    result = input_methods._load_folder(test_path)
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
    test_path2 = Path(test_dir2)
    (test_path2 / "package.json").write_text('{"name": "test"}')
    (test_path2 / "index.js").write_text("console.log('Hello');")

    result = input_methods._load_folder(test_path2)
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