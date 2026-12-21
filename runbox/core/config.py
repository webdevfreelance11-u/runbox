#!/usr/bin/env python3
"""Configuration loader with python-dotenv and typed defaults for RunBox."""

import os
from pathlib import Path
from dotenv import load_dotenv


# Base paths
RUNBOX_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = RUNBOX_DIR
ENV_PATH = PROJECT_DIR / ".env"
ENV_EXAMPLE_PATH = PROJECT_DIR / ".env.example"

# Load .env if it exists
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
else:
    # Try loading from example if .env doesn't exist yet
    if ENV_EXAMPLE_PATH.exists():
        load_dotenv(ENV_EXAMPLE_PATH, override=False)


def env_str(key: str, default: str = "") -> str:
    """Get an environment string value with a default."""
    return os.getenv(key, default)


def env_bool(key: str, default: bool = False) -> bool:
    """Get an environment boolean value."""
    val = os.getenv(key)
    if val is None:
        return default
    return val.lower() in ("1", "true", "yes", "y", "on")


def env_int(key: str, default: int = 0) -> int:
    """Get an environment integer value."""
    val = os.getenv(key)
    if val is None:
        return default
    try:
        return int(val)
    except ValueError:
        return default


# Typed defaults for RunBox configuration
class Settings:
    """Typed settings read from .env or defaults."""

    # AI Provider settings
    AI_PROVIDER: str = env_str("AI_PROVIDER", "openai")
    AI_MODEL: str = env_str("AI_MODEL", "gpt-4o")
    AI_API_KEY: str = env_str("AI_API_KEY", "")

    # Database settings
    DB_HOST: str = env_str("DB_HOST", "127.0.0.1")
    DB_USER: str = env_str("DB_USER", "root")
    DB_PASSWORD: str = env_str("DB_PASSWORD", "")
    DB_NAME: str = env_str("DB_NAME", "runbox_temp")

    # Temporary workspace
    TEMP_WORKSPACE_DIR: str = env_str(
        "TEMP_WORKSPACE_DIR", str(Path.home() / "runbox_sandbox")
    )

    # Application settings
    THEME: str = env_str("THEME", "dark")
    DEFAULT_DEVICE: str = env_str("DEFAULT_DEVICE", "desktop")

    @classmethod
    def mask_secret(cls, value: str) -> str:
        """Mask a secret value for logging."""
        if not value or value == "your-api-key-here" or value == "":
            return "***MASKED***"
        # Mask any actual secret value - show placeholder only
        return "***MASKED***"


# Global settings instance
settings = Settings()

# Ensure .env is in .gitignore - this is checked at startup
GITIGNORE_PATH = PROJECT_DIR / ".gitignore"
if GITIGNORE_PATH.exists():
    gitignore_content = GITIGNORE_PATH.read_text()
    if ".env" not in gitignore_content:
        # Note: we don't modify .gitignore automatically; project maintainers should ensure it
        pass