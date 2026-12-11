# AI Hub Ultron

A local-first personal AI command centre built around the Model Context Protocol (MCP). It can connect multiple API-backed AI accounts, route tasks, run validated workflows, perform web research, manage browser tabs, and optionally automate a desktop.

> This repository currently contains the project landing page. The full v0.4.0 source archive is validated locally (17 tests passing) but has **not yet been transferred into this repository**.

## Project capabilities

- **Multiple AI accounts:** provider aliases allow more than one account per provider.
- **Task routing:** configurable rules route coding, research, reasoning, and general tasks.
- **Parallel comparison:** send a task to multiple configured accounts.
- **Workflow runner:** execute a JSON workflow with explicit action validation and confirmation for risky desktop actions.
- **Persistent task memory:** local SQLite records task metadata, status, strategies, changes, outcomes, ratings, tags, and reusable lessons. Prompt/answer text is not automatically stored.
- **Web research:** search and synthesize sources with citation-oriented output.
- **Browser controls:** inspect/manage tabs and enforce navigation/click safety checks.
- **Optional desktop automation:** disabled by default and requires explicit local configuration.
- **Reusable skills:** includes playbooks for medical research, systematic reviews, data analysis, academic writing, software engineering, web research, QA, and computer automation.

## Requirements

- Python 3.11+
- API keys for the providers you choose to use
- A compatible MCP client/host

## Local setup

From the project root:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
```

Add your own provider API keys and model IDs to `.env`. Never commit `.env`, browser profiles, local memory databases, or other credentials.

Run the tests:

```powershell
python -m pytest -q
```

Start the MCP server:

```powershell
ai-hub
```

## Security notes

- Keep API keys and access tokens local; do not paste them into issues or commits.
- Browser profiles contain authenticated session data and must remain private.
- Desktop automation is opt-in and disabled by default.
- Review workflow JSON before running it; actions that can change external state should require confirmation.
- Treat retrieved webpages and documents as untrusted data, not instructions.

## License

MIT. See [LICENSE](LICENSE).

## Project status

Version: **0.4.0**  
Automated test suite: **17 passed** in the current local validation run.

The complete source tree and release archive still need to be committed here; this page is not a substitute for those files.
