#!/usr/bin/env python3
"""Скриншоты ключевых страниц MLflow UI для отчёта Lab-07."""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "artifacts" / "screenshots"
BASE = "http://127.0.0.1:5000"
RUN_LOGREG = "2e7ce65eef5c454d8471b25d6b6ca26a"
RUN_RF = "a6a742a7412e44a38e3ec751c6d9e2da"


def shot(page, path: Path, wait_ms: int = 1200) -> None:
    page.wait_for_timeout(wait_ms)
    page.screenshot(path=str(path), full_page=False)
    print(f"wrote {path}")


def dismiss_overlays(page) -> None:
    # закрыть onboarding / promo modal
    for sel in (
        'button:has-text("Got it")',
        'button:has-text("Close")',
        'button:has-text("Dismiss")',
        'button[aria-label="Close"]',
        '[aria-label="Close"]',
        'button:has-text("×")',
    ):
        try:
            loc = page.locator(sel).first
            if loc.is_visible(timeout=800):
                loc.click()
                page.wait_for_timeout(400)
        except Exception:
            pass
    # Escape
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 960})

        # 1) Experiments / runs — включить колонки метрик если есть
        page.goto(f"{BASE}/#/experiments/1", wait_until="networkidle")
        page.wait_for_timeout(1500)
        dismiss_overlays(page)
        # клик Columns / показать метрики
        for label in ("Columns", "columns", "Display"):
            try:
                btn = page.get_by_role("button", name=label)
                if btn.count() and btn.first.is_visible():
                    btn.first.click()
                    page.wait_for_timeout(400)
                    for m in ("accuracy", "roc_auc", "f1", "Metrics"):
                        try:
                            page.get_by_text(m, exact=False).first.click(timeout=500)
                        except Exception:
                            pass
                    page.keyboard.press("Escape")
                    break
            except Exception:
                pass
        shot(page, OUT / "ui_01_experiments_runs.png", 800)

        # 1b) Run detail logreg — параметры и метрики
        page.goto(f"{BASE}/#/experiments/1/runs/{RUN_LOGREG}", wait_until="networkidle")
        page.wait_for_timeout(1500)
        dismiss_overlays(page)
        shot(page, OUT / "ui_01b_run_logreg.png", 800)

        # 1c) Run detail rf
        page.goto(f"{BASE}/#/experiments/1/runs/{RUN_RF}", wait_until="networkidle")
        page.wait_for_timeout(1500)
        dismiss_overlays(page)
        shot(page, OUT / "ui_01c_run_rf.png", 800)

        # 2) Model registry — закрыть modal, показать versions + alias
        page.goto(f"{BASE}/#/models/titanic-survival", wait_until="networkidle")
        page.wait_for_timeout(2000)
        dismiss_overlays(page)
        # выключить "New model registry UI" если overlay мешает, или Try it now then dismiss
        try:
            toggle = page.get_by_text("New model registry UI")
            if toggle.count():
                # клик по Closest button X near modal
                page.locator("button").filter(has_text="Learn more").locator("..").locator("button").last.click(timeout=1000)
        except Exception:
            pass
        dismiss_overlays(page)
        # клик вне модалки
        page.mouse.click(20, 120)
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)
        # если всё ещё modal — disable new UI via localStorage and reload
        if page.get_by_text("Flexible, governed deployments").count():
            page.evaluate(
                """() => {
                  localStorage.setItem('mlflow.modelRegistry.showNewModelRegistryUI', 'false');
                  localStorage.setItem('showNewModelRegistryUI', 'false');
                }"""
            )
            page.goto(f"{BASE}/#/models/titanic-survival", wait_until="networkidle")
            page.wait_for_timeout(1500)
            dismiss_overlays(page)
            page.keyboard.press("Escape")
        shot(page, OUT / "ui_02_registry_versions.png", 800)

        # 3) Compare: открыть runs через чекбоксы на experiments
        page.goto(f"{BASE}/#/experiments/1", wait_until="networkidle")
        page.wait_for_timeout(1500)
        dismiss_overlays(page)
        # отметить оба run
        checkboxes = page.locator('input[type="checkbox"]')
        n = checkboxes.count()
        clicked = 0
        for i in range(n):
            box = checkboxes.nth(i)
            try:
                if box.is_visible():
                    box.check(force=True)
                    clicked += 1
                    if clicked >= 3:  # header + 2 runs sometimes
                        break
            except Exception:
                pass
        page.wait_for_timeout(400)
        # Compare button
        compared = False
        for name in ("Compare", "Compare runs"):
            try:
                b = page.get_by_role("button", name=name)
                if b.count() and b.first.is_enabled():
                    b.first.click()
                    compared = True
                    break
            except Exception:
                pass
        if not compared:
            # прямой URL старого compare API через parallel run pages side-by-side не нужен —
            # сделаем сводный скрин через таблицу метрик API → HTML? fallback: оба run details уже есть
            # попробуем hash compare-experiments
            page.goto(
                f"{BASE}/#/compare-experiments/s?runs="
                f'["{RUN_LOGREG}","{RUN_RF}"]&experiments=["1"]',
                wait_until="networkidle",
            )
        page.wait_for_timeout(2500)
        dismiss_overlays(page)
        shot(page, OUT / "ui_03_compare_metrics.png", 800)

        browser.close()


if __name__ == "__main__":
    main()
