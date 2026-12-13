from __future__ import annotations

import json

import pytest

from ai_hub.account_profiles import AccountProfileManager


def test_profile_id_rejects_path_traversal() -> None:
    with pytest.raises(ValueError):
        AccountProfileManager._validate_id("../outside", "profile_id")


def test_profile_id_normalizes_case() -> None:
    assert AccountProfileManager._validate_id("My-Account_2", "profile_id") == "my-account_2"


def test_list_profiles_reports_metadata_without_session_data(tmp_path) -> None:
    manager = AccountProfileManager()
    manager.root = tmp_path
    profile = tmp_path / "claude" / "personal"
    profile.mkdir(parents=True)
    (profile / "profile.json").write_text(
        json.dumps({"provider": "claude", "profile_id": "personal", "label": "Personal Claude"}),
        encoding="utf-8",
    )

    result = manager.list_profiles()

    assert result["count"] == 1
    assert result["profiles"][0]["provider"] == "claude"
    assert result["profiles"][0]["label"] == "Personal Claude"
    assert "cookie" not in str(result).lower()
    assert "password" not in str(result).lower()
