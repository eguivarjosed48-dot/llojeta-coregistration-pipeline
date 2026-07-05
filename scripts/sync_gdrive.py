"""
Google Drive synchronization script for Llojetta Coregistration Pipeline.

Uses rclone for reliable, resumable bidirectional sync with Google Drive.
"""
import subprocess
import sys
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from llojetta_coregistration.config import settings

app = typer.Typer(
    name="llojeta-sync",
    help="Sync data between local storage and Google Drive using rclone",
    add_completion=False,
)
console = Console()

RCLONE_REMOTE = "gdrive"
RCLONE_BASE_PATH = "Mi unidad/02_proyectos/investigacion/llojeta_glacier_analysis/llojeta_coregistration"

# Sync configurations
SYNC_CONFIGS = {
    "raw": {
        "local_rel": "raw_rasters_rel",
        "remote_subpath": "data/raw",
        "filters": ["*.tif", "*.tiff", "*.shp", "*.shx", "*.dbf", "*.prj", "*.cpg"],
        "description": "Raw DSMs/Orthos and masks",
    },
    "processed": {
        "local_rel": "processed_data_rel",
        "remote_subpath": "data/processed",
        "filters": ["*.tif", "*.tiff", "*.csv", "*.json", "*.md"],
        "description": "Coregistered DEMs and QC outputs",
    },
    "outputs": {
        "local_rel": "outputs_rel",
        "remote_subpath": "outputs",
        "filters": ["*.tif", "*.tiff", "*.png", "*.csv", "*.json", "*.md", "*.html"],
        "description": "Analysis outputs and reports",
    },
    "masks": {
        "local_rel": "stable_rock_mask_rel",
        "remote_subpath": "data/masks",
        "filters": ["*.shp", "*.shx", "*.dbf", "*.prj", "*.cpg", "*.tif", "*.tiff"],
        "description": "Stable rock and glacier masks",
    },
}


def check_rclone() -> bool:
    """Check if rclone is installed and configured."""
    try:
        result = subprocess.run(
            ["rclone", "version"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            return False

        # Check if remote exists
        result = subprocess.run(
            ["rclone", "listremotes"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return f"{RCLONE_REMOTE}:" in result.stdout

    except (subprocess.SubprocessError, FileNotFoundError):
        return False


def get_local_path(config_key: str) -> Path:
    """Get local path from settings."""
    config = SYNC_CONFIGS[config_key]
    local_rel = getattr(settings.paths, config["local_rel"])
    return Path(local_rel).resolve()


def get_remote_path(config_key: str) -> str:
    """Get remote rclone path."""
    config = SYNC_CONFIGS[config_key]
    return f"{RCLONE_REMOTE}:{RCLONE_BASE_PATH}/{config['remote_subpath']}"


def build_filter_args(config_key: str) -> list[str]:
    """Build rclone filter arguments."""
    filters = SYNC_CONFIGS[config_key]["filters"]
    args = []
    for f in filters:
        args.extend(["--include", f])
    args.extend(["--exclude", "**"])
    return args


def run_rclone(args: list[str], dry_run: bool = False) -> subprocess.CompletedProcess:
    """Run rclone command with standard options."""
    cmd = ["rclone"] + args

    if dry_run:
        cmd.append("--dry-run")

    console.print(f"[dim]$ {' '.join(cmd)}[/dim]")

    return subprocess.run(
        cmd,
        capture_output=False,  # Stream output directly
        text=True,
    )


@app.command()
def check():
    """Check rclone installation and remote configuration."""
    console.print("[bold]Checking rclone setup...[/bold]")

    if not check_rclone():
        console.print("[red]✗ rclone not installed or remote 'gdrive' not configured[/red]")
        console.print("\n[bold]To fix:[/bold]")
        console.print("  1. Install rclone: https://rclone.org/install/")
        console.print("  2. Configure Google Drive: [cyan]rclone config[/cyan]")
        console.print("     - Name: [green]gdrive[/green]")
        console.print("     - Type: [green]drive[/green]")
        console.print("     - Scope: [green]drive[/green]")
        raise typer.Exit(1)

    console.print("[green]✓ rclone installed and 'gdrive' remote configured[/green]")

    # Test connection
    console.print("\n[bold]Testing connection...[/bold]")
    result = subprocess.run(
        ["rclone", "lsd", f"{RCLONE_REMOTE}:"],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        console.print("[green]✓ Connection successful[/green]")
    else:
        console.print("[red]✗ Connection failed[/red]")
        raise typer.Exit(1)


@app.command()
def pull(
    target: str = typer.Argument(..., help="What to pull: raw, processed, outputs, masks, all"),
    dry_run: bool = typer.Option(False, "--dry-run", "-n", help="Show what would be done without copying"),
    progress: bool = typer.Option(True, "--progress/--no-progress", help="Show progress bar"),
    transfers: int = typer.Option(4, "--transfers", "-t", help="Number of parallel transfers"),
):
    """Pull data FROM Google Drive TO local storage."""
    _sync("pull", target, dry_run, progress, transfers)


@app.command()
def push(
    target: str = typer.Argument(..., help="What to push: raw, processed, outputs, masks, all"),
    dry_run: bool = typer.Option(False, "--dry-run", "-n", help="Show what would be done without copying"),
    progress: bool = typer.Option(True, "--progress/--no-progress", help="Show progress bar"),
    transfers: int = typer.Option(4, "--transfers", "-t", help="Number of parallel transfers"),
):
    """Push data FROM local storage TO Google Drive."""
    _sync("push", target, dry_run, progress, transfers)


@app.command()
def bisync(
    target: str = typer.Argument(..., help="What to bisync: raw, processed, outputs, masks, all"),
    dry_run: bool = typer.Option(False, "--dry-run", "-n", help="Show what would be done without copying"),
    progress: bool = typer.Option(True, "--progress/--no-progress", help="Show progress bar"),
    transfers: int = typer.Option(4, "--transfers", "-t", help="Number of parallel transfers"),
):
    """Bidirectional sync (bisync) - keeps both sides in sync."""
    _sync("bisync", target, dry_run, progress, transfers)


@app.command()
def list_remotes():
    """List all configured rclone remotes."""
    result = subprocess.run(
        ["rclone", "listremotes"],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        console.print("[bold]Configured remotes:[/bold]")
        for line in result.stdout.strip().split('\n'):
            if line:
                console.print(f"  • {line}")
    else:
        console.print("[red]Failed to list remotes[/red]")


@app.command()
def status(
    target: str = typer.Argument("all", help="What to check: raw, processed, outputs, masks, all"),
):
    """Show sync status (size, file count) for local and remote."""
    targets = _get_targets(target)

    table = Table(title="Sync Status")
    table.add_column("Target")
    table.add_column("Local Path")
    table.add_column("Local Size")
    table.add_column("Local Files")
    table.add_column("Remote Path")
    table.add_column("Remote Size")
    table.add_column("Remote Files")

    for t in targets:
        config = SYNC_CONFIGS[t]
        local_path = get_local_path(t)
        remote_path = get_remote_path(t)

        # Local stats
        local_size, local_files = _get_local_stats(local_path)

        # Remote stats
        remote_size, remote_files = _get_remote_stats(remote_path, config["filters"])

        table.add_row(
            config["description"],
            str(local_path),
            _format_size(local_size),
            str(local_files),
            remote_path,
            _format_size(remote_size),
            str(remote_files),
        )

    console.print(table)


def _get_targets(target: str) -> list[str]:
    if target == "all":
        return list(SYNC_CONFIGS.keys())
    if target not in SYNC_CONFIGS:
        console.print(f"[red]Unknown target: {target}[/red]")
        console.print(f"Valid targets: {', '.join(SYNC_CONFIGS.keys())}, all")
        raise typer.Exit(1)
    return [target]


def _sync(direction: str, target: str, dry_run: bool, progress: bool, transfers: int):
    """Execute sync in specified direction."""
    if not check_rclone():
        console.print("[red]rclone not configured. Run 'llojeta-sync check' first.[/red]")
        raise typer.Exit(1)

    targets = _get_targets(target)

    for t in targets:
        config = SYNC_CONFIGS[t]
        local_path = get_local_path(t)
        remote_path = get_remote_path(t)
        filters = build_filter_args(t)

        console.print(f"\n[bold]Syncing {config['description']} ({direction})...[/bold]")
        console.print(f"  Local:  {local_path}")
        console.print(f"  Remote: {remote_path}")

        # Ensure local directory exists
        local_path.mkdir(parents=True, exist_ok=True)

        if direction == "pull":
            src, dst = remote_path, str(local_path)
        elif direction == "push":
            src, dst = str(local_path), remote_path
        else:  # bisync
            src, dst = str(local_path), remote_path

        args = [direction]
        if direction == "bisync":
            args.extend(["--resync", "--create-empty-src-dirs"])
        args.extend([
            src, dst,
            "--transfers", str(transfers),
            "--checkers", "8",
            "--stats", "5s",
            "--stats-one-line",
        ])

        if progress:
            args.append("--progress")
        else:
            args.append("--no-progress")

        args.extend(filters)

        if dry_run:
            args.append("--dry-run")
            console.print("[yellow]DRY RUN - no files will be transferred[/yellow]")

        result = run_rclone(args, dry_run)

        if result.returncode == 0:
            console.print(f"[green]✓ {config['description']} sync completed[/green]")
        else:
            console.print(f"[red]✗ {config['description']} sync failed (exit code: {result.returncode})[/red]")


def _get_local_stats(path: Path) -> tuple[int, int]:
    """Get local directory size and file count."""
    total_size = 0
    file_count = 0
    for f in path.rglob("*"):
        if f.is_file():
            total_size += f.stat().st_size
            file_count += 1
    return total_size, file_count


def _get_remote_stats(remote_path: str, filters: list[str]) -> tuple[int, int]:
    """Get remote directory size and file count using rclone."""
    args = ["size", remote_path] + filters + ["--json"]
    try:
        result = subprocess.run(
            ["rclone"] + args,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode == 0:
            import json
            data = json.loads(result.stdout)
            return data.get("bytes", 0), data.get("count", 0)
    except:
        pass
    return 0, 0


def _format_size(bytes_: int) -> str:
    """Format bytes as human-readable string."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_ < 1024:
            return f"{bytes_:.1f} {unit}"
        bytes_ /= 1024
    return f"{bytes_:.1f} PB"


if __name__ == "__main__":
    app()