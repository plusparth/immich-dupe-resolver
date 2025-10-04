"""Configuration management for Immich Duplicate Resolver."""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


class Config:
    """Configuration handler for Immich API connection."""

    def __init__(self, env_file: Optional[str] = None):
        """Initialize configuration.

        Args:
            env_file: Path to .env file. If None, looks for .env in current directory.
        """
        if env_file:
            load_dotenv(env_file)
        else:
            # Look for .env in current directory and project root
            current_dir = Path.cwd()
            project_root = Path(__file__).parent.parent.parent

            for env_path in [current_dir / ".env", project_root / ".env"]:
                if env_path.exists():
                    load_dotenv(env_path)
                    break

    @property
    def immich_url(self) -> str:
        """Get Immich server URL."""
        url = os.getenv("IMMICH_URL")
        if not url:
            raise ValueError("IMMICH_URL environment variable is required")
        return url.rstrip("/")

    @property
    def api_key(self) -> str:
        """Get Immich API key."""
        key = os.getenv("IMMICH_API_KEY")
        if not key:
            raise ValueError("IMMICH_API_KEY environment variable is required")
        return key

    @property
    def api_base_url(self) -> str:
        """Get the base API URL."""
        return f"{self.immich_url}/api"

    def get_headers(self) -> dict:
        """Get headers for API requests."""
        return {
            "X-API-Key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json"
        }