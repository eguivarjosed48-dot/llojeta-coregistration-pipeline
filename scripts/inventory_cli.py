"""
Inventory CLI for Llojetta Coregistration Pipeline.
"""
import typer
from rich.console import Console
from rich.table import Table
from pathlib import Path
import pandas as pd
from llojetta_coregistration.io import build_raster_inventory, add_basic_qa, summarize_pairs
from llojetta_coregistration.config import settings

app = typer.Typer(name="llojeta-inventory", help="Raster inventory and QA tools")
console = Console()


@app.command()
def scan(
    source: Optional[Path] = typer.Argument(None, help="Source directory (default: settings.paths.raw_rasters)"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Save inventory to CSV"),
    qa: bool = typer.Option(True, "--qa/--no-qa", help="Add QA columns"),
):
    """Scan directory and build raster inventory."""
    if source is None:
        source = settings.paths.raw_rasters

    console.print(f"[bold]Scanning:[/bold] {source}")
    df = build_raster_inventory(source)

    if qa:
        df = add_basic_qa(df)

    console.print(f"\n[bold]Found {len(df)} files[/bold]")

    # Summary table
    table = Table(title="Raster Inventory")
    table.add_column("Epoch")
    table.add_column("Product")
    table.add_column("Valid", justify="center")
    table.add_column("QA OK", justify="center")
    table.add_column("Resolution (m)")
    table.add_column("CRS")

    for _, row in df.iterrows():
        table.add_row(
            str(row['epoch']) if row['epoch'] else "N/A",
            row['product_type'] or "N/A",
            "✓" if row['valid_name'] else "✗",
            "✓" if row.get('qa_ok', False) else "✗",
            f"{row['res_x']:.4f}" if row['res_x'] else "N/A",
            row['crs'] or "N/A",
        )

    console.print(table)

    # Pair summary
    pairs = summarize_pairs(df)
    console.print("\n[bold]Pair Completeness:[/bold]")
    pair_table = Table()
    pair_table.add_column("Epoch")
    pair_table.add_column("DSM", justify="center")
    pair_table.add_column("Ortho", justify="center")
    pair_table.add_column("Complete", justify="center")

    for _, row in pairs.iterrows():
        pair_table.add_row(
            row['epoch'],
            "✓" if row['has_dsm'] else "✗",
            "✓" if row['has_ortho'] else "✗",
            "✓" if row['pair_complete'] else "✗",
        )
    console.print(pair_table)

    if output:
        df.to_csv(output, index=False)
        console.print(f"\n[green]Saved to {output}[/green]")


@app.command()
def validate(
    source: Optional[Path] = typer.Argument(None, help="Source directory"),
    strict: bool = typer.Option(False, "--strict", help="Exit with error if any QA fails"),
):
    """Validate raster inventory - check all files pass QA."""
    if source is None:
        source = settings.paths.raw_rasters

    df = build_raster_inventory(source)
    df = add_basic_qa(df)

    failed = df[~df['qa_ok']]
    if len(failed) > 0:
        console.print(f"[red]✗ {len(failed)} files failed QA[/red]")
        for _, row in failed.iterrows():
            console.print(f"  - {row['filename']}: {row['error'] or 'unknown error'}")
        if strict:
            raise typer.Exit(1)
    else:
        console.print("[green]✓ All files passed QA[/green]")


if __name__ == "__main__":
    app()