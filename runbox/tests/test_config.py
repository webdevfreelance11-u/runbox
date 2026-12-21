#!/usr/bin/env python3
"""Unit tests for RunBox configuration and secret masking."""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__) + "/..")

from core.config import settings


def test_env_loading():
    """Test that .env values are loaded correctly."""
    assert settings.AI_PROVIDER == "openai"
    assert settings.AI_MODEL == "gpt-4o"
    assert settings.DB_HOST == "127.0.0.1"
    assert settings.DB_NAME == "runbox_temp"


def test_secret_masking():
    """Test that secret values are masked in log output."""
    # Test long secret - should be masked
    masked = settings.mask_secret("sk-test12345abc")
    assert masked == "***MASKED***", f"Expected '***MASKED***', got '{masked}'"

    # Test empty secret
    masked = settings.mask_secret("")
    assert masked == "***MASKED***", f"Expected '***MASKED***', got '{masked}'"

    # Test default placeholder
    masked = settings.mask_secret("your-api-key-here")
    assert masked == "***MASKED***", f"Expected '***MASKED***', got '{masked}'"


def test_defaults():
    """Test default configuration values."""
    assert settings.AI_PROVIDER == "openai"
    assert settings.AI_MODEL == "gpt-4o"
    assert settings.DB_HOST == "127.0.0.1"
    assert settings.DB_NAME == "runbox_temp"
    assert settings.THEME == "dark"
    assert settings.DEFAULT_DEVICE == "desktop"
    assert settings.TEMP_WORKSPACE_DIR == "/tmp/runbox_sandbox"


if __name__ == "__main__":
    test_env_loading()
    print("test_env_loading PASSED")

    test_secret_masking()
    print("test_secret_masking PASSED")

    test_defaults()
    print("test_defaults PASSED")

    print("\nAll Phase 1 exit criteria tests PASSED!")