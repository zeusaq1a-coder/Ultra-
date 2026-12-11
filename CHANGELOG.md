# Changelog

## 0.4.0 — 2026-12-11

- Added eight reusable skill playbooks for medical research, systematic reviews, data analysis, software engineering, web research, quality assurance, academic writing, and computer automation.
- Added local SQLite operational memory for task status, strategies, explicit changes, outcomes, ratings, tags, and evidence-backed lessons.
- Added MCP tools to list/read skills, plan tasks, search memory, start/finish tasks, and record reusable lessons.
- Automatically records metadata-only task trails for direct AI calls and web research; workflow runs now record step outcomes. Prompt and answer content are not automatically stored.
- Added official Google Workspace MCP endpoint examples for Gmail, Drive, Docs, Sheets, Slides, Calendar, Chat, Tasks, and People API.
- Documented NotebookLM Enterprise API scope and eligibility; no unsupported consumer NotebookLM connector is claimed.
- Added memory and skill tests.

## 0.3.0 — 2026-12-11

- Preserved and hardened the original JSON workflow runner as the execute_workflow MCP tool.
- Added named account aliases and support for multiple accounts per provider.
- Added configurable rule-based AI task routing and concurrent multi-account comparison.
- Added Tavily web search and research synthesis workflow.
- Expanded supported LiteLLM provider families.
- Added optional bearer-token-protected Streamable HTTP transport.
- Added browser tab listing/closing, private-network destination blocking, risky-click confirmation, and screenshot path restrictions.
- Made desktop dependency optional and added explicit screen-bound checks.
- Added CI tests, Windows installer script, environment template, security notes, and full setup documentation.
