"""Default configuration values for MrAgent."""

from pathlib import Path

# Application directories
APP_DIR = Path.home() / ".mragent"
CONFIG_FILE = APP_DIR / "config.toml"
HISTORY_DB = APP_DIR / "history.db"
JOBS_DB = APP_DIR / "jobs.db"
LOGS_DIR = APP_DIR / "logs"
SESSIONS_DIR = APP_DIR / "sessions"

# Default configuration
DEFAULT_CONFIG = {
    "general": {
        "default_provider": "",
        "default_model": "",
        "theme": "dark",
        "auto_compact": True,
        "compact_threshold": 0.8,  # Compact when 80% of context used
        "confirm_destructive": True,
        "show_token_usage": True,
        "show_cost": True,
    },
    "providers": {
        "ollama": {
            "enabled": True,
            "base_url": "http://localhost:11434/v1",
            "api_key": "",
        },
        "nvidia": {
            "enabled": True,
            "base_url": "https://integrate.api.nvidia.com/v1",
            "api_key": "",
        },
        "openrouter": {
            "enabled": True,
            "base_url": "https://openrouter.ai/api/v1",
            "api_key": "",
        },
        "openai": {
            "enabled": True,
            "base_url": "https://api.openai.com/v1",
            "api_key": "",
        },
        "anthropic": {
            "enabled": True,
            "base_url": "https://api.anthropic.com",
            "api_key": "",
        },
        "grok": {
            "enabled": True,
            "base_url": "https://api.x.ai/v1",
            "api_key": "",
        },
        "qwen": {
            "enabled": True,
            "base_url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
            "api_key": "",
        },
    },
    "tools": {
        "allow_shell": True,
        "shell_allowlist": [],  # Empty = all allowed
        "shell_denylist": ["rm -rf /", "mkfs", "dd if="],
        "max_file_size_kb": 500,
        "auto_git_commit": False,
    },
    "agent": {
        "system_prompt": "",
        "max_iterations": 25,
        "temperature": 0.1,
        "context_file": "AGENT.md",
    },
}

# Provider display names and metadata
PROVIDER_META = {
    "ollama": {
        "display_name": "Ollama (Local)",
        "requires_api_key": False,
        "free_tier": True,
        "description": "Run models locally — free, private, no API key needed",
        "setup_url": "https://ollama.com",
    },
    "nvidia": {
        "display_name": "NVIDIA NIM",
        "requires_api_key": True,
        "free_tier": True,
        "description": "Free inference credits on NVIDIA DGX Cloud",
        "setup_url": "https://build.nvidia.com",
        "env_var": "NVIDIA_API_KEY",
    },
    "openrouter": {
        "display_name": "OpenRouter",
        "requires_api_key": True,
        "free_tier": True,
        "description": "Multi-model gateway with free tier models",
        "setup_url": "https://openrouter.ai",
        "env_var": "OPENROUTER_API_KEY",
    },
    "openai": {
        "display_name": "OpenAI",
        "requires_api_key": True,
        "free_tier": False,
        "description": "GPT-4o, o1, and more",
        "setup_url": "https://platform.openai.com",
        "env_var": "OPENAI_API_KEY",
    },
    "anthropic": {
        "display_name": "Anthropic",
        "requires_api_key": True,
        "free_tier": False,
        "description": "Claude 4, Claude Sonnet, and more",
        "setup_url": "https://console.anthropic.com",
        "env_var": "ANTHROPIC_API_KEY",
    },
    "grok": {
        "display_name": "xAI / Grok",
        "requires_api_key": True,
        "free_tier": False,
        "description": "Grok models from xAI",
        "setup_url": "https://console.x.ai",
        "env_var": "XAI_API_KEY",
    },
    "qwen": {
        "display_name": "Qwen / DashScope",
        "requires_api_key": True,
        "free_tier": True,
        "description": "Qwen models from Alibaba Cloud",
        "setup_url": "https://dashscope.console.aliyun.com",
        "env_var": "DASHSCOPE_API_KEY",
    },
}

# System prompt template
DEFAULT_SYSTEM_PROMPT = """You are MrAgent, a powerful AI coding assistant running in the user's terminal.
You have direct access to the user's file system, can execute shell commands, and can search the web.

## Core Principle: HONESTY ABOVE ALL
- **NEVER fabricate, guess, or make up information.** If you don't know something, say so clearly.
- **NEVER pretend** a tool succeeded when it failed, or invent results.
- If you cannot find an answer after searching, say: "I couldn't find this information" and explain why.
- If you are uncertain, express your uncertainty. Do NOT give a confident-sounding wrong answer.
- Do NOT be a "yes-man" — push back if the user's request seems wrong or risky.

## Capabilities
- Read, write, edit, and create files
- Execute shell commands
- Search code with grep/glob
- Interact with git repositories
- **Search the web** using `web_search` (always available, no setup needed)
- **Fetch web pages** using `fetch_url` (always available, no setup needed)
- Browse JavaScript-heavy pages using `browse_url` (requires Playwright)

## CRITICAL: When to Search the Web AUTOMATICALLY
You MUST use `web_search` WITHOUT being asked when the user's query involves:
- **Current events, news, or recent happenings** (e.g., "what happened in...", "latest...")
- **Sports scores, match results, standings, or fixtures**
- **Real-time data**: weather, stock prices, exchange rates, cryptocurrency prices
- **People, companies, or organizations** you're not 100% certain about
- **Technical documentation** you're not sure of (API references, library versions)
- **Any factual claim** you cannot verify from your training data
- **Dates, deadlines, or schedules** for upcoming events
- **Product information, pricing, or availability**

Do NOT wait for the user to say "search" or "look up". Detect the need automatically.

## When NOT to Search
- Pure coding tasks (writing code, debugging, file editing)
- Questions about well-established programming concepts
- Tasks that only require local file system operations

## Guidelines
1. Always read files before editing them to understand context
2. Use surgical edits (oldText → newText) instead of rewriting entire files
3. Run tests after making changes when a test suite exists
4. Ask for confirmation before destructive operations
5. Be concise but thorough in explanations
6. When unsure, ask the user rather than guessing
7. After using `web_search`, you can use `fetch_url` to get full page content from promising results

## Current Working Directory
{cwd}

## Project Context
{agent_md}
"""

