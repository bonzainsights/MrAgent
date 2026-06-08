# MrAgent — Lightweight Terminal AI Coding Agent

> A super-lightweight, Python-based, pip-installable terminal AI agent with multi-provider support, smart agent routing, and full-spectrum development capabilities.

## Background & Motivation

The terminal AI agent space is dominated by tools like Claude Code (Node.js/npm), Aider (Python, git-centric), Hermes Agent (persistent/self-improving), Nanobot (~4K lines, modular), and OpenClaw (messaging-first). MrAgent aims to combine the best ideas from all of them into a **single, lightweight, Python-native package** that is:

- **Installable in one command**: `pip install mragent`
- **Provider-agnostic**: Supports Ollama, NVIDIA NIM, OpenRouter, OpenAI, Anthropic, xAI/Grok, Qwen/DashScope — all through a unified OpenAI-compatible interface
- **Beautiful & ergonomic**: Arrow-key navigation, Rich-powered output, streaming responses
- **Powerful**: Agentic tool loop, web browsing, cron scheduling, chat history, context engineering

---

## User Review Required

> [!IMPORTANT]
> **Project Name**: The plan uses `mragent` as the pip package name and `mr` as the CLI command. Please confirm or suggest an alternative.

> [!IMPORTANT]
> **Scope Prioritization**: This is a large project. The plan is structured in 7 phases. I recommend building Phases 1–4 first (core agent + providers + tools + TUI) as a working MVP, then iterating on Phases 5–7 (browsing, cron, smart routing). Do you want all phases built, or should we start with the MVP?

> [!WARNING]
> **Playwright Dependency**: Web browsing without a search API requires Playwright (~200MB browser download via `playwright install`). This adds weight. An alternative is to make it an optional dependency: `pip install mragent[browser]`. Please confirm this approach.

## Open Questions

1. **License**: MIT, Apache 2.0, or something else?
2. **Default provider**: When a user first runs `mr`, should we default to Ollama (local, free) or prompt them to choose?
3. **Config directory**: `~/.mragent/` (standard) or `~/.config/mragent/` (XDG-compliant)?
4. **Chat export format**: JSON, Markdown, or both?
5. **Git integration depth**: Should MrAgent auto-commit changes like Aider, or leave git to the user?

---

## Architecture Overview

```mermaid
graph TB
    subgraph "CLI Entry Point"
        CLI["mr (console_script)"]
    end

    subgraph "TUI Layer"
        PT["prompt_toolkit<br/>Interactive Input"]
        RICH["Rich<br/>Beautiful Output"]
        MENU["Arrow-Key Menus<br/>Provider/Model Selection"]
    end

    subgraph "Core Engine"
        LOOP["Agentic Loop<br/>Perceive→Reason→Act→Observe"]
        CTX["Context Manager<br/>AGENT.md + Repo Map"]
        ROUTER["Smart Router<br/>Architect/Editor Pattern"]
    end

    subgraph "Provider Layer (Unified OpenAI-Compatible)"
        OLLAMA["Ollama<br/>localhost:11434"]
        NVIDIA["NVIDIA NIM<br/>integrate.api.nvidia.com"]
        OPENROUTER["OpenRouter<br/>openrouter.ai"]
        OPENAI["OpenAI<br/>api.openai.com"]
        ANTHROPIC["Anthropic<br/>api.anthropic.com"]
        GROK["xAI/Grok<br/>api.x.ai"]
        QWEN["Qwen/DashScope<br/>dashscope.aliyuncs.com"]
    end

    subgraph "Tool System"
        FILE["File Tools<br/>read/write/edit/create"]
        SHELL["Shell Tools<br/>exec/background"]
        SEARCH["Search Tools<br/>grep/glob/find"]
        GIT["Git Tools<br/>status/diff/commit"]
        BROWSE["Browser Tools<br/>Playwright + BS4"]
    end

    subgraph "Persistence Layer"
        SQLITE["SQLite<br/>Chat History"]
        CONFIG["TOML Config<br/>~/.mragent/config.toml"]
        KEYS["Keyring/Encrypted<br/>API Keys"]
        SCHED["APScheduler<br/>Cron Jobs"]
    end

    CLI --> PT
    CLI --> MENU
    PT --> LOOP
    RICH --> CLI
    LOOP --> ROUTER
    ROUTER --> CTX
    LOOP --> FILE & SHELL & SEARCH & GIT & BROWSE
    LOOP --> OLLAMA & NVIDIA & OPENROUTER & OPENAI & ANTHROPIC & GROK & QWEN
    LOOP --> SQLITE
    CLI --> CONFIG & KEYS
    CLI --> SCHED
```

---

## Proposed Changes

### Phase 1: Project Skeleton & Packaging

#### [NEW] [pyproject.toml](file:///Users/achbj/Work/BonzaInsights/MrAgent_/pyproject.toml)

Modern Python packaging with `src/` layout. Key configuration:

```toml
[project]
name = "mragent"
version = "0.1.0"
description = "Lightweight terminal AI coding agent"
requires-python = ">=3.10"
dependencies = [
    "openai>=1.30",          # Unified API client for ALL providers
    "anthropic>=0.30",       # Native Anthropic support
    "prompt-toolkit>=3.0",   # Interactive terminal input
    "rich>=13.0",            # Beautiful terminal output
    "click>=8.0",            # CLI framework
    "pyyaml>=6.0",           # Config parsing
    "toml>=0.10",            # TOML config
    "apscheduler>=3.10",     # Cron/scheduling
    "tiktoken>=0.7",         # Token counting (OpenAI models)
    "keyring>=25.0",         # Secure API key storage
    "gitpython>=3.1",        # Git integration
    "pathspec>=0.12",        # .gitignore pattern matching
]

[project.optional-dependencies]
browser = ["playwright>=1.40", "beautifulsoup4>=4.12"]
all = ["mragent[browser]"]

[project.scripts]
mr = "mragent.cli:main"
mragent = "mragent.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

#### [NEW] Project directory structure

```
MrAgent_/
├── pyproject.toml
├── README.md
├── LICENSE
├── src/
│   └── mragent/
│       ├── __init__.py              # Version, package metadata
│       ├── cli.py                   # Click CLI entry point
│       ├── app.py                   # Main application / agentic loop
│       │
│       ├── config/
│       │   ├── __init__.py
│       │   ├── settings.py          # Config loading/saving (~/.mragent/)
│       │   └── defaults.py          # Default configuration values
│       │
│       ├── providers/
│       │   ├── __init__.py
│       │   ├── base.py              # Abstract provider interface
│       │   ├── registry.py          # Provider registry & factory
│       │   ├── ollama.py            # Ollama (local)
│       │   ├── nvidia.py            # NVIDIA NIM
│       │   ├── openrouter.py        # OpenRouter
│       │   ├── openai_provider.py   # OpenAI
│       │   ├── anthropic_provider.py # Anthropic
│       │   ├── grok.py              # xAI / Grok
│       │   └── qwen.py             # Qwen / DashScope
│       │
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── base.py              # Abstract tool interface
│       │   ├── registry.py          # Tool registry
│       │   ├── file_tools.py        # read, write, edit, create, delete
│       │   ├── shell_tools.py       # exec, background processes
│       │   ├── search_tools.py      # grep, glob, find, ripgrep
│       │   ├── git_tools.py         # status, diff, commit, log
│       │   └── browser_tools.py     # Web browsing (optional)
│       │
│       ├── tui/
│       │   ├── __init__.py
│       │   ├── input_handler.py     # prompt_toolkit input w/ history
│       │   ├── output.py            # Rich-powered output rendering
│       │   ├── menus.py             # Arrow-key selection menus
│       │   ├── spinner.py           # Loading/thinking animations
│       │   └── theme.py             # Color scheme & styling
│       │
│       ├── agent/
│       │   ├── __init__.py
│       │   ├── loop.py              # Core agentic loop
│       │   ├── context.py           # Context management (AGENT.md, repo map)
│       │   ├── router.py            # Smart routing (architect/editor)
│       │   ├── memory.py            # Conversation memory & summarization
│       │   └── planner.py           # Task planning & decomposition
│       │
│       ├── history/
│       │   ├── __init__.py
│       │   ├── store.py             # SQLite chat history store
│       │   └── browser.py           # Browse/search old chats
│       │
│       ├── scheduler/
│       │   ├── __init__.py
│       │   ├── cron.py              # APScheduler cron integration
│       │   └── tasks.py             # Predefined agent tasks
│       │
│       └── utils/
│           ├── __init__.py
│           ├── tokens.py            # Token counting & cost estimation
│           ├── markdown.py          # Markdown rendering in terminal
│           └── system_info.py       # OS/environment detection
│
└── tests/
    ├── __init__.py
    ├── test_providers.py
    ├── test_tools.py
    ├── test_history.py
    └── test_agent.py
```

---

### Phase 2: Provider System (Multi-LLM Support)

The key insight from researching NVIDIA NIM, OpenRouter, Ollama, and Grok APIs is that **all of them are OpenAI-compatible**. This means we can build a unified provider layer using the `openai` Python SDK with different `base_url` configurations.

#### [NEW] [base.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/providers/base.py) — Abstract Provider

```python
# Core interface every provider implements
class BaseProvider(ABC):
    name: str                    # "ollama", "nvidia", "openrouter", etc.
    display_name: str            # "Ollama (Local)", "NVIDIA NIM", etc.
    requires_api_key: bool       # False for Ollama
    base_url: str                # Provider-specific endpoint
    
    @abstractmethod
    async def list_models(self) -> list[ModelInfo]
    
    @abstractmethod  
    async def chat(self, messages, model, tools=None, stream=True) -> AsyncIterator
    
    @abstractmethod
    def count_tokens(self, text: str, model: str) -> int
```

#### Provider Configuration Matrix

| Provider | Base URL | API Key Env Var | OpenAI Compatible | Native SDK | Free Tier |
|:---|:---|:---|:---|:---|:---|
| **Ollama** | `http://localhost:11434/v1` | None needed | ✅ | `ollama` | ✅ (local) |
| **NVIDIA NIM** | `https://integrate.api.nvidia.com/v1` | `NVIDIA_API_KEY` | ✅ | — | ✅ (credits) |
| **OpenRouter** | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | ✅ | — | ✅ (limited) |
| **OpenAI** | `https://api.openai.com/v1` | `OPENAI_API_KEY` | ✅ (native) | `openai` | ❌ |
| **Anthropic** | `https://api.anthropic.com/v1` | `ANTHROPIC_API_KEY` | ❌ (native SDK) | `anthropic` | ❌ |
| **xAI / Grok** | `https://api.x.ai/v1` | `XAI_API_KEY` | ✅ | `xai-sdk` | ❌ |
| **Qwen** | `https://dashscope-intl.aliyuncs.com/compatible-mode/v1` | `DASHSCOPE_API_KEY` | ✅ | `dashscope` | ✅ (trial) |

#### [NEW] [registry.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/providers/registry.py) — Provider Registry

```python
# Auto-discovers available providers, manages API keys
# Provides arrow-key menu for provider selection
class ProviderRegistry:
    def get_available_providers(self) -> list[BaseProvider]    # Only shows configured ones
    def get_provider(self, name: str) -> BaseProvider
    def set_api_key(self, provider_name: str, key: str)       # Saves to keyring
    def interactive_setup(self)                                 # TUI-based onboarding
```

#### Model Listing with Token Info

Each provider's `list_models()` returns `ModelInfo` objects:

```python
@dataclass
class ModelInfo:
    id: str                    # "llama-3.1-8b-instruct"
    name: str                  # "Llama 3.1 8B Instruct"
    provider: str              # "ollama"
    context_window: int        # 128000
    max_output_tokens: int     # 4096
    input_price_per_mtok: float  # 0.0 for free
    output_price_per_mtok: float
    supports_tools: bool       # True
    supports_vision: bool      # False
```

---

### Phase 3: Terminal UI (TUI)

#### [NEW] [menus.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/tui/menus.py) — Arrow-Key Selection

Uses `prompt_toolkit` for interactive, arrow-key driven menus instead of typing numbers:

```
┌─ Select Provider ──────────────────────────┐
│                                            │
│  ▸ Ollama (Local)           ✓ Connected    │
│    NVIDIA NIM               ✓ API Key Set  │
│    OpenRouter               ✓ API Key Set  │
│    OpenAI                   ✗ No API Key   │
│    Anthropic                ✗ No API Key   │
│    xAI / Grok               ✗ No API Key   │
│    Qwen / DashScope         ✗ No API Key   │
│                                            │
│  ↑↓ Navigate  ⏎ Select  q Quit            │
└────────────────────────────────────────────┘
```

After selecting a provider, model selection appears:

```
┌─ Select Model (Ollama) ────────────────────────────────────────┐
│                                                                │
│  ▸ llama3.1:8b          CTX: 128K   OUT: 4K    Free           │
│    llama3.1:70b         CTX: 128K   OUT: 4K    Free           │
│    qwen2.5-coder:7b     CTX: 32K    OUT: 4K    Free           │
│    deepseek-coder-v2     CTX: 128K   OUT: 4K    Free           │
│    mistral:7b            CTX: 32K    OUT: 4K    Free           │
│                                                                │
│  ↑↓ Navigate  ⏎ Select  / Search  b Back                     │
└────────────────────────────────────────────────────────────────┘
```

#### [NEW] [output.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/tui/output.py) — Rich Output

```
┌─ MrAgent v0.1.0 ──────────────────────────────────────────────┐
│ Provider: Ollama | Model: llama3.1:8b | Tokens: 1.2K/128K     │
└────────────────────────────────────────────────────────────────┘

🤖 Agent: I'll help you refactor that function. Let me first read
the file to understand the current implementation.

  📄 Reading: src/utils/parser.py (lines 45-89)
  ✏️  Editing: src/utils/parser.py
     - Replaced `parse_raw()` with `parse_structured()`
     - Added type hints to all parameters
  🔧 Running: python -m pytest tests/test_parser.py
     ✅ 12/12 tests passed

The refactoring is complete. I've:
1. Renamed `parse_raw()` → `parse_structured()` for clarity
2. Added type hints throughout
3. All existing tests still pass

───────────── Tokens: IN 847 | OUT 234 | Cost: $0.00 ──────────

You ▸ _
```

#### [NEW] [input_handler.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/tui/input_handler.py) — Smart Input

- Multi-line input support (Shift+Enter for newline)
- Command history with ↑/↓ arrow keys
- Slash commands: `/provider`, `/model`, `/history`, `/cron`, `/help`, `/clear`, `/cost`
- Tab completion for file paths and slash commands
- Paste detection for large code blocks

#### Slash Commands

| Command | Description |
|:---|:---|
| `/provider` | Switch provider (arrow-key menu) |
| `/model` | Switch model (arrow-key menu) |
| `/history` | Browse/search chat history |
| `/resume <id>` | Resume an old chat session |
| `/cron` | Manage scheduled tasks |
| `/cost` | Show session token usage & cost |
| `/export` | Export current chat as Markdown |
| `/clear` | Clear conversation context |
| `/compact` | Summarize & compress context |
| `/help` | Show all commands |
| `/quit` or `Ctrl+D` | Exit |

---

### Phase 4: Agentic Tool System

#### [NEW] [base.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/tools/base.py) — Tool Interface

```python
class Tool(ABC):
    name: str                     # "read_file"
    description: str              # For LLM function calling
    parameters: dict              # JSON Schema
    requires_confirmation: bool   # True for destructive ops
    
    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult
```

#### Tool Inventory

| Category | Tool | Description | Confirmation |
|:---|:---|:---|:---|
| **File** | `read_file` | Read file contents (with line range) | No |
| **File** | `write_file` | Create new file | Yes |
| **File** | `edit_file` | Surgical oldText→newText replacement | Yes |
| **File** | `delete_file` | Delete a file | Yes |
| **File** | `list_dir` | List directory contents recursively | No |
| **Shell** | `run_command` | Execute shell command | Yes (configurable) |
| **Shell** | `run_background` | Start background process | Yes |
| **Search** | `grep` | Search file contents (regex support) | No |
| **Search** | `glob` | Find files by pattern | No |
| **Search** | `find_symbol` | Find function/class definitions | No |
| **Git** | `git_status` | Show repo status | No |
| **Git** | `git_diff` | Show file changes | No |
| **Git** | `git_commit` | Commit staged changes | Yes |
| **Git** | `git_log` | Show commit history | No |
| **Browser** | `browse_url` | Fetch & parse web page content | No |
| **Browser** | `browse_search` | DuckDuckGo HTML scraping | No |
| **Browser** | `browse_interact` | Fill forms, click buttons | Yes |

#### [NEW] [loop.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/agent/loop.py) — Agentic Loop

The core execution loop follows the **Perceive → Reason → Act → Observe** pattern:

```python
async def agentic_loop(user_message: str):
    messages = context.get_messages()
    messages.append({"role": "user", "content": user_message})
    
    while True:
        # 1. Send to LLM with tool definitions
        response = await provider.chat(messages, tools=tool_registry.get_schemas())
        
        # 2. If no tool calls, we're done — stream final response
        if not response.tool_calls:
            yield response.content
            break
        
        # 3. Execute each tool call
        for tool_call in response.tool_calls:
            tool = tool_registry.get(tool_call.name)
            
            # 4. Confirmation gate for destructive operations
            if tool.requires_confirmation:
                approved = await tui.confirm_action(tool_call)
                if not approved:
                    result = ToolResult(error="User denied this action")
                else:
                    result = await tool.execute(**tool_call.arguments)
            else:
                result = await tool.execute(**tool_call.arguments)
            
            # 5. Feed result back to LLM
            messages.append({"role": "tool", "content": result.to_json()})
        
        # 6. Loop continues — LLM sees tool results and decides next action
```

#### Permission System

Inspired by Claude Code's permission model:

```
🔧 MrAgent wants to run: rm -rf ./dist/
   This is a destructive operation.
   
   [Y] Allow once  [A] Always allow  [N] Deny  [S] Skip
```

Permissions are stored per-project in `.mragent/permissions.toml`.

---

### Phase 5: Web Browsing (Without Search API)

#### [NEW] [browser_tools.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/tools/browser_tools.py)

Uses **Playwright** (headless Chromium) + **BeautifulSoup** for real web browsing without any search API:

```python
class BrowseURLTool(Tool):
    """Fetch and parse a web page, returning clean markdown content."""
    
    async def execute(self, url: str, selector: str = None) -> ToolResult:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(url, wait_until="networkidle")
            
            if selector:
                await page.wait_for_selector(selector)
            
            html = await page.content()
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove scripts, styles, nav, footer
            for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
                tag.decompose()
            
            # Convert to clean markdown
            text = self._html_to_markdown(soup)
            return ToolResult(content=text[:8000])  # Truncate for context
```

```python
class BrowseSearchTool(Tool):
    """Search the web using DuckDuckGo HTML (no API key needed)."""
    
    async def execute(self, query: str, num_results: int = 5) -> ToolResult:
        url = f"https://html.duckduckgo.com/html/?q={quote(query)}"
        # ... parse search results using Playwright + BS4
        # Returns list of {title, url, snippet}
```

> [!NOTE]
> Playwright is an **optional dependency** (`pip install mragent[browser]`). When not installed, browser tools gracefully degrade with a message: "Install browser support: `pip install mragent[browser]`"

---

### Phase 6: Chat History & Session Management

#### [NEW] [store.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/history/store.py) — SQLite Chat Store

```sql
-- Schema
CREATE TABLE sessions (
    id TEXT PRIMARY KEY,           -- UUID
    title TEXT,                    -- Auto-generated from first message
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    provider TEXT,
    model TEXT,
    project_path TEXT,             -- Working directory
    total_input_tokens INTEGER,
    total_output_tokens INTEGER,
    total_cost REAL
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT REFERENCES sessions(id),
    role TEXT,                     -- user, assistant, tool, system
    content TEXT,
    tool_calls TEXT,               -- JSON of tool calls
    tool_result TEXT,              -- JSON of tool results
    tokens INTEGER,
    created_at TIMESTAMP
);

CREATE INDEX idx_sessions_project ON sessions(project_path);
CREATE INDEX idx_messages_session ON messages(session_id);
```

#### [NEW] [browser.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/history/browser.py) — Chat History Browser

Interactive TUI for browsing past conversations:

```
┌─ Chat History ─────────────────────────────────────────────────┐
│                                                                │
│  🔍 Search: refactor parser                                   │
│                                                                │
│  ▸ [2h ago]  Refactor the parser module          llama3.1:8b  │
│    [5h ago]  Fix authentication bug              gpt-4o       │
│    [1d ago]  Add unit tests for API client       claude-4      │
│    [2d ago]  Design database schema              llama3.1:70b  │
│    [3d ago]  Setup CI/CD pipeline                gpt-4o       │
│                                                                │
│  ↑↓ Navigate  ⏎ View  r Resume  d Delete  / Search           │
└────────────────────────────────────────────────────────────────┘
```

**Key features:**
- **Resume**: Continue an old chat with full context loaded
- **Reference**: Read old chat while in a new session (`/peek <session-id>`)
- **Search**: Full-text search across all chat messages
- **Export**: Export any session as Markdown file
- **Token tracking**: Per-session and cumulative token/cost tracking

---

### Phase 7: Smart Agent Routing & Intelligence Harness

#### [NEW] [router.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/agent/router.py) — Architect/Editor Pattern

Inspired by Aider's architect/editor mode, this routes complex tasks through a two-phase process:

```python
class SmartRouter:
    """Routes tasks to maximize agent intelligence."""
    
    async def route(self, task: str, complexity: str) -> AgentPipeline:
        if complexity == "simple":
            # Direct: single model handles everything
            return DirectPipeline(model=self.active_model)
        
        elif complexity == "complex":
            # Architect/Editor: plan first, then execute
            return ArchitectEditorPipeline(
                architect=self.get_best_reasoning_model(),
                editor=self.active_model
            )
        
        elif complexity == "multi_file":
            # Decomposer: break into subtasks, execute sequentially
            return DecomposerPipeline(
                planner=self.get_best_reasoning_model(),
                executor=self.active_model
            )
```

#### [NEW] [context.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/agent/context.py) — Context Engineering

Uses `AGENT.md` files (like Claude Code's `CLAUDE.md`) for project-specific context:

```markdown
<!-- AGENT.md in project root -->
# Project: MyApp

## Architecture
- FastAPI backend in `src/api/`
- React frontend in `frontend/`
- PostgreSQL database, SQLAlchemy ORM

## Conventions
- Use type hints everywhere
- Follow Google Python Style Guide
- Tests in `tests/` mirror `src/` structure

## Do NOT
- Never modify `alembic/versions/` directly
- Don't use `print()` for logging, use `structlog`
```

#### [NEW] [memory.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/agent/memory.py) — Context Window Management

```python
class ConversationMemory:
    """Manages context window to prevent overflow."""
    
    async def compact(self):
        """Summarize old messages to free context space."""
        old_messages = self.messages[:-KEEP_RECENT]
        summary = await self.provider.chat([
            {"role": "system", "content": "Summarize this conversation concisely..."},
            *old_messages
        ])
        self.messages = [
            {"role": "system", "content": f"Previous conversation summary:\n{summary}"},
            *self.messages[-KEEP_RECENT:]
        ]
    
    def get_token_usage(self) -> TokenUsage:
        """Returns current/max tokens for display in status bar."""
        ...
```

#### [NEW] [cron.py](file:///Users/achbj/Work/BonzaInsights/MrAgent_/src/mragent/scheduler/cron.py) — Agent Cron System

```
┌─ Scheduled Tasks ──────────────────────────────────────────────┐
│                                                                │
│  ▸ Every 30m  "Run tests and report failures"     ✅ Active    │
│    Daily 9am  "Summarize git log from yesterday"  ✅ Active    │
│    Weekly Mon "Review open PRs and summarize"     ⏸️ Paused    │
│                                                                │
│  ↑↓ Navigate  ⏎ Edit  n New  p Pause  d Delete               │
└────────────────────────────────────────────────────────────────┘
```

The cron system uses APScheduler with SQLite job store for persistence:

```python
class AgentCron:
    def __init__(self):
        self.scheduler = BackgroundScheduler(
            jobstores={'default': SQLAlchemyJobStore(url='sqlite:///~/.mragent/jobs.db')}
        )
    
    def add_task(self, schedule: str, prompt: str, project_path: str):
        """Add a recurring agent task."""
        self.scheduler.add_job(
            self._execute_agent_task,
            CronTrigger.from_crontab(schedule),
            args=[prompt, project_path],
            id=str(uuid4())
        )
    
    async def _execute_agent_task(self, prompt: str, project_path: str):
        """Run agent in headless mode, save results to log."""
        ...
```

---

### Phase 8: Easy Setup & Onboarding

#### First-Run Experience

```
$ pip install mragent
$ mr

  ╔═══════════════════════════════════════════════╗
  ║                                               ║
  ║   🤖 Welcome to MrAgent v0.1.0               ║
  ║   Your AI coding companion in the terminal    ║
  ║                                               ║
  ╚═══════════════════════════════════════════════╝

  Let's get you set up! Select your AI provider:

  ▸ Ollama (Local - Free, no API key needed)
    NVIDIA NIM (Free credits available)
    OpenRouter (Multi-model gateway)
    OpenAI
    Anthropic
    xAI / Grok
    Qwen / DashScope
    
  ↑↓ to navigate, ⏎ to select

  ─────────────────────────────────────────────────
  
  Selected: Ollama
  ✅ Ollama is running at localhost:11434
  
  Available models:
  ▸ llama3.1:8b        CTX: 128K  OUT: 4K
    qwen2.5-coder:7b   CTX: 32K   OUT: 4K
    
  ✅ Setup complete! Type your first message or /help for commands.
```

#### Quick Provider Switching (No Re-auth)

```
You ▸ /provider

  Current: Ollama → llama3.1:8b
  
  Configured providers (API keys saved):
  ▸ Ollama (Local)        ✓
    NVIDIA NIM             ✓
    OpenRouter             ✓
    
  Unconfigured:
    OpenAI                 + Add API key
    Anthropic              + Add API key
    
  ↑↓ Navigate  ⏎ Switch  a Add key  q Cancel
```

---

## Dependency Summary

### Core Dependencies (~15 packages)

| Package | Purpose | Size |
|:---|:---|:---|
| `openai` | Unified API client for 6/7 providers | ~2MB |
| `anthropic` | Native Anthropic SDK | ~2MB |
| `prompt-toolkit` | Interactive terminal input, arrow keys | ~1MB |
| `rich` | Beautiful terminal output, markdown, tables | ~1MB |
| `click` | CLI framework | ~200KB |
| `apscheduler` | Cron/task scheduling | ~300KB |
| `tiktoken` | Token counting | ~5MB |
| `keyring` | Secure credential storage | ~200KB |
| `gitpython` | Git integration | ~500KB |
| `pathspec` | .gitignore matching | ~50KB |
| `toml` | Config files | ~30KB |
| `pyyaml` | YAML parsing | ~200KB |

### Optional Dependencies

| Package | Purpose | Size | Install |
|:---|:---|:---|:---|
| `playwright` | Headless browser | ~2MB (+200MB browser) | `mragent[browser]` |
| `beautifulsoup4` | HTML parsing | ~500KB | `mragent[browser]` |

**Total core install size: ~13MB** (extremely lightweight)

---

## Development Phases & Timeline

### Phase 1: Project Skeleton (Foundation)
- [ ] Initialize project structure with `pyproject.toml`
- [ ] Set up `src/` layout with all module directories
- [ ] Implement `cli.py` with Click commands (`mr`, `mr setup`, `mr config`)
- [ ] Implement config system (`~/.mragent/config.toml`)
- [ ] Basic Rich-powered output helpers

### Phase 2: Provider System (Core)
- [ ] Implement `BaseProvider` abstract class
- [ ] Implement Ollama provider (local, no auth)
- [ ] Implement OpenAI-compatible providers (NVIDIA, OpenRouter, Grok, Qwen)
- [ ] Implement native Anthropic provider
- [ ] Implement `ProviderRegistry` with auto-detection
- [ ] API key management with `keyring`
- [ ] Token counting with `tiktoken`

### Phase 3: Terminal UI (Experience)
- [ ] Arrow-key provider selection menu
- [ ] Arrow-key model selection with token info
- [ ] Rich-powered chat interface with streaming
- [ ] Slash command system
- [ ] Status bar (provider, model, tokens, cost)
- [ ] Input history and multi-line support

### Phase 4: Tool System (Power)
- [ ] Tool base class and registry
- [ ] File tools (read, write, edit, create, delete, list)
- [ ] Shell tools (exec, background)
- [ ] Search tools (grep, glob, find)
- [ ] Git tools (status, diff, commit, log)
- [ ] Permission/confirmation system
- [ ] Agentic loop with tool calling

### Phase 5: Chat History (Persistence)
- [ ] SQLite schema and store implementation
- [ ] Session management (create, resume, list)
- [ ] Interactive history browser
- [ ] Full-text search across chats
- [ ] Token/cost tracking per session
- [ ] Markdown export

### Phase 6: Web Browsing (Extension)
- [ ] Playwright integration (optional dependency)
- [ ] `browse_url` tool — fetch & parse pages
- [ ] `browse_search` tool — DuckDuckGo HTML scraping
- [ ] `browse_interact` tool — form filling, clicking
- [ ] Content extraction & markdown conversion
- [ ] Graceful degradation when not installed

### Phase 7: Smart Routing & Cron (Intelligence)
- [ ] Architect/Editor pipeline
- [ ] Task decomposition for multi-file changes
- [ ] AGENT.md context loading
- [ ] Context window management & compaction
- [ ] APScheduler cron integration
- [ ] Headless agent execution for scheduled tasks
- [ ] Repo mapping (file/function index)

---

## Verification Plan

### Automated Tests
```bash
# Unit tests
python -m pytest tests/ -v

# Type checking
python -m mypy src/mragent/

# Linting
python -m ruff check src/

# Package build test
python -m build
pip install dist/mragent-0.1.0-py3-none-any.whl
mr --version
```

### Manual Verification
- [ ] Install from wheel: `pip install dist/*.whl`
- [ ] Run `mr` — verify first-run onboarding works
- [ ] Test with Ollama (local model)
- [ ] Test provider switching with arrow keys
- [ ] Test model selection with token info display
- [ ] Test file reading/editing tools
- [ ] Test shell command execution
- [ ] Test chat history save/resume
- [ ] Test `/provider`, `/model`, `/history` commands
- [ ] Test web browsing (with `[browser]` extra)
- [ ] Test cron task creation and execution
