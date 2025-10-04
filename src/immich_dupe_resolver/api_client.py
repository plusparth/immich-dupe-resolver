"""Immich API client for duplicate detection."""

import requests
from typing import List, Dict, Any, Optional
from .config import Config


class ImmichAPIClient:
    """Client for interacting with Immich API."""

    def __init__(self, config: Config):
        """Initialize the API client.

        Args:
            config: Configuration instance with API credentials.
        """
        self.config = config
        self.session = requests.Session()
        self.session.headers.update(config.get_headers())

    def get_duplicates(self) -> List[Dict[str, Any]]:
        """Fetch duplicate asset groups from Immich.

        Returns:
            List of duplicate groups, each containing multiple assets.
        """
        url = f"{self.config.api_base_url}/duplicates"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to fetch duplicates: {e}")

    def get_asset_info(self, asset_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific asset.

        Args:
            asset_id: The ID of the asset to fetch.

        Returns:
            Asset information including metadata.
        """
        url = f"{self.config.api_base_url}/assets/{asset_id}"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to fetch asset {asset_id}: {e}")

    def get_asset_statistics(self, asset_id: str) -> Optional[Dict[str, Any]]:
        """Get statistics for a specific asset.

        Args:
            asset_id: The ID of the asset.

        Returns:
            Asset statistics if available.
        """
        url = f"{self.config.api_base_url}/assets/{asset_id}/statistics"

        try:
            response = self.session.get(url)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return None  # Statistics might not be available for all assets

    def get_all_albums(self, asset_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all albums, optionally filtered by asset.

        Args:
            asset_id: If provided, only returns albums containing this asset.

        Returns:
            List of albums.
        """
        url = f"{self.config.api_base_url}/albums"
        params = {}
        if asset_id:
            params["assetId"] = asset_id

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return []  # Return empty list if albums API not available

    def get_asset_albums(self, asset_id: str) -> List[Dict[str, Any]]:
        """Get all albums that contain a specific asset.

        Args:
            asset_id: The ID of the asset.

        Returns:
            List of albums containing the asset.
        """
        return self.get_all_albums(asset_id=asset_id)

    def delete_asset(self, asset_id: str) -> bool:
        """Delete a specific asset from Immich.

        Args:
            asset_id: The ID of the asset to delete.

        Returns:
            True if deletion was successful, False otherwise.
        """
        url = f"{self.config.api_base_url}/assets"

        try:
            response = self.session.delete(url, json={"ids": [asset_id]})
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            print(f"Failed to delete asset {asset_id}: {e}")
            return False

    def create_stack(self, asset_ids: List[str]) -> bool:
        """Create a stack from a list of asset IDs.

        Args:
            asset_ids: List of asset IDs to stack together.

        Returns:
            True if stack creation was successful, False otherwise.
        """
        if len(asset_ids) < 2:
            print("Need at least 2 assets to create a stack")
            return False

        url = f"{self.config.api_base_url}/stacks"

        try:
            response = self.session.post(url, json={"assetIds": asset_ids})
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            print(f"Failed to create stack: {e}")
            return False

    def update_asset_favorite(self, asset_id: str, is_favorite: bool) -> bool:
        """Update the favorite status of an asset.

        Args:
            asset_id: The ID of the asset to update.
            is_favorite: Whether the asset should be favorited.

        Returns:
            True if update was successful, False otherwise.
        """
        url = f"{self.config.api_base_url}/assets/{asset_id}"

        try:
            response = self.session.put(url, json={"isFavorite": is_favorite})
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            print(f"Failed to update favorite status for asset {asset_id}: {e}")
            return False

    def add_asset_to_album(self, album_id: str, asset_ids: List[str]) -> bool:
        """Add assets to an album.

        Args:
            album_id: The ID of the album.
            asset_ids: List of asset IDs to add to the album.

        Returns:
            True if addition was successful, False otherwise.
        """
        url = f"{self.config.api_base_url}/albums/{album_id}/assets"

        try:
            response = self.session.put(url, json={"ids": asset_ids})
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            print(f"Failed to add assets to album {album_id}: {e}")
            return False
