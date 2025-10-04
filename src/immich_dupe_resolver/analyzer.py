"""Duplicate analysis and display utilities."""

import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from .api_client import ImmichAPIClient


class DuplicateAnalyzer:
    """Analyzer for duplicate assets."""

    def __init__(self, api_client: ImmichAPIClient):
        """Initialize the analyzer.

        Args:
            api_client: Immich API client instance.
        """
        self.api_client = api_client
        self.console = Console()

    def analyze_duplicates(self, limit: int = 10) -> None:
        """Analyze and display duplicate groups.

        Args:
            limit: Maximum number of duplicate groups to analyze.
        """
        self.console.print(
            "[bold blue]Fetching duplicate groups from Immich...[/bold blue]"
        )

        try:
            duplicates = self.api_client.get_duplicates()

            if not duplicates:
                self.console.print("[yellow]No duplicate groups found.[/yellow]")
                return

            total_groups = len(duplicates)
            self.console.print(f"[green]Found {total_groups} duplicate groups[/green]")

            # Filter to only 2-asset groups for now
            two_asset_groups = [
                group for group in duplicates if len(group.get("assets", [])) == 2
            ]
            self.console.print(
                f"[cyan]Found {len(two_asset_groups)} groups with exactly 2 assets[/cyan]"
            )

            # Limit the number of groups to analyze
            groups_to_analyze = two_asset_groups[:limit]

            self.console.print(
                f"[cyan]Analyzing first {len(groups_to_analyze)} groups...[/cyan]\n"
            )

            for i, group in enumerate(groups_to_analyze, 1):
                self._display_duplicate_group(i, group)

        except Exception as e:
            self.console.print(f"[red]Error analyzing duplicates: {e}[/red]")

    def _display_duplicate_group(
        self, group_number: int, group: Dict[str, Any]
    ) -> None:
        """Display information about a duplicate group.

        Args:
            group_number: The group number for display.
            group: The duplicate group data.
        """
        # Create a panel for each group
        panel_title = f"Duplicate Group {group_number}"

        # Extract assets from the group
        assets = group.get("assets", [])
        if not assets:
            self.console.print(
                f"[yellow]Group {group_number}: No assets found[/yellow]"
            )
            return

        # Create table for assets in this group
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Asset ID", style="cyan", no_wrap=True)
        table.add_column("Original Filename", style="green")
        table.add_column("File Size", style="yellow")
        table.add_column("Type", style="blue")
        table.add_column("Created", style="white")
        table.add_column("Dimensions", style="red")
        table.add_column("User Intent", style="magenta")

        for asset in assets:
            # Get additional asset details
            try:
                asset_details = self.api_client.get_asset_info(asset["id"])

                # Format file size
                file_size = self._format_file_size(
                    asset_details.get("exifInfo", {}).get("fileSizeInByte")
                )

                # Format creation date
                created_date = self._format_date(asset_details.get("fileCreatedAt"))

                # Format dimensions
                exif = asset_details.get("exifInfo", {})
                dimensions = f"{exif.get('exifImageWidth', '?')}x{exif.get('exifImageHeight', '?')}"

                # Calculate user intent score
                user_intent = self._calculate_user_intent(asset_details)

                table.add_row(
                    asset["id"][:8] + "...",  # Truncated ID
                    asset_details.get("originalFileName", "Unknown"),
                    file_size,
                    asset_details.get("type", "Unknown"),
                    created_date,
                    dimensions,
                    user_intent,
                )

            except Exception as e:
                # If we can't get details, show basic info
                table.add_row(
                    asset["id"][:8] + "...",
                    "Error fetching details",
                    "Unknown",
                    "Unknown",
                    "Unknown",
                    "Unknown",
                    "Unknown",
                )

        # Display the group
        panel = Panel(table, title=panel_title, border_style="blue")
        self.console.print(panel)

        # Show duplicate group metadata if available
        if "duplicateId" in group:
            self.console.print(f"[dim]Duplicate ID: {group['duplicateId']}[/dim]")

        self.console.print()  # Empty line between groups

    def _format_file_size(self, size_bytes: Optional[int]) -> str:
        """Format file size in human readable format.

        Args:
            size_bytes: File size in bytes.

        Returns:
            Formatted file size string.
        """
        if size_bytes is None:
            return "Unknown"

        for unit in ["B", "KB", "MB", "GB"]:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    def _format_date(self, date_str: Optional[str]) -> str:
        """Format date string for display.

        Args:
            date_str: ISO date string.

        Returns:
            Formatted date string.
        """
        if not date_str:
            return "Unknown"

        try:
            # Parse ISO date and format for display
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d %H:%M")
        except:
            return date_str[:16]  # Fallback to truncated string

    def export_analysis_json(self, filename: str = "duplicate_analysis.json") -> None:
        """Export duplicate analysis to JSON file.

        Args:
            filename: Output filename.
        """
        try:
            duplicates = self.api_client.get_duplicates()

            # Filter to only 2-asset groups
            two_asset_groups = [
                group for group in duplicates if len(group.get("assets", [])) == 2
            ]
            self.console.print(
                f"[cyan]Exporting {len(two_asset_groups)} groups with exactly 2 assets[/cyan]"
            )

            # Enrich with detailed asset information
            enriched_data = []
            for group in two_asset_groups:
                enriched_group = {"group": group, "asset_details": []}

                for asset in group.get("assets", []):
                    try:
                        details = self.api_client.get_asset_info(asset["id"])
                        enriched_group["asset_details"].append(details)
                    except:
                        enriched_group["asset_details"].append(
                            {"error": "Failed to fetch details", "id": asset["id"]}
                        )

                enriched_data.append(enriched_group)

            with open(filename, "w") as f:
                json.dump(enriched_data, f, indent=2, default=str)

            self.console.print(f"[green]Analysis exported to {filename}[/green]")

        except Exception as e:
            self.console.print(f"[red]Error exporting analysis: {e}[/red]")

    def _calculate_user_intent(self, asset_details: Dict[str, Any]) -> str:
        """Calculate user intent score for an asset.

        Args:
            asset_details: Detailed asset information.

        Returns:
            Formatted string showing user intent indicators.
        """
        intent_indicators = []

        # Check if favorited
        if asset_details.get("isFavorite", False):
            intent_indicators.append("⭐")

        # Check if in albums
        try:
            albums = self.api_client.get_asset_albums(asset_details["id"])
            if albums:
                intent_indicators.append(f"📁{len(albums)}")
        except:
            pass  # Albums API might fail

        # Check if has tags
        tags = asset_details.get("tags", [])
        if tags:
            intent_indicators.append(f"🏷️{len(tags)}")

        # If no indicators, show file size as quality proxy
        if not intent_indicators:
            exif = asset_details.get("exifInfo", {})
            file_size = exif.get("fileSizeInByte", 0)

            # Show file size class (better proxy for quality than resolution)
            if file_size > 10_000_000:  # > 10MB
                intent_indicators.append("📸HQ")
            elif file_size > 3_000_000:  # > 3MB
                intent_indicators.append("📸MQ")
            elif file_size > 0:
                intent_indicators.append("📸LQ")
            else:
                intent_indicators.append("📸?")

        return " ".join(intent_indicators) if intent_indicators else "—"

    def _calculate_aspect_ratio(self, asset_details: Dict[str, Any]) -> Optional[float]:
        """Calculate the aspect ratio of an image accounting for EXIF orientation.

        Args:
            asset_details: Detailed asset information.

        Returns:
            Aspect ratio (width/height) or None if dimensions not available.
        """
        exif = asset_details.get("exifInfo", {})
        width = exif.get("exifImageWidth")
        height = exif.get("exifImageHeight")
        orientation = exif.get("orientation")

        if not width or not height:
            return None

        # EXIF orientation values that require swapping width/height
        # 5, 6, 7, 8 are rotated 90 or 270 degrees
        if orientation in ["5", "6", "7", "8"]:
            # Swap width and height for rotated images
            width, height = height, width

        return width / height

    def _is_true_duplicate_group(self, group: Dict[str, Any]) -> bool:
        """Check if a duplicate group contains true duplicates based on filename patterns and timestamps.

        Args:
            group: The duplicate group data.

        Returns:
            True if this is a true duplicate group (same photo, different versions).
        """
        assets = group.get("assets", [])
        if len(assets) != 2:
            return False  # Only handle 2-asset groups for now

        # Need to get detailed asset info to access EXIF data
        try:
            asset_details = []
            for asset in assets:
                details = self.api_client.get_asset_info(asset["id"])
                asset_details.append(details)
        except:
            return False  # If we can't get details, don't treat as true duplicate

        # Extract relevant data for comparison
        data = []
        for details in asset_details:
            filename = details.get("originalFileName", "")
            base_name = self._get_base_filename(filename)

            data.append(
                {
                    "filename": filename,
                    "base_name": base_name,
                    "timestamp": details.get("fileCreatedAt"),
                    "capture_time": details.get("exifInfo", {}).get("dateTimeOriginal"),
                    "aspect_ratio": self._calculate_aspect_ratio(details),
                    "device_id": details.get("deviceId", ""),
                    "details": details,
                }
            )

        # Try filename + timestamp + aspect ratio matching (original logic)
        if self._check_standard_duplicate_criteria(data):
            return True

        # Try iOS/Lightroom special case: different filenames but identical capture time
        if self._check_ios_lightroom_duplicate_criteria(data):
            return True

        return False

    def _get_base_filename(self, filename: str) -> str:
        """Extract base filename removing extension and +N suffixes."""
        # Remove extension
        base_name = filename.rsplit(".", 1)[0] if "." in filename else filename
        # Remove +N suffix pattern
        if "+1" in base_name or "+2" in base_name or "+3" in base_name:
            base_name = base_name.split("+")[0]
        return base_name

    def _check_standard_duplicate_criteria(self, data: List[Dict]) -> bool:
        """Check standard duplicate criteria: filename + timestamp + aspect ratio."""
        base_names = [d["base_name"] for d in data]
        timestamps = [d["timestamp"] for d in data]
        aspect_ratios = [d["aspect_ratio"] for d in data]

        filenames_match = len(set(base_names)) == 1
        timestamps_match = len(set(timestamps)) == 1 and timestamps[0] is not None

        if aspect_ratios[0] is not None and aspect_ratios[1] is not None:
            aspect_ratios_match = abs(aspect_ratios[0] - aspect_ratios[1]) < 0.01
        else:
            aspect_ratios_match = False

        return filenames_match and timestamps_match and aspect_ratios_match

    def _check_ios_lightroom_duplicate_criteria(self, data: List[Dict]) -> bool:
        """Check special case: iOS upload + Lightroom plugin with identical capture time."""
        # Both files must have identical capture time (down to millisecond)
        capture_times = [d["capture_time"] for d in data]
        if len(set(capture_times)) != 1 or capture_times[0] is None:
            return False

        # Check aspect ratios match
        aspect_ratios = [d["aspect_ratio"] for d in data]
        if aspect_ratios[0] is None or aspect_ratios[1] is None:
            return False
        if abs(aspect_ratios[0] - aspect_ratios[1]) >= 0.01:
            return False

        # One file should be iOS pattern, other should be from Lightroom plugin
        ios_file = None
        lightroom_file = None

        for d in data:
            if self._is_ios_filename_pattern(d["filename"]):
                ios_file = d
            elif self._is_lightroom_plugin_upload(d["device_id"]):
                lightroom_file = d

        return ios_file is not None and lightroom_file is not None

    def _is_ios_filename_pattern(self, filename: str) -> bool:
        """Check if filename follows iOS upload pattern (dash-separated all caps UUID)."""
        # Remove extension
        name = filename.rsplit(".", 1)[0] if "." in filename else filename

        # iOS pattern: ALL-CAPS with dashes, typically 8-4-4-4-12 format
        # Example: A1B2C3D4-E5F6-G7H8-I9J0-K1L2M3N4O5P6
        parts = name.split("-")
        if len(parts) != 5:
            return False

        # Check if all parts are uppercase alphanumeric and correct lengths
        expected_lengths = [8, 4, 4, 4, 12]
        for i, part in enumerate(parts):
            if len(part) != expected_lengths[i]:
                return False
            if not part.isalnum() or not all(c.isupper() or c.isdigit() for c in part):
                return False

        return True

    def _is_lightroom_plugin_upload(self, device_id: str) -> bool:
        """Check if the upload came from Lightroom Immich Upload Plugin."""
        return "lightroom" in device_id.lower() or "immich-upload" in device_id.lower()

    def _get_preferred_asset(
        self, assets: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Get the preferred asset and any required transfers from a list of duplicate assets.

        Args:
            assets: List of asset data.

        Returns:
            Dict with preferred_asset_id and transfer operations, or None if cannot resolve.
        """
        if len(assets) != 2:
            return None

        try:
            asset_data = self._load_asset_comparison_data(assets)
            if not asset_data:
                return None

            # Sort by file size (larger first)
            asset_data.sort(key=lambda x: x["file_size"], reverse=True)
            larger, smaller = asset_data[0], asset_data[1]

            # Calculate required transfers
            transfers = self._calculate_required_transfers(larger, smaller)

            return {
                "preferred_asset_id": larger["id"],
                "delete_asset_id": smaller["id"],
                "transfers": transfers,
                "larger_asset": larger,
                "smaller_asset": smaller,
            }
        except:
            return None

    def _load_asset_comparison_data(
        self, assets: List[Dict[str, Any]]
    ) -> Optional[List[Dict[str, Any]]]:
        """Load detailed comparison data for assets."""
        asset_data = []
        for asset in assets:
            try:
                asset_details = self.api_client.get_asset_info(asset["id"])
                album_list = self.api_client.get_asset_albums(asset["id"])

                asset_data.append(
                    {
                        "id": asset["id"],
                        "is_favorite": asset_details.get("isFavorite", False),
                        "album_list": album_list,
                        "album_ids": set(album["id"] for album in album_list),
                        "file_size": asset_details.get("exifInfo", {}).get(
                            "fileSizeInByte", 0
                        ),
                        "details": asset_details,
                    }
                )
            except:
                return None
        return asset_data

    def _calculate_required_transfers(
        self, larger: Dict, smaller: Dict
    ) -> List[Dict[str, Any]]:
        """Calculate what transfers are needed to preserve user intent."""
        transfers = []

        # Transfer favorite status if needed
        if smaller["is_favorite"] and not larger["is_favorite"]:
            transfers.append({"type": "favorite", "target_id": larger["id"]})

        # Transfer album memberships
        missing_albums = smaller["album_ids"] - larger["album_ids"]
        for album_id in missing_albums:
            # Find album name for better messaging
            album_name = None
            for album in smaller["album_list"]:
                if album["id"] == album_id:
                    album_name = album.get("albumName", "Unknown Album")
                    break

            transfers.append(
                {
                    "type": "album",
                    "album_id": album_id,
                    "album_name": album_name or "Unknown Album",
                    "target_id": larger["id"],
                }
            )

        return transfers

    def _generate_pairwise_combinations(
        self, assets: List[Dict[str, Any]]
    ) -> List[List[Dict[str, Any]]]:
        """Generate all pairwise combinations from a list of assets.

        Args:
            assets: List of assets to create pairs from.

        Returns:
            List of asset pairs.
        """
        pairs = []
        for i in range(len(assets)):
            for j in range(i + 1, len(assets)):
                pairs.append([assets[i], assets[j]])
        return pairs

    def _can_resolve_user_intent(self, larger_asset: Dict, smaller_asset: Dict) -> bool:
        """Check if larger asset has compatible user intent with smaller asset.

        Args:
            larger_asset: Asset data for the larger file.
            smaller_asset: Asset data for the smaller file.

        Returns:
            True if larger asset can safely replace smaller asset.
        """
        # Favorites: larger must have >= favorites
        if larger_asset["favorites"] < smaller_asset["favorites"]:
            return False

        # Tags: larger must have >= tags
        if larger_asset["tags"] < smaller_asset["tags"]:
            return False

        # Albums: larger must be in ALL albums that smaller is in (superset check)
        if not smaller_asset["album_ids"].issubset(larger_asset["album_ids"]):
            return False

        return True

    def analyze_resolvable_duplicates(self, limit: int = 100) -> None:
        """Analyze duplicate groups and show which ones can be safely resolved.

        Args:
            limit: Maximum number of duplicate groups to analyze.
        """
        self.console.print("[bold blue]Analyzing resolvable duplicates...[/bold blue]")

        try:
            duplicates = self.api_client.get_duplicates()
            two_asset_groups = [
                group for group in duplicates if len(group.get("assets", [])) == 2
            ]

            self.console.print(
                f"[green]Found {len(two_asset_groups)} groups with exactly 2 assets[/green]"
            )

            groups_to_analyze = two_asset_groups[:limit]
            resolvable_count = 0
            true_duplicate_count = 0

            for i, group in enumerate(groups_to_analyze, 1):
                # Check if it's a true duplicate
                is_true_duplicate = self._is_true_duplicate_group(group)

                if is_true_duplicate:
                    true_duplicate_count += 1

                    # Check if we can resolve it
                    preferred_asset_id = self._get_preferred_asset(group["assets"])

                    if preferred_asset_id:
                        resolvable_count += 1
                        self._display_resolvable_group(i, group, preferred_asset_id)
                    else:
                        self._display_non_resolvable_group(
                            i, group, "User intent conflict"
                        )
                else:
                    reason = self._get_non_duplicate_reason(group)
                    self._display_non_resolvable_group(i, group, reason)

            self.console.print(f"\n[bold green]Summary:[/bold green]")
            self.console.print(f"  Total groups analyzed: {len(groups_to_analyze)}")
            self.console.print(f"  True duplicates found: {true_duplicate_count}")
            self.console.print(f"  Safely resolvable: {resolvable_count}")

        except Exception as e:
            self.console.print(f"[red]Error analyzing resolvable duplicates: {e}[/red]")

    def _display_resolvable_group(
        self, group_number: int, group: Dict[str, Any], preferred_asset_id: str
    ) -> None:
        """Display a resolvable duplicate group with the preferred choice.

        Args:
            group_number: The group number for display.
            group: The duplicate group data.
            preferred_asset_id: The ID of the preferred asset to keep.
        """
        assets = group.get("assets", [])

        # Create table for this resolvable group
        table = Table(show_header=True, header_style="bold green")
        table.add_column("Status", style="bold", width=8)
        table.add_column("Asset ID", style="cyan", no_wrap=True)
        table.add_column("Filename", style="green")
        table.add_column("File Size", style="yellow")
        table.add_column("Dimensions", style="blue")
        table.add_column("User Intent", style="magenta")

        for asset in assets:
            try:
                asset_details = self.api_client.get_asset_info(asset["id"])

                # Determine status
                status = "🟢 KEEP" if asset["id"] == preferred_asset_id else "🔴 DELETE"

                # Format data
                file_size = self._format_file_size(
                    asset_details.get("exifInfo", {}).get("fileSizeInByte")
                )
                exif = asset_details.get("exifInfo", {})
                dimensions = f"{exif.get('exifImageWidth', '?')}x{exif.get('exifImageHeight', '?')}"
                user_intent = self._calculate_user_intent(asset_details)

                table.add_row(
                    status,
                    asset["id"][:8] + "...",
                    asset_details.get("originalFileName", "Unknown"),
                    file_size,
                    dimensions,
                    user_intent,
                )

            except Exception as e:
                table.add_row(
                    "❌ ERROR",
                    asset["id"][:8] + "...",
                    "Error fetching details",
                    "Unknown",
                    "Unknown",
                    "Unknown",
                )

        # Display the group
        panel_title = f"[bold green]Resolvable Group {group_number}[/bold green]"
        panel = Panel(table, title=panel_title, border_style="green")
        self.console.print(panel)

        # Add photo URLs for comparison
        self.console.print("[bold cyan]📷 View images in Immich:[/bold cyan]")
        for asset in assets:
            status = "🟢 KEEP" if asset["id"] == preferred_asset_id else "🔴 DELETE"
            photo_url = f"{self.api_client.config.immich_url}/photos/{asset['id']}"
            self.console.print(f"  {status}: {photo_url}")

        self.console.print()

    def _display_non_resolvable_group(
        self, group_number: int, group: Dict[str, Any], reason: str
    ) -> None:
        """Display a non-resolvable duplicate group with the reason why.

        Args:
            group_number: The group number for display.
            group: The duplicate group data.
            reason: The reason why it's not resolvable.
        """
        assets = group.get("assets", [])

        # Create table for this non-resolvable group
        table = Table(show_header=True, header_style="bold red")
        table.add_column("Asset ID", style="cyan", no_wrap=True)
        table.add_column("Filename", style="green")
        table.add_column("File Size", style="yellow")
        table.add_column("Dimensions", style="blue")
        table.add_column("User Intent", style="magenta")

        for asset in assets:
            try:
                asset_details = self.api_client.get_asset_info(asset["id"])

                # Format data
                file_size = self._format_file_size(
                    asset_details.get("exifInfo", {}).get("fileSizeInByte")
                )
                exif = asset_details.get("exifInfo", {})
                dimensions = f"{exif.get('exifImageWidth', '?')}x{exif.get('exifImageHeight', '?')}"
                user_intent = self._calculate_user_intent(asset_details)

                table.add_row(
                    asset["id"][:8] + "...",
                    asset_details.get("originalFileName", "Unknown"),
                    file_size,
                    dimensions,
                    user_intent,
                )

            except Exception as e:
                table.add_row(
                    asset["id"][:8] + "...",
                    "Error fetching details",
                    "Unknown",
                    "Unknown",
                    "Unknown",
                )

        # Display the group with reason
        panel_title = (
            f"[bold red]Non-Resolvable Group {group_number}[/bold red] - {reason}"
        )
        panel = Panel(table, title=panel_title, border_style="red")
        self.console.print(panel)

        # Add photo URLs for comparison
        self.console.print("[bold cyan]📷 View images in Immich:[/bold cyan]")
        for asset in assets:
            photo_url = f"{self.api_client.config.immich_url}/photos/{asset['id']}"
            self.console.print(f"  📷: {photo_url}")

        self.console.print()

    def _get_non_duplicate_reason(self, group: Dict[str, Any]) -> str:
        """Get the reason why a group is not considered a true duplicate.

        Args:
            group: The duplicate group data.

        Returns:
            Reason string explaining why it's not a true duplicate.
        """
        assets = group.get("assets", [])
        if len(assets) != 2:
            return "Not 2 assets"

        try:
            asset_details = []
            for asset in assets:
                details = self.api_client.get_asset_info(asset["id"])
                asset_details.append(details)
        except:
            return "Cannot fetch details"

        # Use same enhanced logic as _is_true_duplicate_group
        data = []
        for details in asset_details:
            filename = details.get("originalFileName", "")
            base_name = self._get_base_filename(filename)

            data.append(
                {
                    "filename": filename,
                    "base_name": base_name,
                    "timestamp": details.get("fileCreatedAt"),
                    "capture_time": details.get("exifInfo", {}).get("dateTimeOriginal"),
                    "aspect_ratio": self._calculate_aspect_ratio(details),
                    "device_id": details.get("deviceId", ""),
                    "details": details,
                }
            )

        # Check standard criteria first
        base_names = [d["base_name"] for d in data]
        timestamps = [d["timestamp"] for d in data]
        aspect_ratios = [d["aspect_ratio"] for d in data]

        filenames_match = len(set(base_names)) == 1
        timestamps_match = len(set(timestamps)) == 1 and timestamps[0] is not None

        if aspect_ratios[0] is not None and aspect_ratios[1] is not None:
            aspect_ratios_match = abs(aspect_ratios[0] - aspect_ratios[1]) < 0.01
        else:
            aspect_ratios_match = False

        # If standard criteria match, it would be detected as duplicate
        if filenames_match and timestamps_match and aspect_ratios_match:
            return "Should be detected as duplicate"

        # Check iOS/Lightroom special case
        if self._check_ios_lightroom_duplicate_criteria(data):
            return "Should be detected as iOS/Lightroom duplicate"

        # Return specific failure reason for standard criteria
        if not filenames_match:
            # Check if this could be iOS/Lightroom case but failed other criteria
            capture_times = [d["capture_time"] for d in data]
            if len(set(capture_times)) == 1 and capture_times[0] is not None:
                # Same capture time but different filenames - check if it's iOS/Lightroom pattern
                has_ios = any(
                    self._is_ios_filename_pattern(d["filename"]) for d in data
                )
                has_lightroom = any(
                    self._is_lightroom_plugin_upload(d["device_id"]) for d in data
                )
                if has_ios and has_lightroom:
                    if not aspect_ratios_match:
                        return f"iOS/Lightroom pattern but different aspect ratios ({aspect_ratios[0]:.3f} vs {aspect_ratios[1]:.3f})"
                    return "iOS/Lightroom pattern but failed other criteria"
                elif has_ios:
                    return "Different filenames (has iOS pattern but missing Lightroom deviceId)"
                elif has_lightroom:
                    return "Different filenames (has Lightroom deviceId but missing iOS pattern)"
                else:
                    return "Different filenames (same capture time but not iOS/Lightroom pattern)"
            return "Different filenames"
        elif not timestamps_match:
            return "Different timestamps"
        elif not aspect_ratios_match:
            return f"Different aspect ratios ({aspect_ratios[0]:.3f} vs {aspect_ratios[1]:.3f})"
        else:
            return "Unknown reason"

    def resolve_duplicates(self, limit: int = 10) -> None:
        """Resolve duplicates by deleting the worse asset.

        Args:
            limit: Maximum number of duplicate groups to process.
        """
        self.console.print("[bold blue]🔧 DUPLICATE RESOLUTION MODE 🔧[/bold blue]")
        self.console.print(
            "[yellow]This will resolve duplicates by DELETING worse assets or STACKING conflicting ones.[/yellow]"
        )

        # Get true duplicates and categorize them
        try:
            duplicates = self.api_client.get_duplicates()

            # Convert all groups to pairwise combinations
            duplicate_pairs = []
            for group in duplicates:
                assets = group.get("assets", [])
                if len(assets) >= 2:
                    # Generate all pairwise combinations
                    pairs = self._generate_pairwise_combinations(assets)
                    for pair in pairs:
                        duplicate_pairs.append({"assets": pair})

            # Categorize true duplicates
            resolvable_groups = []  # Can delete worse asset
            stackable_groups = []  # Need to stack due to intent conflicts

            for pair_group in duplicate_pairs[
                : limit * 3
            ]:  # Check more pairs to find enough to process
                if self._is_true_duplicate_group(pair_group):
                    preferred_result = self._get_preferred_asset(pair_group["assets"])
                    if preferred_result:
                        resolvable_groups.append((pair_group, preferred_result))
                    else:
                        stackable_groups.append(pair_group)

                    if len(resolvable_groups) + len(stackable_groups) >= limit:
                        break

            if not resolvable_groups and not stackable_groups:
                self.console.print(
                    "[yellow]No true duplicates found in the analyzed groups.[/yellow]"
                )
                return

            self.console.print(
                f"[green]Found {len(resolvable_groups)} resolvable duplicates (will delete)[/green]"
            )
            self.console.print(
                f"[blue]Found {len(stackable_groups)} conflicting duplicates (will stack)[/blue]"
            )
            self.console.print()

            # Show resolution plan
            self.console.print("[bold cyan]Resolution Plan:[/bold cyan]")
            assets_to_delete = []
            stacks_to_create = []

            # Show deletion groups
            if resolvable_groups:
                self.console.print(
                    f"\n[bold green]🗑️  DELETION GROUPS ({len(resolvable_groups)}):[/bold green]"
                )
                for i, (group, preferred_result) in enumerate(resolvable_groups, 1):
                    assets = group.get("assets", [])
                    preferred_asset_id = preferred_result["preferred_asset_id"]
                    delete_asset_id = preferred_result["delete_asset_id"]
                    transfers = preferred_result["transfers"]

                    self.console.print(f"\n[bold]Delete Group {i}:[/bold]")

                    # Show transfer operations if any
                    if transfers:
                        transfer_descriptions = []
                        for transfer in transfers:
                            if transfer["type"] == "favorite":
                                transfer_descriptions.append("⭐ favorite")
                            elif transfer["type"] == "album":
                                transfer_descriptions.append(
                                    f"📁 {transfer['album_name']}"
                                )
                        self.console.print(
                            f"  🔄 [yellow]Will transfer: {', '.join(transfer_descriptions)}[/yellow]"
                        )

                    for asset in assets:
                        try:
                            asset_details = self.api_client.get_asset_info(asset["id"])
                            filename = asset_details.get("originalFileName", "Unknown")
                            file_size = self._format_file_size(
                                asset_details.get("exifInfo", {}).get("fileSizeInByte")
                            )
                            exif = asset_details.get("exifInfo", {})
                            dimensions = f"{exif.get('exifImageWidth', '?')}x{exif.get('exifImageHeight', '?')}"
                            user_intent = self._calculate_user_intent(asset_details)
                            photo_url = f"{self.api_client.config.immich_url}/photos/{asset['id']}"

                            if asset["id"] == preferred_asset_id:
                                self.console.print(
                                    f"  🟢 [bold green]KEEP:[/bold green] {filename}"
                                )
                                self.console.print(
                                    f"     📊 {file_size}, {dimensions}, {user_intent}"
                                )
                                self.console.print(f"     🔗 {photo_url}")
                            else:
                                assets_to_delete.append(asset["id"])
                                self.console.print(
                                    f"  🔴 [bold red]DELETE:[/bold red] {filename}"
                                )
                                self.console.print(
                                    f"     📊 {file_size}, {dimensions}, {user_intent}"
                                )
                                self.console.print(f"     🔗 {photo_url}")
                        except:
                            if asset["id"] == preferred_asset_id:
                                self.console.print(
                                    f"  🟢 [bold green]KEEP:[/bold green] ID: {asset['id'][:8]}... (Error fetching details)"
                                )
                            else:
                                assets_to_delete.append(asset["id"])
                                self.console.print(
                                    f"  🔴 [bold red]DELETE:[/bold red] ID: {asset['id'][:8]}... (Error fetching details)"
                                )

            # Show stacking groups
            if stackable_groups:
                self.console.print(
                    f"\n[bold blue]📚 STACK GROUPS ({len(stackable_groups)}):[/bold blue]"
                )
                for i, group in enumerate(stackable_groups, 1):
                    assets = group.get("assets", [])
                    asset_ids = [asset["id"] for asset in assets]
                    stacks_to_create.append(asset_ids)

                    self.console.print(f"\n[bold]Stack Group {i}:[/bold]")

                    for asset in assets:
                        try:
                            asset_details = self.api_client.get_asset_info(asset["id"])
                            filename = asset_details.get("originalFileName", "Unknown")
                            file_size = self._format_file_size(
                                asset_details.get("exifInfo", {}).get("fileSizeInByte")
                            )
                            exif = asset_details.get("exifInfo", {})
                            dimensions = f"{exif.get('exifImageWidth', '?')}x{exif.get('exifImageHeight', '?')}"
                            user_intent = self._calculate_user_intent(asset_details)
                            photo_url = f"{self.api_client.config.immich_url}/photos/{asset['id']}"

                            self.console.print(
                                f"  📷 [bold blue]STACK:[/bold blue] {filename}"
                            )
                            self.console.print(
                                f"     📊 {file_size}, {dimensions}, {user_intent}"
                            )
                            self.console.print(f"     🔗 {photo_url}")
                        except:
                            self.console.print(
                                f"  📷 [bold blue]STACK:[/bold blue] ID: {asset['id'][:8]}... (Error fetching details)"
                            )

                    # Show conflict reason
                    reason = self._get_intent_conflict_reason(group)
                    self.console.print(f"     ⚠️  [yellow]Conflict: {reason}[/yellow]")

            self.console.print()
            self.console.print(
                f"[bold red]Total assets to delete: {len(assets_to_delete)}[/bold red]"
            )
            self.console.print(
                f"[bold blue]Total stacks to create: {len(stacks_to_create)}[/bold blue]"
            )

            # Confirmation prompts
            if assets_to_delete:
                confirm = input(
                    f"Are you sure you want to DELETE {len(assets_to_delete)} assets? Type 'DELETE' to confirm: "
                )
                if confirm != "DELETE":
                    self.console.print("[yellow]Operation cancelled.[/yellow]")
                    return

            if stacks_to_create:
                confirm_stack = input(
                    f"Are you sure you want to CREATE {len(stacks_to_create)} stacks? Type 'STACK' to confirm: "
                )
                if confirm_stack != "STACK":
                    if assets_to_delete:
                        self.console.print(
                            "[yellow]Skipping stack creation (deletions will still proceed).[/yellow]"
                        )
                        stacks_to_create = []
                    else:
                        self.console.print("[yellow]Operation cancelled.[/yellow]")
                        return

            # Perform transfers first
            transfer_count = 0
            transfer_failed_count = 0

            if resolvable_groups:
                self.console.print()
                self.console.print(
                    "[bold blue]Starting transfer process...[/bold blue]"
                )

                for i, (group, preferred_result) in enumerate(resolvable_groups, 1):
                    transfers = preferred_result["transfers"]
                    if transfers:
                        self.console.print(f"Processing transfers for group {i}...")

                        for transfer in transfers:
                            if transfer["type"] == "favorite":
                                if self.api_client.update_asset_favorite(
                                    transfer["target_id"], True
                                ):
                                    transfer_count += 1
                                    self.console.print(
                                        f"  [green]✅ Transferred favorite status[/green]"
                                    )
                                else:
                                    transfer_failed_count += 1
                                    self.console.print(
                                        f"  [red]❌ Failed to transfer favorite[/red]"
                                    )

                            elif transfer["type"] == "album":
                                if self.api_client.add_asset_to_album(
                                    transfer["album_id"], [transfer["target_id"]]
                                ):
                                    transfer_count += 1
                                    self.console.print(
                                        f"  [green]✅ Added to album[/green]"
                                    )
                                else:
                                    transfer_failed_count += 1
                                    self.console.print(
                                        f"  [red]❌ Failed to add to album[/red]"
                                    )

            # Perform deletions
            deleted_count = 0
            failed_count = 0

            if assets_to_delete:
                self.console.print()
                self.console.print(
                    "[bold blue]Starting deletion process...[/bold blue]"
                )

                for i, asset_id in enumerate(assets_to_delete, 1):
                    self.console.print(
                        f"Deleting asset {i}/{len(assets_to_delete)}: {asset_id[:8]}..."
                    )

                    if self.api_client.delete_asset(asset_id):
                        deleted_count += 1
                        self.console.print(f"  [green]✅ Deleted successfully[/green]")
                    else:
                        failed_count += 1
                        self.console.print(f"  [red]❌ Failed to delete[/red]")

            # Perform stack creation
            stacked_count = 0
            stack_failed_count = 0

            if stacks_to_create:
                self.console.print()
                self.console.print(
                    "[bold blue]Starting stack creation process...[/bold blue]"
                )

                for i, asset_ids in enumerate(stacks_to_create, 1):
                    self.console.print(
                        f"Creating stack {i}/{len(stacks_to_create)} with {len(asset_ids)} assets..."
                    )

                    if self.api_client.create_stack(asset_ids):
                        stacked_count += 1
                        self.console.print(
                            f"  [green]✅ Stack created successfully[/green]"
                        )
                    else:
                        stack_failed_count += 1
                        self.console.print(f"  [red]❌ Failed to create stack[/red]")

            # Summary
            self.console.print()
            self.console.print("[bold green]Resolution Summary:[/bold green]")

            if resolvable_groups:
                total_transfers = sum(
                    len(preferred_result["transfers"])
                    for _, preferred_result in resolvable_groups
                )
                if total_transfers > 0:
                    self.console.print(f"  Successfully transferred: {transfer_count}")
                    self.console.print(f"  Failed to transfer: {transfer_failed_count}")
                    self.console.print(
                        f"  Total transfer operations: {total_transfers}"
                    )

            if assets_to_delete:
                self.console.print(f"  Successfully deleted: {deleted_count}")
                self.console.print(f"  Failed to delete: {failed_count}")
                self.console.print(f"  Total deletion targets: {len(assets_to_delete)}")

            if stacks_to_create:
                self.console.print(f"  Successfully stacked: {stacked_count}")
                self.console.print(f"  Failed to stack: {stack_failed_count}")
                self.console.print(f"  Total stack targets: {len(stacks_to_create)}")

            if failed_count > 0 or stack_failed_count > 0 or transfer_failed_count > 0:
                self.console.print(
                    "[yellow]Some operations failed. Check the error messages above.[/yellow]"
                )
            else:
                self.console.print(
                    "[green]All duplicates resolved successfully! 🎉[/green]"
                )

        except Exception as e:
            self.console.print(f"[red]Error during duplicate resolution: {e}[/red]")

    def _get_intent_conflict_reason(self, group: Dict[str, Any]) -> str:
        """Get the reason why a duplicate group has conflicting user intent.

        Args:
            group: The duplicate group data.

        Returns:
            Reason string explaining the intent conflict.
        """
        assets = group.get("assets", [])
        if len(assets) != 2:
            return "Not 2 assets"

        try:
            asset_data = []
            for asset in assets:
                asset_details = self.api_client.get_asset_info(asset["id"])

                favorites = 1 if asset_details.get("isFavorite", False) else 0
                album_list = self.api_client.get_asset_albums(asset["id"])
                album_ids = set(album["id"] for album in album_list)
                tags = len(asset_details.get("tags", []))
                file_size = asset_details.get("exifInfo", {}).get("fileSizeInByte", 0)

                asset_data.append(
                    {
                        "favorites": favorites,
                        "album_ids": album_ids,
                        "tags": tags,
                        "file_size": file_size,
                    }
                )

            # Sort by file size (larger first)
            larger, smaller = sorted(
                asset_data, key=lambda x: x["file_size"], reverse=True
            )

            conflicts = []
            if larger["favorites"] < smaller["favorites"]:
                conflicts.append("smaller is favorited")
            if larger["tags"] < smaller["tags"]:
                conflicts.append("smaller has more tags")
            if not smaller["album_ids"].issubset(larger["album_ids"]):
                conflicts.append("different albums")

            return ", ".join(conflicts) if conflicts else "unknown conflict"

        except:
            return "cannot determine conflict"
