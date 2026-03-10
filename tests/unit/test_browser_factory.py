from __future__ import annotations

import asyncio

import pytest

from transparency_portal.infrastructure.browser import BrowserFactory
from transparency_portal.infrastructure.config import Settings


class FakeBrowser:
    async def close(self) -> None:
        return None


class FakeChromium:
    def __init__(self) -> None:
        self.launch_calls = 0

    async def launch(self, **_: object) -> FakeBrowser:
        self.launch_calls += 1
        return FakeBrowser()


class FakePlaywright:
    def __init__(self) -> None:
        self.chromium = FakeChromium()
        self.stop_calls = 0

    async def stop(self) -> None:
        self.stop_calls += 1


class FakeAsyncPlaywrightFactory:
    def __init__(self) -> None:
        self.playwright = FakePlaywright()
        self.start_calls = 0

    async def start(self) -> FakePlaywright:
        self.start_calls += 1
        return self.playwright


@pytest.mark.asyncio
async def test_ensure_browser_does_not_deadlock_when_bootstrapping_playwright(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_factory = FakeAsyncPlaywrightFactory()
    monkeypatch.setattr(
        "transparency_portal.infrastructure.browser.async_playwright",
        lambda: fake_factory,
    )

    browser_factory = BrowserFactory(Settings())
    browser = await asyncio.wait_for(browser_factory._ensure_browser(headless=True), timeout=1)

    assert isinstance(browser, FakeBrowser)
    assert fake_factory.start_calls == 1
    assert fake_factory.playwright.chromium.launch_calls == 1

    await browser_factory.close()
    assert fake_factory.playwright.stop_calls == 1
