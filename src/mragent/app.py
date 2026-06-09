"""Main application — wires all components together."""

from __future__ import annotations

import asyncio
import os
import json
from pathlib import Path

from mragent import __version__
from mragent.config.settings import get_settings
from mragent.config.defaults import PROVIDER_META
from mragent.providers.registry import ProviderRegistry
from mragent.tools.registry import create_default_registry
from mragent.agent.loop import AgentLoop
from mragent.agent.context import ContextManager
from mragent.agent.memory import ConversationMemory
from mragent.agent.router import SmartRouter
from mragent.history.store import ChatStore
from mragent.history.browser import HistoryBrowser
from mragent.tui.output import Output
from mragent.tui.input_handler import InputHandler
from mragent.tui.menus import confirm_prompt
from mragent.utils.tokens import TokenUsage


class MrAgentApp:
    """Main application class — orchestrates the entire agent experience."""

    def __init__(self):
        self.settings = get_settings()
        self.output = Output()
        self.input = InputHandler()
        self.registry = ProviderRegistry()
        self.store = ChatStore()
        self.history_browser = HistoryBrowser(self.store, self.output)
        self.tool_registry = create_default_registry()

        self.session_id: str = ""
        self.agent: AgentLoop | None = None

    async def run(self, provider: str = "", model: str = "") -> None:
        """Main application loop."""
        self.output.welcome(__version__)

        # Setup provider
        if not await self._setup_provider(provider, model):
            return

        # Create session
        self.session_id = self.store.create_session(
            provider=self.registry.active_provider_name,
            model=self.registry.active_model,
            project_path=os.getcwd(),
        )

        # Initialize agent
        self._init_agent()

        # Show status
        self.output.status_bar(
            self.registry.active_display_name,
            self.registry.active_model,
        )
        self.output.hint("Type your message or /help for commands. Ctrl+D to exit.")

        # Main chat loop
        while True:
            try:
                user_input = await self.input.get_input()
                if user_input is None:
                    self.output.info("Goodbye!")
                    break
                if not user_input:
                    continue

                # Handle slash commands
                cmd, args = self.input.parse_command(user_input)
                if cmd:
                    should_continue = await self._handle_command(cmd, args)
                    if not should_continue:
                        break
                    continue

                # Auto-set session title from first message
                session = self.store.get_session(self.session_id)
                if session and not session.get("title"):
                    title = user_input[:80]
                    self.store.update_session_title(self.session_id, title)

                # Run agent
                response = await self.agent.run(user_input)

                # Save to history
                self.store.add_message(self.session_id, "user", user_input)
                if response:
                    self.store.add_message(self.session_id, "assistant", response)

                # Update usage
                usage = self.agent.usage
                self.store.update_session_usage(
                    self.session_id,
                    usage.input_tokens,
                    usage.output_tokens,
                    usage.total_cost,
                )

            except KeyboardInterrupt:
                self.output.console.print()
                self.output.info("Interrupted. Type /quit to exit or continue chatting.")
            except Exception as e:
                self.output.error(f"Error: {str(e)}")

        # Cleanup
        self.store.close()

    async def _setup_provider(self, provider: str = "", model: str = "") -> bool:
        """Set up the LLM provider and model. Returns True if successful."""
        # Try command-line args first
        if provider and model:
            if self.settings.is_provider_configured(provider):
                self.registry.set_active(provider, model)
                return True

        # Try saved defaults
        if self.registry.load_defaults():
            return True

        # Interactive setup
        return await self._interactive_setup()

    async def _interactive_setup(self) -> bool:
        """Guide user through first-time setup."""
        self.output.console.print()
        self.output.console.print("  [heading]Let's get you set up![/]")
        self.output.console.print()

        while True:
            # Select provider
            provider_name = await self.registry.select_provider_interactive()
            if provider_name is None:
                return False

            meta = PROVIDER_META.get(provider_name, {})

            # Check if API key is needed
            if meta.get("requires_api_key") and not self.settings.has_api_key(provider_name):
                self.output.console.print()
                self.output.console.print(
                    f"  [info]Get your API key at:[/] [dim]{meta.get('setup_url', '')}[/]"
                )
                env_var = meta.get("env_var", "")
                if env_var:
                    self.output.console.print(
                        f"  [dim]Or set env var: export {env_var}=your_key[/]"
                    )
                self.output.console.print()

                try:
                    api_key = input("  Enter API key: ").strip()
                except (EOFError, KeyboardInterrupt):
                    continue

                if not api_key:
                    continue

                self.registry.setup_api_key(provider_name, api_key)
                self.output.success("API key saved securely!")

            # Select model
            self.output.console.print()
            self.output.hint("Fetching available models...")

            model_id = await self.registry.select_model_interactive(provider_name)
            if model_id is None:
                continue

            self.registry.set_active(provider_name, model_id)
            self.output.success(f"Ready! Using {meta.get('display_name', provider_name)} → {model_id}")
            return True

    def _init_agent(self) -> None:
        """Initialize the agent loop with current settings."""
        provider = self.registry.active_provider
        if not provider:
            return

        context = ContextManager()
        memory = ConversationMemory(
            context_window=128000  # Will be updated from model info
        )
        router = SmartRouter()

        self.agent = AgentLoop(
            provider=provider,
            model=self.registry.active_model,
            tool_registry=self.tool_registry,
            output=self.output,
            memory=memory,
            context=context,
            router=router,
            max_iterations=self.settings.get("agent", "max_iterations", default=25),
            temperature=self.settings.get("agent", "temperature", default=0.1),
            confirm_destructive=self.settings.get("general", "confirm_destructive", default=True),
        )

    async def _handle_command(self, cmd: str, args: str) -> bool:
        """Handle a slash command. Returns True to continue, False to exit."""
        if cmd in ("/quit", "/exit"):
            self.output.info("Goodbye!")
            return False

        elif cmd == "/help":
            self._show_help()

        elif cmd == "/provider":
            await self._switch_provider()

        elif cmd == "/model":
            await self._switch_model()

        elif cmd == "/history":
            await self._browse_history()

        elif cmd == "/resume":
            await self._resume_session(args)

        elif cmd == "/cost":
            self._show_cost()

        elif cmd == "/clear":
            if self.agent:
                self.agent.memory.clear()
            self.output.success("Conversation cleared.")

        elif cmd == "/compact":
            if self.agent:
                self.output.hint("Compacting conversation...")
                await self.agent.memory.compact(
                    self.registry.active_provider,
                    self.registry.active_model,
                )
                self.output.success("Context compacted.")

        elif cmd == "/export":
            self._export_chat(args)

        elif cmd == "/keys":
            await self._manage_keys()

        elif cmd == "/cron":
            self._manage_cron()

        return True

    def _show_help(self) -> None:
        """Show available commands."""
        self.output.table(
            "Available Commands",
            ["Command", "Description"],
            [
                ["/provider", "Switch AI provider"],
                ["/model", "Switch model"],
                ["/keys", "Manage API keys (add/edit/remove)"],
                ["/history", "Browse chat history"],
                ["/resume <id>", "Resume an old chat session"],
                ["/cost", "Show token usage & cost"],
                ["/cron", "Manage scheduled tasks"],
                ["/export [path]", "Export chat as Markdown"],
                ["/compact", "Compress conversation context"],
                ["/clear", "Clear conversation"],
                ["/help", "Show this help"],
                ["/quit", "Exit MrAgent"],
            ],
        )

    async def _switch_provider(self) -> None:
        """Interactive provider switching."""
        provider_name = await self.registry.select_provider_interactive()
        if provider_name:
            model_id = await self.registry.select_model_interactive(provider_name)
            if model_id:
                self.registry.set_active(provider_name, model_id)
                self._init_agent()
                self.output.status_bar(
                    self.registry.active_display_name,
                    self.registry.active_model,
                )

    async def _switch_model(self) -> None:
        """Interactive model switching (same provider)."""
        provider_name = self.registry.active_provider_name
        if not provider_name:
            await self._switch_provider()
            return

        model_id = await self.registry.select_model_interactive(provider_name)
        if model_id:
            self.registry.set_active(provider_name, model_id)
            if self.agent:
                self.agent.update_provider(self.registry.active_provider, model_id)
            self.output.status_bar(
                self.registry.active_display_name,
                self.registry.active_model,
            )

    async def _manage_keys(self) -> None:
        """Interactive API key management — add, edit, or remove keys."""
        from mragent.tui.menus import MenuItem, arrow_select

        while True:
            providers = self.registry.get_available_providers()
            items = []

            for p in providers:
                name = p["name"]
                display = p["display_name"]

                if not p["requires_api_key"]:
                    items.append(MenuItem(
                        label=display,
                        value=name,
                        detail="No API key needed",
                        status="Local",
                        status_ok=True,
                        enabled=False,
                    ))
                    continue

                current_key = self.settings.get_api_key(name)
                if current_key:
                    # Mask the key — show only last 4 chars
                    masked = "•" * 8 + current_key[-4:]
                    items.append(MenuItem(
                        label=display,
                        value=name,
                        detail=masked,
                        status="✏️  Edit",
                        status_ok=True,
                    ))
                else:
                    items.append(MenuItem(
                        label=display,
                        value=name,
                        detail="Not configured",
                        status="➕ Add",
                        status_ok=False,
                    ))

            selected = await arrow_select(
                "API Key Management",
                items,
                hint="↑↓ Navigate  ⏎ Edit key  d Delete key  q Back",
            )

            if selected is None:
                break

            provider_name = selected
            meta = PROVIDER_META.get(provider_name, {})
            current_key = self.settings.get_api_key(provider_name)

            self.output.console.print()
            self.output.console.print(
                f"  [heading]{meta.get('display_name', provider_name)}[/]"
            )
            if current_key:
                masked = "•" * 8 + current_key[-4:]
                self.output.console.print(f"  [dim]Current key: {masked}[/]")

            setup_url = meta.get("setup_url", "")
            if setup_url:
                self.output.console.print(f"  [info]Get key at:[/] [dim]{setup_url}[/]")

            env_var = meta.get("env_var", "")
            if env_var:
                self.output.console.print(
                    f"  [dim]Or set env var: export {env_var}=your_key[/]"
                )

            self.output.console.print(
                "  [dim]Press Enter with empty input to cancel, 'delete' to remove[/]"
            )

            try:
                new_key = input("  Enter API key: ").strip()
            except (EOFError, KeyboardInterrupt):
                self.output.console.print()
                continue

            if not new_key:
                continue
            elif new_key.lower() == "delete":
                self.settings.set_api_key(provider_name, "")
                # Also clear from secrets
                if provider_name in self.settings._secrets:
                    del self.settings._secrets[provider_name]
                    self.settings._save_secrets()
                self.output.success(f"API key removed for {meta.get('display_name', provider_name)}")
            else:
                self.settings.set_api_key(provider_name, new_key)
                self.output.success(f"API key updated for {meta.get('display_name', provider_name)}")

                # Clear cached provider so it gets recreated with new key
                self.registry._providers.pop(provider_name, None)

    async def _browse_history(self) -> None:
        """Browse chat history."""
        session_id = await self.history_browser.browse()
        if session_id:
            self.history_browser.view_session(session_id)

    async def _resume_session(self, session_id: str) -> None:
        """Resume an old chat session."""
        if not session_id:
            session_id = await self.history_browser.browse()
        if not session_id:
            return

        session = self.store.get_session(session_id)
        if not session:
            self.output.error(f"Session not found: {session_id}")
            return

        messages = self.store.get_messages(session_id)
        self.session_id = session_id

        # Reload messages into memory
        if self.agent:
            self.agent.memory.clear()
            for msg in messages:
                self.agent.memory.add_message(
                    msg.get("role", "user"),
                    msg.get("content", ""),
                )

        self.output.success(f"Resumed session: {session.get('title', 'Untitled')}")
        self.output.hint(f"Loaded {len(messages)} messages")

    def _show_cost(self) -> None:
        """Show token usage and cost summary."""
        if self.agent:
            usage = self.agent.usage
            self.output.table(
                "Session Token Usage",
                ["Metric", "Value"],
                [
                    ["Input Tokens", str(usage.input_tokens)],
                    ["Output Tokens", str(usage.output_tokens)],
                    ["Total Tokens", str(usage.total_tokens)],
                    ["Estimated Cost", f"${usage.total_cost:.4f}"],
                    ["Context Usage", f"{usage.context_usage_pct:.1f}%"],
                ],
            )

    def _export_chat(self, path: str = "") -> None:
        """Export current session as Markdown."""
        if not self.session_id:
            self.output.error("No active session to export.")
            return

        markdown = self.store.export_session_markdown(self.session_id)
        if not markdown:
            self.output.error("Failed to export session.")
            return

        export_path = path or f"chat_export_{self.session_id}.md"
        try:
            Path(export_path).write_text(markdown)
            self.output.success(f"Exported to: {export_path}")
        except Exception as e:
            self.output.error(f"Export failed: {e}")

    def _manage_cron(self) -> None:
        """Manage scheduled tasks."""
        from mragent.scheduler.cron import AgentCron
        cron = AgentCron()
        tasks = cron.list_tasks()

        if not tasks:
            self.output.info("No scheduled tasks. Use the cron API to add tasks.")
            return

        self.output.table(
            "Scheduled Tasks",
            ["ID", "Name", "Next Run", "Status"],
            [
                [
                    t["id"][:8],
                    t["name"][:30],
                    t["next_run"],
                    "⏸️ Paused" if t["paused"] else "✅ Active",
                ]
                for t in tasks
            ],
        )
