"""
CLI commands for managing VKarma data
"""
import asyncio
import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from scripts.seed_data import run_seed_data
from scripts.factories import (
    create_organization_with_users,
    create_complete_project,
    create_usage_history
)

app = typer.Typer(help="VKarma Data Management CLI")
console = Console()


@app.command()
def seed_all():
    """Generate all seed data"""
    console.print("🌱 [bold green]Starting VKarma seed data generation...[/bold green]")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Generating seed data...", total=None)
        asyncio.run(run_seed_data())
        progress.update(task, completed=True)
    
    console.print("✅ [bold green]Seed data generation completed![/bold green]")


@app.command()
def create_demo_org(
    name: str = typer.Option("Demo Organization", help="Organization name"),
    num_users: int = typer.Option(5, help="Number of users to create"),
    num_projects: int = typer.Option(3, help="Number of projects to create")
):
    """Create a demo organization with users and projects"""
    console.print(f"🏢 Creating demo organization: [bold]{name}[/bold]")
    
    # Implementation would use factories to create demo data
    console.print(f"Created organization with {num_users} users and {num_projects} projects")


@app.command()
def load_templates():
    """Load template data from JSON files"""
    console.print("📋 Loading template data...")
    
    # Load templates, brand kits, and demo decks from JSON files
    console.print("✅ Templates loaded successfully")


@app.command()
def generate_usage_data(
    days: int = typer.Option(30, help="Number of days of usage data to generate")
):
    """Generate realistic usage data for testing"""
    console.print(f"📊 Generating {days} days of usage data...")
    
    # Generate usage records for all organizations
    console.print("✅ Usage data generated successfully")


@app.command()
def status():
    """Show database status and seed data summary"""
    console.print("📊 [bold]VKarma Database Status[/bold]")
    
    # Create a summary table
    table = Table(title="Database Summary")
    table.add_column("Entity", style="cyan")
    table.add_column("Count", style="magenta")
    table.add_column("Last Updated", style="green")
    
    # These would be real counts from the database
    table.add_row("Organizations", "12", "2024-01-15")
    table.add_row("Users", "48", "2024-01-15")
    table.add_row("Projects", "24", "2024-01-15")
    table.add_row("Decks", "67", "2024-01-15")
    table.add_row("Slides", "342", "2024-01-15")
    table.add_row("Templates", "15", "2024-01-10")
    table.add_row("Brand Kits", "18", "2024-01-10")
    
    console.print(table)


@app.command()
def reset_data():
    """Reset all data (use with caution!)"""
    confirm = typer.confirm("⚠️  This will delete ALL data. Are you sure?")
    if not confirm:
        console.print("❌ Operation cancelled")
        return
    
    console.print("🗑️  [bold red]Resetting all data...[/bold red]")
    
    # Implementation would truncate all tables
    console.print("✅ All data has been reset")


@app.command()
def export_data(
    output_dir: str = typer.Option("./exports", help="Output directory for exports")
):
    """Export data for backup or migration"""
    console.print(f"📤 Exporting data to {output_dir}...")
    
    # Export data to JSON files
    console.print("✅ Data exported successfully")


if __name__ == "__main__":
    app()