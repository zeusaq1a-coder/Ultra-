from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from .config import Account, settings

try:
    from litellm import completion
except ImportError:
    completion = None


PROVIDERS = ("openai", "claude", "gemini", "deepseek", "groq", "mistral", "openrouter")


def _accounts() -> dict[str, Account]:
    return settings.accounts()


def available_accounts() -> list[dict[str, str]]:
    return [
        {"account": account.account_id, "provider": account.provider, "model": account.model}
        for account in _accounts().values()
    ]


def _resolve_account(account: str) -> Account:
    accounts = _accounts()
    account_id = account.lower().strip()
    if account_id in accounts:
        return accounts[account_id]
    provider_matches = [item for item in accounts.values() if item.provider == account_id]
    if len(provider_matches) == 1:
        return provider_matches[0]
    if not provider_matches:
        raise RuntimeError(f"No configured account for '{account}'. Add its API key and model to .env.")
    raise RuntimeError(
        f"More than one {account_id} account is configured. Use its account ID: "
        + ", ".join(item.account_id for item in provider_matches)
    )


def _validate_prompt(prompt: str) -> None:
    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")
    if len(prompt) > settings.max_prompt_chars:
        raise ValueError(f"Prompt exceeds the {settings.max_prompt_chars:,}-character limit.")


def ask(account: str, prompt: str, system: str | None = None) -> dict[str, Any]:
    _validate_prompt(prompt)
    if completion is None:
        raise RuntimeError("LiteLLM is not installed. Run: pip install -e '.[all]'")
    selected = _resolve_account(account)
    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    response = completion(
        model=selected.model, api_key=selected.api_key, messages=messages,
        timeout=settings.request_timeout, max_tokens=settings.max_output_tokens,
    )
    message = response.choices[0].message.content or ""
    if not isinstance(message, str):
        message = str(message)
    usage = getattr(response, "usage", None)
    return {
        "account": selected.account_id, "provider": selected.provider, "model": selected.model,
        "answer": message,
        "usage": {
            "prompt_tokens": getattr(usage, "prompt_tokens", None),
            "completion_tokens": getattr(usage, "completion_tokens", None),
            "total_tokens": getattr(usage, "total_tokens", None),
        } if usage else None,
    }


def ask_all(prompt: str, system: str | None = None) -> list[dict[str, Any]]:
    _validate_prompt(prompt)
    accounts = list(_accounts().values())
    if not accounts:
        raise RuntimeError("No AI accounts configured. Add at least one API key and model to .env.")
    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(5, len(accounts))) as executor:
        futures = {executor.submit(ask, item.account_id, prompt, system): item for item in accounts}
        for future in as_completed(futures):
            account = futures[future]
            try:
                results.append(future.result())
            except Exception as exc:
                results.append({
                    "account": account.account_id, "provider": account.provider,
                    "model": account.model, "error": f"{type(exc).__name__}: {exc}",
                })
    return sorted(results, key=lambda item: item["account"])


def classify_task(task: str) -> str:
    text = task.lower()
    coding = ("code", "python", "program", "debug", "bug", "github", "script", "software", "api")
    research = ("research", "search", "literature", "pubmed", "paper", "references", "latest", "sources", "compare studies")
    reasoning = ("analyze", "analysis", "reason", "strategy", "decision", "calculate", "evaluate", "critique")
    if any(word in text for word in coding):
        return "coding"
    if any(word in text for word in research):
        return "research"
    if any(word in text for word in reasoning):
        return "reasoning"
    return "general"


def route_task(task: str, provider: str = "auto", system: str | None = None) -> dict[str, Any]:
    _validate_prompt(task)
    if provider.strip().lower() != "auto":
        return ask(provider, task, system)
    accounts = _accounts()
    if not accounts:
        raise RuntimeError("No AI accounts configured. Add at least one API key and model to .env.")
    category = classify_task(task)
    preference = {
        "coding": settings.route_coding, "research": settings.route_research,
        "reasoning": settings.route_reasoning, "general": settings.route_general,
    }[category]
    default = settings.default_account
    chosen = preference if preference in accounts else ""
    if not chosen:
        chosen = next((a for a in accounts if accounts[a].provider == preference), "")
    if not chosen and default in accounts:
        chosen = default
    if not chosen:
        chosen = next(iter(accounts))
    result = ask(chosen, task, system)
    result["routing"] = {"strategy": "rule-based", "task_type": category, "selected_account": chosen}
    return result
