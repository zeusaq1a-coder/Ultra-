import pytest

from ai_hub.browser import BrowserController


def test_browser_blocks_localhost():
    controller = BrowserController()
    with pytest.raises(ValueError, match="Private"):
        controller._validate_url("http://localhost:8000")


def test_browser_blocks_non_http_scheme():
    controller = BrowserController()
    with pytest.raises(ValueError, match="http"):
        controller._validate_url("file:///C:/Windows/win.ini")


def test_browser_blocks_embedded_credentials():
    controller = BrowserController()
    with pytest.raises(ValueError, match="credentials"):
        controller._validate_url("https://user:pass@example.com")


def test_enter_in_form_requires_confirmation(monkeypatch):
    class FakeLocator:
        @property
        def first(self):
            return self

        def evaluate(self, _script):
            return True

    class FakePage:
        def locator(self, _selector):
            return FakeLocator()

    controller = BrowserController()
    monkeypatch.setattr(controller, "_page", lambda _tab: FakePage())
    result = controller.press("tab", "form input", "Enter")
    assert result["confirmation_required"] is True
