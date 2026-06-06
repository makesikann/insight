import typer
from rich.console import Console
from rich.table import Table
import os
import glob
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(__file__))
from config import DEFAULT_LANGUAGE

app = typer.Typer(help="InSight - Instagram Profiling AI CLI")
auth_app = typer.Typer(help="Authentication and session management")
app.add_typer(auth_app, name="auth")

config_app = typer.Typer(help="Manage CLI configuration")
app.add_typer(config_app, name="config")

console = Console()

@auth_app.command("status", help="Show the active logged-in Instagram session.")
def auth_status():
    from config import LAST_USERNAME_FILE, INSTAGRAM_USERNAME
    if os.path.exists(LAST_USERNAME_FILE):
        with open(LAST_USERNAME_FILE, "r") as f:
            last_user = f.read().strip()
        console.print(f"[bold green]Active Session:[/bold green] {last_user}")
    else:
        console.print(f"[bold yellow]No active session found.[/bold yellow] Default config user: {INSTAGRAM_USERNAME}")

@auth_app.command("login", help="Log in to Instagram and save the session.")
def auth_login(
    username: str = typer.Option(..., prompt="Instagram Username"),
    password: str = typer.Option(..., prompt="Instagram Password", hide_input=True)
):
    from insight import InstagramInSight
    console.print(f"[bold blue]Logging in with {username} and saving session...[/bold blue]")
    try:
        InstagramInSight(username=username, password=password)
        console.print(f"[bold green]✓ Successfully logged in and session saved: {username}[/bold green]")
    except Exception as e:
        console.print(f"[bold red]Login error:[/bold red] {str(e)}")

@config_app.command("show", help="Show current configuration settings.")
def config_show():
    from config import load_config
    conf = load_config()
    table = Table(title="InSight Configuration")
    table.add_column("Key", style="cyan")
    table.add_column("Value", style="green")
    for k, v in conf.items():
        if k in ["instagram_password", "gemini_api_keys"]:
            val = f"*** HIDDEN ({len(v)} items) ***" if isinstance(v, list) else "*** HIDDEN ***"
        else:
            val = str(v)
        table.add_row(k, val)
    console.print(table)

@config_app.command("set-language", help="Set the default output language globally.")
def config_set_lang(language: str):
    from config import update_config_key
    update_config_key("default_language", language)
    console.print(f"[bold green]✓ Default language updated to: {language}[/bold green]")

@config_app.command("add-key", help="Add a Gemini API key.")
def config_add_key(key: str):
    from config import load_config, update_config_key
    conf = load_config()
    keys = conf.get("gemini_api_keys", [])
    if key not in keys:
        keys.append(key)
        update_config_key("gemini_api_keys", keys)
        console.print(f"[bold green]✓ Added API key. Total keys: {len(keys)}[/bold green]")
    else:
        console.print("[yellow]Key already exists.[/yellow]")

@config_app.command("clear-keys", help="Clear all Gemini API keys.")
def config_clear_keys():
    from config import update_config_key
    update_config_key("gemini_api_keys", [])
    console.print("[bold green]✓ Cleared all API keys.[/bold green]")

@config_app.command("set-credentials", help="Set default Instagram credentials.")
def config_set_creds(
    username: str = typer.Option(..., prompt="Instagram Username"),
    password: str = typer.Option(..., prompt="Instagram Password", hide_input=True)
):
    from config import update_config_key
    update_config_key("instagram_username", username)
    update_config_key("instagram_password", password)
    console.print(f"[bold green]✓ Updated Instagram credentials for {username}[/bold green]")

@app.command(help="Fetch basic profile information (no AI).")
def info(username: str):
    console.print(f"[bold blue]Fetching target info: {username}...[/bold blue]")
    from tools import fetch_profile
    try:
        profile = fetch_profile(username)
        table = Table(title=f"Profile Information: {username}")
        table.add_column("Property", style="cyan", no_wrap=True)
        table.add_column("Value", style="magenta")
        table.add_row("Name", profile.get("full_name", ""))
        table.add_row("Private?", str(profile.get("is_private", False)))
        table.add_row("Verified?", str(profile.get("is_verified", False)))
        table.add_row("Media Count", str(profile.get("media_count", 0)))
        table.add_row("Followers", str(profile.get("follower_count", 0)))
        table.add_row("Following", str(profile.get("following_count", 0)))
        table.add_row("Biography", profile.get("biography", ""))
        console.print(table)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")

@app.command(help="Fetch connection statistics (followers/following).")
def connections(username: str):
    console.print(f"[bold blue]Fetching connections: {username}...[/bold blue]")
    from tools import fetch_connections
    try:
        data = fetch_connections(username)
        stats = data.get("stats", {})
        table = Table(title=f"Network Statistics: {username}")
        table.add_column("Metric", style="cyan", no_wrap=True)
        table.add_column("Value", style="green")
        table.add_row("Total Connections", str(stats.get("total", 0)))
        table.add_row("Verified (Celebrity/Brand)", str(stats.get("verified_count", 0)))
        table.add_row("Personal", str(stats.get("personal_count", 0)))
        table.add_row("Mutual", str(stats.get("mutual_count", 0)))
        console.print(table)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")

@app.command(name="detailed-info", help="Fetch comprehensive profile and connection report.")
def detailed_info(username: str):
    console.print(f"[bold blue]Fetching detailed target data: {username}...[/bold blue]")
    from tools import fetch_profile, fetch_connections
    try:
        profile = fetch_profile(username)
        data = fetch_connections(username)
        stats = data.get("stats", {})
        
        table = Table(title=f"Detailed Profile & Network Report: {username}", show_lines=True)
        table.add_column("Category", style="cyan", no_wrap=True)
        table.add_column("Property", style="magenta")
        table.add_column("Value", style="green")
        
        table.add_row("Personal Info", "Name", profile.get("full_name", ""))
        table.add_row("", "Biography", profile.get("biography", ""))
        table.add_row("", "Private Account?", str(profile.get("is_private", False)))
        table.add_row("", "Verified Account?", str(profile.get("is_verified", False)))
        
        table.add_row("Media Statistics", "Post Count", str(profile.get("media_count", 0)))
        table.add_row("", "Followers", str(profile.get("follower_count", 0)))
        table.add_row("", "Following", str(profile.get("following_count", 0)))
        
        table.add_row("Network Analysis", "Total Connections", str(stats.get("total", 0)))
        table.add_row("", "Verified Following", str(stats.get("verified_count", 0)))
        table.add_row("", "Personal Following", str(stats.get("personal_count", 0)))
        table.add_row("", "Mutual Following", str(stats.get("mutual_count", 0)))
        
        console.print(table)
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")

@app.command(help="List all past AI analysis reports.")
def history():
    from config import OUTPUT_DIR
    files = glob.glob(os.path.join(OUTPUT_DIR, "*_ai_report.txt"))
    if not files:
        console.print("[yellow]No reports have been generated yet.[/yellow]")
        return
    table = Table(title="Past Analysis Reports")
    table.add_column("Username", style="cyan")
    table.add_column("Report File", style="green")
    for f in files:
        filename = os.path.basename(f)
        username = filename.replace("_ai_report.txt", "")
        table.add_row(username, filename)
    console.print(table)

@app.command(name="cache-clear", help="Clear the local database cache.")
def cache_clear():
    from cache import clear_cache
    clear_cache()
    console.print("[bold green]Local database (cache) cleared successfully![/bold green]")

@app.command(help="Run full AI analysis on the target user.")
def analyze(
    username: str,
    language: str = typer.Option(DEFAULT_LANGUAGE, "--language", "-l", help=f"Output language for the report. Can also be set globally in config.py via DEFAULT_LANGUAGE. (Current: {DEFAULT_LANGUAGE})")
):
    console.print(f"[bold magenta]InSight AI — Starting Analysis for '{username}' (Language: {language})...[/bold magenta]")
    from agent import run_analysis
    run_analysis(username, language)

if __name__ == "__main__":
    app()
