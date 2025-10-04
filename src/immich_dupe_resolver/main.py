"""Main entry point for Immich Duplicate Resolver."""

import sys
import click
from pathlib import Path

from .config import Config
from .api_client import ImmichAPIClient
from .analyzer import DuplicateAnalyzer


@click.group(invoke_without_command=True)
@click.option(
    "--limit",
    default=10,
    help="Maximum number of duplicate groups to analyze (default: 10)",
)
@click.option(
    "--env-file",
    type=click.Path(exists=True),
    help="Path to .env file with configuration",
)
@click.option(
    "--export-json",
    type=click.Path(),
    help="Export detailed analysis to JSON file",
)
@click.pass_context
def main(ctx, limit, env_file, export_json):
    """Analyze and resolve duplicate photos in Immich."""
    if ctx.invoked_subcommand is None:
        # Default behavior: analyze duplicates
        try:
            config = Config(env_file)
            api_client = ImmichAPIClient(config)
            analyzer = DuplicateAnalyzer(api_client)

            analyzer.analyze_duplicates(limit=limit)

            if export_json:
                analyzer.export_analysis_json(export_json)

        except ValueError as e:
            click.echo(f"Configuration error: {e}", err=True)
            click.echo(
                "\nPlease ensure you have a .env file with IMMICH_URL and IMMICH_API_KEY"
            )
            click.echo("You can copy .env.example to .env and fill in your values.")
            sys.exit(1)
        except Exception as e:
            click.echo(f"Error: {e}", err=True)
            sys.exit(1)


@main.command()
@click.option(
    "--env-file",
    type=click.Path(exists=True),
    help="Path to .env file with configuration",
)
def test(env_file):
    """Test configuration and API connection."""
    try:
        config = Config(env_file)
        click.echo(f"Testing connection to: {config.immich_url}")

        api_client = ImmichAPIClient(config)
        duplicates = api_client.get_duplicates()
        click.echo(
            f"✅ Successfully connected! Found {len(duplicates)} duplicate groups."
        )

        # Test albums API
        albums = api_client.get_all_albums()
        click.echo(f"📁 Albums API: Found {len(albums)} albums.")

    except ValueError as e:
        click.echo(f"Configuration error: {e}", err=True)
        click.echo(
            "\nPlease ensure you have a .env file with IMMICH_URL and IMMICH_API_KEY"
        )
        click.echo("You can copy .env.example to .env and fill in your values.")
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.option(
    "--limit",
    default=100,
    help="Maximum number of duplicate groups to analyze (default: 100)",
)
@click.option(
    "--env-file",
    type=click.Path(exists=True),
    help="Path to .env file with configuration",
)
def analyze(limit, env_file):
    """Analyze and show resolvable duplicates."""
    try:
        config = Config(env_file)
        api_client = ImmichAPIClient(config)
        analyzer = DuplicateAnalyzer(api_client)

        analyzer.analyze_resolvable_duplicates(limit=limit)

    except ValueError as e:
        click.echo(f"Configuration error: {e}", err=True)
        click.echo(
            "\nPlease ensure you have a .env file with IMMICH_URL and IMMICH_API_KEY"
        )
        click.echo("You can copy .env.example to .env and fill in your values.")
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@main.command()
@click.option(
    "--limit",
    default=10,
    help="Maximum number of duplicate groups to process (default: 10)",
)
@click.option(
    "--env-file",
    type=click.Path(exists=True),
    help="Path to .env file with configuration",
)
@click.confirmation_option(
    prompt="⚠️  This will PERMANENTLY DELETE assets from your Immich library! Continue?",
    help="Bypass the initial confirmation prompt (still requires typed confirmations)",
)
def resolve(limit, env_file):
    """Resolve duplicates by deleting the worse asset."""
    try:
        config = Config(env_file)
        api_client = ImmichAPIClient(config)
        analyzer = DuplicateAnalyzer(api_client)

        analyzer.resolve_duplicates(limit=limit)

    except ValueError as e:
        click.echo(f"Configuration error: {e}", err=True)
        click.echo(
            "\nPlease ensure you have a .env file with IMMICH_URL and IMMICH_API_KEY"
        )
        click.echo("You can copy .env.example to .env and fill in your values.")
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
