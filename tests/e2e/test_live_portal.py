from __future__ import annotations

import os
import re

import pytest
from playwright.async_api import Browser, BrowserContext, Page, Playwright, async_playwright

from transparency_portal.automation.pages.search_page import PersonSearchPage
from transparency_portal.automation.parsers import (
    build_person_detail_url,
    parse_benefit_detail_page,
    parse_person_detail_page,
    parse_search_results_payload,
)

OVERVIEW_URL = "https://portaldatransparencia.gov.br/pessoa/visao-geral"
SEARCH_URL = (
    "https://portaldatransparencia.gov.br/pessoa-fisica/busca/lista" "?pagina=1&tamanhoPagina=10"
)
SEARCH_API_URL = "https://busca.portaldatransparencia.gov.br/busca/pessoa-fisica"
PORTAL_BASE_URL = "https://portaldatransparencia.gov.br"
LIVE_TEST_NIS = os.getenv("PORTAL_TEST_NIS")
LIVE_TEST_EXPECTED_NAME = os.getenv("PORTAL_TEST_EXPECTED_NAME")

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_PORTAL_LIVE_TESTS") != "1",
    reason="Live portal tests disabled by default.",
)


async def _build_live_browser() -> tuple[Playwright, Browser, BrowserContext, Page]:
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(
        headless=True,
        args=["--disable-blink-features=AutomationControlled"],
    )
    context = await browser.new_context(
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        ),
        locale="pt-BR",
        timezone_id="America/Sao_Paulo",
        viewport={"width": 1440, "height": 2500},
        java_script_enabled=True,
        ignore_https_errors=True,
    )
    await context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        Object.defineProperty(navigator, 'languages', {get: () => ['pt-BR', 'pt', 'en-US', 'en']});
        Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
        """)
    page = await context.new_page()
    page.set_default_timeout(30000)
    page.set_default_navigation_timeout(60000)
    return playwright, browser, context, page


async def _dismiss_cookie_banner(page: Page) -> None:
    for label in ("Rejeitar cookies opcionais", "Aceitar todos"):
        button = page.get_by_role("button", name=re.compile(label, re.IGNORECASE))
        if await button.count():
            try:
                await button.first.click(force=True, timeout=3000)
                return
            except Exception:
                continue


@pytest.mark.asyncio
async def test_live_portal_query_by_valid_nis() -> None:
    if not LIVE_TEST_NIS or not LIVE_TEST_EXPECTED_NAME:
        pytest.skip("PORTAL_TEST_NIS e PORTAL_TEST_EXPECTED_NAME sao obrigatorios para o teste live.")

    playwright, browser, context, page = await _build_live_browser()
    matcher = PersonSearchPage(page, type("SettingsStub", (), {"portal_search_api_url": SEARCH_API_URL})())  # type: ignore[arg-type]
    try:
        await page.goto(OVERVIEW_URL, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_load_state("networkidle", timeout=30000)
        await _dismiss_cookie_banner(page)
        await page.locator("a[href*='/pessoa-fisica/busca/lista'] button").first.click(
            force=True,
            timeout=30000,
        )
        await page.wait_for_load_state("networkidle", timeout=30000)
        assert SEARCH_URL in page.url
        await _dismiss_cookie_banner(page)

        if not await page.locator("#btnConsultarPF").is_visible():
            await page.get_by_role(
                "button",
                name=re.compile("REFINE A BUSCA|Refine a Busca", re.IGNORECASE),
            ).click(force=True, timeout=30000)

        await page.locator("#termo").fill(LIVE_TEST_NIS)
        async with page.expect_response(
            lambda response: matcher._is_search_results_response(response.url, LIVE_TEST_NIS),
            timeout=60000,
        ) as response_info:
            await page.locator("#btnConsultarPF").click(force=True, timeout=30000)

        payload = parse_search_results_payload(await (await response_info.value).json())
        assert payload.total_registros == 1
        assert payload.registros[0].nome == LIVE_TEST_EXPECTED_NAME

        person_url = build_person_detail_url(PORTAL_BASE_URL, payload.registros[0])
        await page.goto(person_url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_load_state("networkidle", timeout=30000)

        _, person_summary, _, benefits = parse_person_detail_page(await page.content(), page.url)
        assert person_summary["resolved_name"] == LIVE_TEST_EXPECTED_NAME
        benefit_names = {benefit.benefit_name for benefit in benefits}
        assert {"Auxílio Brasil", "Auxílio Emergencial", "Bolsa Família"} <= benefit_names

        auxilio_brasil = next(
            benefit for benefit in benefits if benefit.benefit_name == "Auxílio Brasil"
        )
        assert auxilio_brasil.url is not None
        benefit_page = await context.new_page()
        try:
            await benefit_page.goto(
                auxilio_brasil.url,
                wait_until="domcontentloaded",
                timeout=60000,
            )
            await benefit_page.wait_for_load_state("networkidle", timeout=30000)
            benefit_detail = parse_benefit_detail_page(
                await benefit_page.content(),
                auxilio_brasil.benefit_name,
                benefit_page.url,
            )
        finally:
            await benefit_page.close()
    finally:
        await context.close()
        await browser.close()
        await playwright.stop()

    assert benefit_detail.summary["Nome"] == LIVE_TEST_EXPECTED_NAME
    assert benefit_detail.summary["CPF"]
    assert benefit_detail.summary["NIS"]
    assert benefit_detail.sections
