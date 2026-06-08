"""Core agentic loop — the heart of MrAgent."""

from __future__ import annotations

import json
from typing import Any, AsyncIterator

from mragent.agent.context import ContextManager
from mragent.agent.memory import ConversationMemory
from mragent.agent.router import SmartRouter
from mragent.providers.base import BaseProvider, ToolCall, StreamChunk
from mragent.tools.base import ToolResult
from mragent.tools.registry import ToolRegistry
from mragent.tui.menus import confirm_action_prompt
from mragent.tui.output import Output
from mragent.utils.tokens import TokenUsage


class AgentLoop:
    """The core agentic loop: Perceive → Reason → Act → Observe."""

    def __init__(
        self,
        provider: BaseProvider,
        model: str,
        tool_registry: ToolRegistry,
        output: Output,
        memory: ConversationMemory | None = None,
        context: ContextManager | None = None,
        router: SmartRouter | None = None,
        max_iterations: int = 25,
        temperature: float = 0.1,
        confirm_destructive: bool = True,
    ):
        self.provider = provider
        self.model = model
        self.tools = tool_registry
        self.output = output
        self.memory = memory or ConversationMemory()
        self.context = context or ContextManager()
        self.router = router or SmartRouter()
        self.max_iterations = max_iterations
        self.temperature = temperature
        self.confirm_destructive = confirm_destructive
        self.usage = TokenUsage()

        # Set up system prompt
        system_prompt = self.context.get_system_prompt()
        self.memory.set_system_prompt(system_prompt)

    async def run(self, user_message: str) -> str:
        """Run the agentic loop for a user message.

        Returns the final assistant response text.
        """
        # Add user message to memory
        self.memory.add_message("user", user_message)

        # Assess complexity and adjust system prompt
        complexity = self.router.assess_complexity(user_message)
        extra_prompt = self.router.get_system_prompt_prefix(complexity)
        if extra_prompt:
            # Temporarily augment system prompt
            base = self.context.get_system_prompt()
            self.memory.set_system_prompt(base + extra_prompt)

        final_response = ""

        for iteration in range(self.max_iterations):
            messages = self.memory.get_messages_for_api()
            tool_schemas = self.tools.get_schemas()

            # Stream the response
            collected_content = ""
            collected_tool_calls: list[dict[str, Any]] = []
            finish_reason = ""

            self.output.agent_stream_start()

            async for chunk in self.provider.chat_stream(
                messages=messages,
                model=self.model,
                tools=tool_schemas if tool_schemas else None,
                temperature=self.temperature,
            ):
                if chunk.content:
                    collected_content += chunk.content
                    self.output.agent_stream_chunk(chunk.content)

                if chunk.tool_calls_delta:
                    collected_tool_calls = chunk.tool_calls_delta

                if chunk.finish_reason:
                    finish_reason = chunk.finish_reason

                if chunk.input_tokens or chunk.output_tokens:
                    self.usage.add(chunk.input_tokens, chunk.output_tokens)

            self.output.agent_stream_end()

            # No tool calls — we're done
            if not collected_tool_calls:
                final_response = collected_content
                self.memory.add_message("assistant", collected_content)
                break

            # Process tool calls
            # Add assistant message with tool calls to memory
            tool_calls_for_memory = []
            parsed_tool_calls: list[ToolCall] = []

            for tc_data in collected_tool_calls:
                tc_id = tc_data.get("id", f"call_{iteration}")
                tc_name = tc_data.get("name", "")
                tc_args_raw = tc_data.get("arguments", "{}")

                try:
                    tc_args = json.loads(tc_args_raw) if isinstance(tc_args_raw, str) else tc_args_raw
                except json.JSONDecodeError:
                    tc_args = {}

                parsed_tool_calls.append(ToolCall(
                    id=tc_id, name=tc_name, arguments=tc_args
                ))
                tool_calls_for_memory.append({
                    "id": tc_id,
                    "type": "function",
                    "function": {
                        "name": tc_name,
                        "arguments": json.dumps(tc_args),
                    },
                })

            self.memory.add_message(
                "assistant",
                content=collected_content if collected_content else None,
                tool_calls=tool_calls_for_memory,
            )

            # Execute each tool call
            for tc in parsed_tool_calls:
                tool = self.tools.get(tc.name)
                if not tool:
                    result = ToolResult(error=f"Unknown tool: {tc.name}", success=False)
                else:
                    # Show tool execution
                    args_summary = self._format_tool_args(tc.name, tc.arguments)
                    self.output.tool_start(tc.name, args_summary)

                    # Confirmation gate
                    if tool.requires_confirmation and self.confirm_destructive:
                        action_desc = f"{tc.name}({args_summary})"
                        answer = confirm_action_prompt(action_desc)

                        if answer == "n":
                            result = ToolResult(error="User denied this action.", success=False)
                        elif answer == "s":
                            result = ToolResult(content="Skipped by user.", success=True)
                        else:
                            result = await tool.execute(**tc.arguments)
                    else:
                        result = await tool.execute(**tc.arguments)

                    # Show result
                    if result.success:
                        display = result.content[:200] if result.content else "Done"
                        self.output.tool_result(tc.name, display, success=True)
                    else:
                        self.output.tool_result(tc.name, result.error, success=False)

                # Add tool result to memory
                self.memory.add_message(
                    "tool",
                    content=result.to_json(),
                    tool_call_id=tc.id,
                )

            # Check if we need context compaction
            if self.memory.needs_compaction():
                self.output.hint("Compacting conversation context...")
                await self.memory.compact(self.provider, self.model)

        else:
            # Max iterations reached
            final_response = collected_content
            self.output.warning(f"Reached maximum iterations ({self.max_iterations})")

        # Show token usage
        self.output.token_footer(self.usage)

        # Restore system prompt
        self.memory.set_system_prompt(self.context.get_system_prompt())

        return final_response

    def _format_tool_args(self, tool_name: str, args: dict[str, Any]) -> str:
        """Format tool arguments for display."""
        if "path" in args:
            return args["path"]
        if "command" in args:
            cmd = args["command"]
            return cmd[:80] + "..." if len(cmd) > 80 else cmd
        if "pattern" in args:
            path = args.get("path", ".")
            return f"{args['pattern']} in {path}"
        if "url" in args:
            return args["url"]
        if "query" in args:
            return args["query"]
        # Generic: show first arg
        if args:
            first_key = next(iter(args))
            first_val = str(args[first_key])
            return first_val[:60] + "..." if len(first_val) > 60 else first_val
        return ""

    def update_provider(self, provider: BaseProvider, model: str) -> None:
        """Switch to a different provider/model mid-session."""
        self.provider = provider
        self.model = model
