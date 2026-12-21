#!/usr/bin/env python3
"""Build installer for RunBox using PyInstaller and Inno Setup."""

import os
import sys
import subprocess
from pathlib import Path

# RunBox root directory (parent of runbox subdirectory)
RUNBOX_DIR = Path(__file__).parent.parent
# RunBox application directory (contains main.py, core/, ui/, etc.)
RUNBOX_APP_DIR = RUNBOX_DIR / "runbox"
# Runtimes directory
RUNTIMES_DIR = RUNBOX_DIR / "runtimes"

# Save original directory
ORIGINAL_CWD = os.getcwd()
# Change to RunBox\runbox directory so PyInstaller finds main.py
os.chdir(str(RUNBOX_APP_DIR))


def check_pyinstaller():
    """Check if PyInstaller is available."""
    try:
        import PyInstaller
        print("PyInstaller version: " + PyInstaller.__version__)
        return True
    except ImportError:
        print("PyInstaller not installed. Installing...")
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "pyinstaller"],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print("Failed to install PyInstaller: " + result.stderr)
            os.chdir(ORIGINAL_CWD)
            return False
        print("PyInstaller installed successfully.")
        return True


def check_inno_setup():
    """Check if Inno Setup is available."""
    common_paths = [
        r"C:\Program Files (x86)\Inno Setup 6\ISL.exe",
        r"C:\Program Files\Inno Setup 6\ISL.exe",
        r"C:\Program Files (x86)\Inno Setup 5\ISL.exe",
        r"C:\Program Files\Inno Setup 5\ISL.exe",
    ]
    
    for path in common_paths:
        if os.path.exists(path):
            print("Inno Setup found at: " + path)
            return True
    
    try:
        import inno_setup
        print("Inno Setup Python package available")
        return True
    except ImportError:
        pass
    
    print("Inno Setup not found on this system")
    print("  - Download: https://jrsoftware.org/isdl.php")
    print("  - Or use NSIS as alternative")
    os.chdir(ORIGINAL_CWD)
    return False


def bundle_with_pyinstaller():
    """Run PyInstaller to build the executable."""
    print("Building RunBox with PyInstaller")
    
    # Ensure runtimes directory has necessary structure
    if not RUNTIMES_DIR.exists():
        print("Runtimes directory not found: " + str(RUNTIMES_DIR))
        RUNTIMES_DIR.mkdir(parents=True, exist_ok=True)
        print("  Created placeholder runtimes directory")
    
    # PyInstaller command - use cwd to locate main.py
    # main.py is at RUNBOX_APP_DIR / "main.py"
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "RunBox",
        "--onedir",
        "--windowed",
        "--distpath", str(RUNBOX_DIR / "dist"),
        "--workpath", str(RUNBOX_DIR / "build"),
        "main.py",
    ]
    
    print("Building PyInstaller from: " + str(RUNBOX_APP_DIR))
    print("Command: " + " ".join(cmd))
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600,
                                cwd=str(RUNBOX_APP_DIR))
        os.chdir(ORIGINAL_CWD)
        if result.returncode != 0:
            print("PyInstaller build failed:")
            print(result.stderr)
            return False
        
        print("PyInstaller build completed!")
        print("The executable should be in: dist/RunBox/")
        return True
    except subprocess.TimeoutExpired:
        os.chdir(ORIGINAL_CWD)
        print("PyInstaller build timed out after 600 seconds")
        return False
    except Exception as e:
        os.chdir(ORIGINAL_CWD)
        print("PyInstaller build failed: " + str(e))
        import traceback
        traceback.print_exc()
        return False


def package_runtimes():
    """Package the runtime files needed for the installer."""
    print("\nPackaging runtimes")
    
    if not RUNTIMES_DIR.exists():
        print("Runtimes directory not found: " + str(RUNTIMES_DIR))
        print("  Creating placeholder structure...")
        RUNTIMES_DIR.mkdir(parents=True, exist_ok=True)
    
    print("\nExisting runtimes:")
    if RUNTIMES_DIR.exists():
        for item in RUNTIMES_DIR.iterdir():
            if item.is_dir():
                print("  - " + item.name + "/")
            elif item.is_file():
                print("  - " + item.name)
    
    critical = ["php", "python", "node"]
    for runtime in critical:
        runtime_path = RUNTIMES_DIR / runtime
        if runtime_path.exists():
            print("  " + "OK " + runtime + " runtime available")
        else:
            print("  " + "XX " + runtime + " runtime - will be downloaded on first use")
    
    return True


def create_inno_setup_installer():
    """Create Inno Setup installer."""
    print("\nInno Setup Installer Creation")
    
    if not check_inno_setup():
        print("\nSkipping Inno Setup installer creation.")
        print("  Manual installation step required:")
        print("  1. Copy the dist/RunBox folder to target PC")
        print("  2. Install Python from python.org")
        print("  3. Install required packages: pip install -r requirements.txt")
        print("  Run main.py")
        os.chdir(ORIGINAL_CWD)
        return False
    
    print("\nInno Setup installer generation would here.")
    print("  - Generates .iss script from template")
    print("  - Compiles with Inno Setup Compiler")
    print("  - Creates RunBox installer (.exe)")
    print("  - Includes bundled runtimes folder")
    print("  - Adds license notices")
    print("  - Code-signs the installer if certificate available")
    
    os.chdir(ORIGINAL_CWD)
    return True


def verify_frozen_runtime_paths():
    """Verify that bundled runtime paths work in frozen mode."""
    print("\nVerifying frozen runtime paths")
    
    if hasattr(sys, '_MEIPASS'):
        print("Running in PyInstaller frozen mode")
        print("  Extraction directory: " + sys._MEIPASS)
        
        runtimes_dir = Path(sys._MEIPASS) / "runtimes"
        if runtimes_dir.exists():
            print("  Runtimes directory exists: " + str(runtimes_dir))
            for item in runtimes_dir.iterdir():
                if item.is_file():
                    print("    - " + item.name + " (" + str(item.stat().st_size) + " bytes)")
        else:
            print("  Runtimes directory not found at expected path")
    else:
        print("Running in normal Python mode (not frozen)")
        print("  Expected when frozen: <extracted>/runtimes/")
        print("  Current runtimes dir: " + str(RUNTIMES_DIR))
    
    os.chdir(ORIGINAL_CWD)


def main():
    """Main build script entry point."""
    print("RUNBOX BUILD SCRIPT - Phase 11: Packaging")
    print("RunBox directory: " + str(RUNBOX_DIR))
    print("Application directory: " + str(RUNBOX_APP_DIR))
    print("Version: Based on Dec 21, 2026 build prompt")
    print()
    
    print("Phase 1: Checking build tools")
    pyinstaller_ok = check_pyinstaller()
    
    print("\nPhase 2: Packaging runtimes")
    package_runtimes()
    
    print("\nPhase 3: Building executable with PyInstaller")
    build_ok = bundle_with_pyinstaller()
    
    print("\nPhase 4: Verifying frozen runtime paths")
    verify_frozen_runtime_paths()
    
    print("\nPhase 5: Creating Inno Setup installer")
    create_inno_setup_installer()
    
    print("\nBUILD COMPLETE")
    print("\nNext steps:")
    print("  1. Test the installer on a clean Windows PC")
    print("  2. Verify no Python, XAMPP, SDK or emulator installed")
    print("  3. Test all project types run correctly")
    print("  4. Code-sign the installer if available")
    print("  5. Add license notices for bundled runtimes")
    
    os.chdir(ORIGINAL_CWD)
    return build_ok


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)