#!/usr/bin/env python3
"""RunBox - A desktop app that runs and tests websites, web apps, mobile apps and software inside one window."""

import sys
import os
from pathlib import Path

def main():
    """Entry point for RunBox application."""
    # Add the runbox directory to the path so we can import core modules
    runbox_dir = Path(__file__).parent
    sys.path.insert(0, str(runbox_dir))

    # Load environment configuration
    from dotenv import load_dotenv
    env_path = runbox_dir / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        print(f"Loaded configuration from {env_path}")
    else:
        print(f"Warning: No .env file found at {env_path}. Using defaults.")

    # Import and start the main window
    from ui.main_window import MainWindow

    app = MainWindow()
    app.show()
    
    # Start the Qt event loop
    sys.exit(app.exec())


if __name__ == "__main__":
    main()