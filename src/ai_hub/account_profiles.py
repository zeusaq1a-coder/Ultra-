from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from playwright.sync_api import BrowserContext, sync_playwright

from . import browser
from .config import settings


_PROVIDER_URLS = {
    "claude": "https://claude.ai/",
    "chatgpt": "https://chatgpt.com/",
    "gemini": "https://gemini.google.com/",
}
_SAFE_ID = re.compile(r"^[a-zA-Z0-9_-]{1,48}$")


class AccountProfileManager:
    """Manage separate, persistent, user-authenticated browser profiles.

    This manager only opens the provider's official website for a user to sign in.
    It never reads, exports, prints, or transmits cookies, passwords, or tokens.
    """

    def __init__(self) -> None:
        self.root = (settings.browser_profile.expanduser().resolve().parent / "ai-account-profiles")
        self._playwright = None
        self._contexts: dict[str, BrowserContext] = {}

    @staticmethod
    def _validate_id(value: str, field: str) -> str:
        if not _SAFE_ID.fullmatch(value or ""):
            raise ValueError(f"{field} must be 1–48 letters, numbers, underscores, or hyphens.")
        return value.lower()

    def _profile_dir(self, provider: str, profile_id: str) -> Path:
        return self.root / provider / profile_id

    def _metadata_path(self, provider: str, profile_id: str) -> Path:
        return self._profile_dir(provider, profile_id) / "profile.json"

    def _read_metadata(self, path: Path) -> dict[str, Any]:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            return value if isinstance(value, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def list_profiles(self) -> dict:
        profiles = []
        if self.root.exists():
            for provider_dir in sorted(self.root.iterdir()):
                if not provider_dir.is_dir() or provider_dir.name not in _PROVIDER_URLS:
                    continue
                for profile_dir in sorted(provider_dir.iterdir()):
                    if not profile_dir.is_dir():
                        continue
                    metadata = self._read_metadata(profile_dir / "profile.json")
                    key = f"{provider_dir.name}:{profile_dir.name}"
                    profiles.append({
                        "provider": provider_dir.name,
                        "profile_id": profile_dir.name,
                        "label": metadata.get("label", profile_dir.name),
                        "profile_exists": True,
                        "browser_open": key in self._contexts,
                        "note": "Login state stays inside this local browser profile.",
                    })
        return {"profiles": profiles, "count": len(profiles)}

    def connect(self, provider: str, profile_id: str, label: str = "") -> dict:
        provider = (provider or "").strip().lower()
        if provider not in _PROVIDER_URLS:
            raise ValueError(f"Provider must be one of: {', '.join(_PROVIDER_URLS)}.")
        profile_id = self._validate_id(profile_id, "profile_id")
        label = (label or profile_id).strip()[:80]
        key = f"{provider}:{profile_id}"
        if key in self._contexts:
            context = self._contexts[key]
            active_page = next((page for page in context.pages if not page.is_closed()), None)
            if active_page is not None:
                active_page.goto(_PROVIDER_URLS[provider], wait_until="domcontentloaded")
                return {"provider": provider, "profile_id": profile_id,
                        "browser_open": True, "reused_existing_session": True,
                        "login_url": _PROVIDER_URLS[provider]}
            context.close()
            self._contexts.pop(key, None)
        profile_dir = self._profile_dir(provider, profile_id)
        profile_dir.mkdir(parents=True, exist_ok=True)
        metadata_path = self._metadata_path(provider, profile_id)
        metadata_path.write_text(json.dumps({
            "provider": provider, "profile_id": profile_id, "label": label,
        }, indent=2), encoding="utf-8")
        if self._playwright is None:
            self._playwright = sync_playwright().start()
        context = self._playwright.chromium.launch_persistent_context(
            str(profile_dir), headless=False
        )
        context.set_default_timeout(15000)
        context.route("**/*", browser.browser._route_guard)
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(_PROVIDER_URLS[provider], wait_until="domcontentloaded", timeout=60000)
        self._contexts[key] = context
        return {
            "provider": provider, "profile_id": profile_id, "label": label,
            "browser_open": True, "reused_existing_session": False,
            "login_url": _PROVIDER_URLS[provider],
            "next_step": "Complete sign-in manually in the opened browser window. Do not share passwords or session cookies.",
        }

    def connect_many(self, profiles: list[dict[str, str]]) -> dict:
        """Open several named provider profiles; each account remains isolated."""
        if not isinstance(profiles, list) or not profiles:
            raise ValueError("Provide at least one account profile.")
        if len(profiles) > 20:
            raise ValueError("Connect at most 20 account profiles in one request.")
        results = []
        for item in profiles:
            if not isinstance(item, dict):
                results.append({"ok": False, "error": "Each profile must be an object."})
                continue
            try:
                result = self.connect(
                    provider=item.get("provider", ""),
                    profile_id=item.get("profile_id", ""),
                    label=item.get("label", ""),
                )
                results.append({"ok": True, **result})
            except Exception as exc:
                results.append({
                    "ok": False,
                    "provider": item.get("provider", ""),
                    "profile_id": item.get("profile_id", ""),
                    "error": f"{type(exc).__name__}: {exc}",
                })
        return {"results": results, "connected": sum(bool(x.get("ok")) for x in results),
                "failed": sum(not x.get("ok") for x in results)}

    def close(self, provider: str, profile_id: str) -> dict:
        provider = (provider or "").strip().lower()
        if provider not in _PROVIDER_URLS:
            raise ValueError("Unsupported provider.")
        profile_id = self._validate_id(profile_id, "profile_id")
        key = f"{provider}:{profile_id}"
        context = self._contexts.pop(key, None)
        if context is not None:
            context.close()
        return {"provider": provider, "profile_id": profile_id,
                "browser_open": False, "profile_saved": self._profile_dir(provider, profile_id).exists()}

    def close_all(self) -> None:
        for context in list(self._contexts.values()):
            try:
                context.close()
            except Exception:
                pass
        self._contexts.clear()
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None


account_profiles = AccountProfileManager()
