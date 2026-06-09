"""CLI entry point for MrAgent — installed as 'mr' command."""

from __future__ import annotations

import asyncio
import sys

import click

from mragent import __version__


@click.group(invoke_without_command=True)
@click.option("--provider", "-p", default="", help="Provider name (ollama, openai, etc.)")
@click.option("--model", "-m", default="", help="Model ID to use")
@click.option("--version", "-v", is_flag=True, help="Show version")
@click.pass_context
def main(ctx: click.Context, provider: str, model: str, version: bool) -> None:
    """🤖 MrAgent — Your AI coding companion in the terminal.

    Run without arguments for interactive mode, or use subcommands.

    \b
    Examples:
      mr                           # Interactive mode
      mr -p ollama -m llama3.1:8b  # Use specific provider/model
      mr setup                     # Configure providers
      mr history                   # Browse chat history
    """
    if version:
        click.echo(f"MrAgent v{__version__}")
        return

    if ctx.invoked_subcommand is None:
        # Default: run interactive mode
        from mragent.app import MrAgentApp
        app = MrAgentApp()
        asyncio.run(app.run(provider=provider, model=model))


@main.command()
def setup():
    """Configure MrAgent — set up providers and API keys."""
    from mragent.app import MrAgentApp
    app = MrAgentApp()
    asyncio.run(app._interactive_setup())


@main.command()
@click.option("--project", "-p", default="", help="Filter by project path")
def history(project: str):
    """Browse and search chat history."""
    import asyncio
    from mragent.tui.output import Output
    from mragent.history.store import ChatStore
    from mragent.history.browser import HistoryBrowser

    output = Output()
    store = ChatStore()
    browser = HistoryBrowser(store, output)

    session_id = asyncio.run(browser.browse(project_path=project))
    if session_id:
        browser.view_session(session_id)

    store.close()


@main.command()
def config():
    """Show current configuration."""
    from mragent.config.settings import get_settings
    from mragent.config.defaults import PROVIDER_META
    from mragent.tui.output import Output

    settings = get_settings()
    output = Output()

    output.console.print(f"\n[heading]MrAgent v{__version__} Configuration[/]\n")
    output.console.print(f"  Config file: {settings.config_path}")
    output.console.print(f"  Data dir: {settings.app_dir}")
    output.console.print(f"  History DB: {settings.history_db_path}")
    output.console.print()

    # Provider status
    rows = []
    for name in ["ollama", "nvidia", "openrouter", "openai", "anthropic", "grok", "qwen"]:
        meta = PROVIDER_META.get(name, {})
        configured = settings.is_provider_configured(name)
        status = "✅ Ready" if configured else "❌ Not configured"
        rows.append([meta.get("display_name", name), status])

    output.table("Providers", ["Provider", "Status"], rows)

    # Current defaults
    default_provider = settings.get("general", "default_provider", default="Not set")
    default_model = settings.get("general", "default_model", default="Not set")
    output.console.print(f"\n  Default provider: {default_provider}")
    output.console.print(f"  Default model: {default_model}")


@main.command()
def cron():
    """Manage scheduled agent tasks."""
    from mragent.scheduler.cron import AgentCron
    from mragent.tui.output import Output

    output = Output()
    agent_cron = AgentCron()
    tasks = agent_cron.list_tasks()

    if not tasks:
        output.info("No scheduled tasks.")
        output.hint("Use the Python API to add tasks:")
        output.console.print('  from mragent.scheduler.cron import AgentCron')
        output.console.print('  cron = AgentCron()')
        output.console.print('  cron.add_task("*/30 * * * *", "Run tests")')
        return

    output.table(
        "Scheduled Tasks",
        ["ID", "Name", "Next Run", "Status"],
        [
            [t["id"][:8], t["name"][:40], t["next_run"],
             "⏸️ Paused" if t["paused"] else "✅ Active"]
            for t in tasks
        ],
    )


if __name__ == "__main__":
    main()
