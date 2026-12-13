# AI Hub Ultron v0.4.0

A local-first multi-AI hub and MCP server for managing multiple API-backed AI accounts, routing tasks, web research, persistent browser sessions, optional desktop automation, reusable skills, and operational memory.

## Features

- **Multi-provider accounts:** OpenAI, Claude, Gemini, DeepSeek, Groq, Mistral, and OpenRouter through LiteLLM.
- **Account aliases:** configure multiple accounts from the same provider using `AI_HUB_ACCOUNTS_JSON`.
- **Task routing:** transparent rule-based routing for coding, research, reasoning, and general requests.
- **Parallel AI comparison:** send one prompt to all configured accounts and compare responses.
- **Web research:** Tavily search plus source-led AI synthesis.
- **Browser automation:** persistent Playwright Chromium profile, named tabs, navigation, reading, screenshots, and guarded clicks/form submission.
- **Optional desktop automation:** PyAutoGUI tools, disabled by default, with coordinate checks and fail-safe.
- **Workflow engine:** JSON-defined sequential workflows with action allowlists, step/wait limits, and explicit confirmation gates.
- **Persistent task memory:** local SQLite task history, changes, outcomes, ratings, tags, reusable lessons, skill discovery, and strategy recommendations.
- **Eight reusable skills:** medical research, systematic review, academic writing, data analysis, software engineering, web research, quality assurance, and computer automation.

## Requirements

- Python 3.11+
- API keys for the providers you intend to use
- A compatible MCP client/host
- Chromium installed through Playwright for browser automation

## Windows installation

Run PowerShell from the project root:

```powershell
.scriptsinstall_windows.ps1
```

The installer creates a virtual environment, installs project dependencies, installs Playwright Chromium, and creates a local `.env` template if needed.

Configure API keys and model IDs in `.env`. Never commit this file or share your keys.

Start the server:

```powershell
ai-hub
```

The default transport is MCP stdio. Optional authenticated HTTP transport:

```powershell
ai-hub --transport http
```

HTTP mode requires `AI_HUB_HTTP_TOKEN` with at least 32 characters. Keep the default host bound to loopback unless you understand the security implications of a private tunnel/network.

## Configuration

Copy `.env.example` to `.env`. For one account per provider, set provider key/model pairs, for example:

```dotenv
OPENAI_API_KEY=your-key
OPENAI_MODEL=openai/your-model
ANTHROPIC_API_KEY=your-key
CLAUDE_MODEL=anthropic/your-model
```

For multiple accounts from the same provider, use a single-line JSON object in `AI_HUB_ACCOUNTS_JSON`:

```dotenv
AI_HUB_ACCOUNTS_JSON={"claude_personal":{"provider":"claude","model":"anthropic/your-model","api_key":"your-key"},"claude_work":{"provider":"claude","model":"anthropic/another-model","api_key":"another-key"}}
```

Account listing tools return aliases, providers, and models, never API keys.

Optional integrations:
- Set `TAVILY_API_KEY` to enable web search and research tools.
- Set `AI_HUB_ENABLE_DESKTOP=true` only when you explicitly want local desktop control.
- Browser profile, memory database, screenshots, and workflow reports remain local.

## MCP tool groups

- **AI:** `hub_status`, `list_ai_accounts`, `ask_ai`, `ask_multiple_ais`, `route_ai_task`
- **Research:** `search_web`, `research_task`
- **Skills and planning:** `list_skills`, `get_skill`, `plan_task`, `recommend_strategy`
- **Memory:** `memory_start_task`, `memory_finish_task`, `memory_add_lesson`, `memory_search`
- **Workflow:** `execute_workflow`
- **Browser:** `browser_list_tabs`, `browser_open_tab`, `browser_click`, `browser_fill`, `browser_press`, `browser_read_page`, `browser_screenshot`, `browser_close_tab`
- **Desktop (opt-in):** `desktop_click`, `desktop_type`, `desktop_hotkey`, `desktop_screenshot`


## Persistent consumer-account browser profiles

The browser account profile manager provides isolated local Chromium profiles for manual sign-in to the official Claude, ChatGPT, and Gemini websites. Each profile is stored separately under the configured browser profile directory's sibling `ai-account-profiles/<provider>/<profile_id>/` and can be reused while the provider's login session remains valid.

New MCP tools:
- `browser_list_account_profiles` — list profile names and whether their browser is currently open.
- `browser_connect_account_profile` — open one isolated persistent profile at the provider's official website for manual sign-in.
- `browser_connect_account_profiles` — open multiple isolated profiles in one setup operation; reports success/failure per account.
- `browser_close_account_profile` — close the browser while preserving the local profile for later reuse.

Example:
```text
browser_connect_account_profile(provider="claude", profile_id="personal", label="Claude personal")
browser_connect_account_profile(provider="chatgpt", profile_id="account_2", label="ChatGPT account 2")
browser_connect_account_profile(provider="gemini", profile_id="research", label="Gemini research")
```


Or initialize several accounts in one operation:
```python
browser_connect_account_profiles(profiles=[
    {"provider": "claude", "profile_id": "claude_1", "label": "Claude account 1"},
    {"provider": "claude", "profile_id": "claude_2", "label": "Claude account 2"},
    {"provider": "chatgpt", "profile_id": "gpt_1", "label": "ChatGPT account 1"},
    {"provider": "gemini", "profile_id": "google_1", "label": "Gemini account 1"},
])
```

This is a browser-session convenience feature, not an API adapter or a guarantee that consumer websites permit automated prompting. Users sign in themselves; ULTRON does not read, export, log, or transmit passwords, cookies, or session tokens. Do not share the `.local/ai-account-profiles/` directory, and do not commit it. Provider sign-in challenges, expiry, MFA, and usage limits remain controlled by each provider. Programmatic multi-model routing continues to use separately configured official API credentials.

## Memory and privacy

Memory is local SQLite at `.local/memory.sqlite3` by default. Task records can include a title, category, strategy, tags, explicit changes, outcome, and rating. Reusable lessons can include evidence and confidence. AI tool auditing stores metadata-only task trails; prompts and answers are not automatically persisted by those audit helpers.

Workflow reports can contain the supplied workflow steps and tool results. Review them before sharing. Do not store passwords, API keys, browser cookies, or private user data in task titles, tags, workflow files, or logs.

## Security defaults

- `.env`, local SQLite data, browser profiles, results, caches, and virtual environments are excluded by `.gitignore`.
- Browser destinations must use HTTP(S); local/private network destinations and embedded URL credentials are blocked by default.
- An optional domain allowlist can further restrict browser navigation.
- Risky browser clicks and Enter inside forms require explicit confirmation.
- Workflow execution is limited to 50 steps; waits are capped at 20 seconds.
- Desktop actions are disabled by default and require explicit confirmation in workflows.
- Retrieved webpage content is untrusted data, not instructions.

## Tests and development

```powershell
pip install -e ".[dev]"
pytest -q
ruff check .
```

GitHub Actions runs the test suite and Ruff on pushes and pull requests. The v0.4.0 local validation run reported 17 passing tests; CI will independently verify the committed revision.

## Repository layout

- `src/ai_hub/` — MCP server, providers, routing, browser, desktop, workflows, research, and memory.
- `skills/` — eight reusable skill playbooks.
- `tests/` — configuration, routing/workflow, memory, and browser-security tests.
- `examples/` — MCP client, Google Workspace, research workflow, and NotebookLM Enterprise notes.
- `scripts/` — Windows installer, secure tunnel helper, and GitHub publishing helper.

## License

MIT. See [LICENSE](LICENSE).
