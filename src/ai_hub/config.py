from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv()

_PROVIDER_KEYS = {
    "openai": "OPENAI_API_KEY",
    "claude": "ANTHROPIC_API_KEY",
    "gemini": "GEMINI_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "groq": "GROQ_API_KEY",
    "mistral": "MISTRAL_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
}
_PROVIDER_MODELS = {
    "openai": "OPENAI_MODEL",
    "claude": "CLAUDE_MODEL",
    "gemini": "GEMINI_MODEL",
    "deepseek": "DEEPSEEK_MODEL",
    "groq": "GROQ_MODEL",
    "mistral": "MISTRAL_MODEL",
    "openrouter": "OPENROUTER_MODEL",
}


def _csv(value: str) -> tuple[str, ...]:
    return tuple(item.strip().lower() for item in value.split(",") if item.strip())


def _bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _account_id(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9_-]", "", value).lower()
    if not normalized:
        raise ValueError("Account IDs must contain letters or numbers.")
    return normalized


@dataclass(frozen=True)
class Account:
    account_id: str
    provider: str
    model: str
    api_key: str


@dataclass(frozen=True)
class Settings:
    browser_profile: Path
    headless: bool
    enable_desktop: bool
    max_browser_tabs: int
    allowed_browser_domains: tuple[str, ...]
    allow_private_networks: bool
    results_dir: Path
    default_account: str
    route_coding: str
    route_research: str
    route_reasoning: str
    route_general: str
    max_prompt_chars: int
    request_timeout: int
    max_output_tokens: int
    tavily_api_key: str | None
    http_host: str
    http_port: int
    http_token: str | None

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            browser_profile=Path(os.getenv("AI_HUB_BROWSER_PROFILE", "./.local/browser-profile")).expanduser(),
            headless=_bool("AI_HUB_HEADLESS"),
            enable_desktop=_bool("AI_HUB_ENABLE_DESKTOP"),
            max_browser_tabs=max(1, min(int(os.getenv("AI_HUB_MAX_BROWSER_TABS", "8")), 30)),
            allowed_browser_domains=tuple(x.lstrip(".") for x in _csv(os.getenv("AI_HUB_ALLOWED_BROWSER_DOMAINS", ""))),
            allow_private_networks=_bool("AI_HUB_ALLOW_PRIVATE_NETWORKS"),
            results_dir=Path(os.getenv("AI_HUB_RESULTS_DIR", "./results")).expanduser(),
            default_account=os.getenv("AI_HUB_DEFAULT_ACCOUNT", "").strip().lower(),
            route_coding=os.getenv("AI_HUB_ROUTE_CODING", "claude").strip().lower(),
            route_research=os.getenv("AI_HUB_ROUTE_RESEARCH", "gemini").strip().lower(),
            route_reasoning=os.getenv("AI_HUB_ROUTE_REASONING", "openai").strip().lower(),
            route_general=os.getenv("AI_HUB_ROUTE_GENERAL", "openai").strip().lower(),
            max_prompt_chars=max(1000, min(int(os.getenv("AI_HUB_MAX_PROMPT_CHARS", "50000")), 200000)),
            request_timeout=max(10, min(int(os.getenv("AI_HUB_REQUEST_TIMEOUT", "120")), 600)),
            max_output_tokens=max(128, min(int(os.getenv("AI_HUB_MAX_OUTPUT_TOKENS", "4096")), 32000)),
            tavily_api_key=os.getenv("TAVILY_API_KEY") or None,
            http_host=os.getenv("AI_HUB_HTTP_HOST", "127.0.0.1").strip(),
            http_port=int(os.getenv("AI_HUB_HTTP_PORT", "8765")),
            http_token=os.getenv("AI_HUB_HTTP_TOKEN") or None,
        )

    def accounts(self) -> dict[str, Account]:
        """Load named account profiles from AI_HUB_ACCOUNTS_JSON without exposing secrets."""
        raw = os.getenv("AI_HUB_ACCOUNTS_JSON", "").strip()
        accounts: dict[str, Account] = {}
        if raw:
            try:
                parsed: Any = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError("AI_HUB_ACCOUNTS_JSON must be valid JSON.") from exc
            if not isinstance(parsed, dict):
                raise ValueError("AI_HUB_ACCOUNTS_JSON must be a JSON object.")
            for raw_id, values in parsed.items():
                if not isinstance(values, dict):
                    raise ValueError(f"Account '{raw_id}' must be a JSON object.")
                account_id = _account_id(str(raw_id))
                provider = str(values.get("provider", "")).lower().strip()
                model = str(values.get("model", "")).strip()
                api_key = str(values.get("api_key", "")).strip()
                if provider not in _PROVIDER_KEYS:
                    raise ValueError(f"Account '{account_id}' has an unsupported provider.")
                if not model or not api_key:
                    raise ValueError(f"Account '{account_id}' needs both model and api_key.")
                accounts[account_id] = Account(account_id, provider, model, api_key)

        for provider, key_name in _PROVIDER_KEYS.items():
            key = os.getenv(key_name)
            model = os.getenv(_PROVIDER_MODELS[provider])
            if key and model:
                account_id = provider
                accounts.setdefault(account_id, Account(account_id, provider, model, key))
        return accounts


settings = Settings.from_env()
