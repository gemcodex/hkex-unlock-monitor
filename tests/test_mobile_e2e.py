import os
import socket
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_mobile_390px_zero_overflow_and_interactive_flows(tmp_path: Path) -> None:
    port = _free_port()
    db_file = tmp_path / "e2e_monitor.db"
    env = {**os.environ, "MONITOR_DB_PATH": str(db_file)}

    proc = subprocess.Popen(
        [
            "uvicorn",
            "backend.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd="/home/antigravity/hkex_unlock_monitor",
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        # Wait for server ready
        base_url = f"http://127.0.0.1:{port}"
        for _ in range(40):
            try:
                import urllib.request

                with urllib.request.urlopen(f"{base_url}/api/health", timeout=1) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.25)

        console_errors: list[str] = []
        page_errors: list[str] = []

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                headless=True,
                args=["--no-sandbox"],
            )
            context = browser.new_context(
                viewport={"width": 390, "height": 844},
                accept_downloads=True,
            )
            page = context.new_page()
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text)
                if msg.type == "error"
                else None,
            )
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            page.goto(base_url, wait_until="networkidle", timeout=15000)
            page.wait_for_selector('[data-testid="stock-card-03317.HK"]', timeout=10000)
            page.wait_for_selector('[data-testid="borrow-pool-matrix"]', timeout=10000)

            # 1. Verify zero dollar signs in DOM text and zero horizontal overflow on 390px
            body_text = page.inner_text("body")
            assert chr(36) not in body_text
            assert "沽空池與借貨渠道即時雷達" in body_text
            for code in (
                "03317.HK",
                "06651.HK",
                "06600.HK",
                "06082.HK",
                "02513.HK",
                "00100.HK",
            ):
                assert code in body_text

            scroll_w = page.evaluate("document.documentElement.scrollWidth")
            assert scroll_w <= 390, f"Home mobile horizontal overflow: scrollWidth={scroll_w}"

            # 2. Test inline borrow rate update on 06651.HK flips badge
            page.fill('[data-testid="quick-borrow-input-06651"]', "18")
            page.click('[data-testid="quick-borrow-save-06651"]')
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"trigger-badge-06651.HK\"]')?.innerText.includes('可分批介入')",
                timeout=8000,
            )

            # 3. Test calendar guardrail preview on 2027-01-06
            page.click('[data-testid="toggle-guardrail-preview-btn"]')
            page.wait_for_selector('[data-testid="global-guardrail-banners"]', timeout=8000)
            banner_text = page.inner_text('[data-testid="global-guardrail-banners"]')
            assert "嚴禁解禁當日追空" in banner_text

            # 4. Open StockDrawer on 03317.HK at 390px and verify zero overflow + Carry Calculator
            page.click('[data-testid="open-drawer-03317.HK"]')
            page.wait_for_selector('[data-testid="stock-drawer"]', timeout=5000)
            drawer_overflow = page.evaluate("document.documentElement.scrollWidth")
            assert drawer_overflow <= 390, f"Drawer 03317 overflow: {drawer_overflow}"

            page.fill('[data-testid="calc-position-input"]', "10000000")
            page.fill('[data-testid="calc-borrow-input"]', "100")
            page.fill('[data-testid="calc-days-input"]', "30")
            carry_text = page.inner_text('[data-testid="calc-carry-cost-output"]')
            assert "821,917.81" in carry_text
            assert chr(36) not in page.inner_text('[data-testid="stock-drawer"]')

            page.click('[data-testid="close-drawer-btn"]')

            # 5. Click row in BorrowPoolMatrix for 02513.HK, check Put Warrants & venue edit + editable Pre-IPO round
            page.click('[data-testid="borrow-row-02513.HK"]')
            page.wait_for_selector('[data-testid="drawer-borrow-pool-section"]', timeout=5000)
            page.wait_for_selector('[data-testid="listed-puts-box"]', timeout=5000)
            assert "16133.HK" in page.inner_text('[data-testid="listed-puts-box"]')

            drawer_overflow_2 = page.evaluate("document.documentElement.scrollWidth")
            assert drawer_overflow_2 <= 390, f"Drawer 02513 overflow: {drawer_overflow_2}"

            page.click('[data-testid="edit-venue-btn-PRIME_BROKER"]')
            page.fill('[data-testid="venue-rate-input-PRIME_BROKER"]', "19.5")
            page.click('[data-testid="save-venue-btn-PRIME_BROKER"]')
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"venue-card-PRIME_BROKER\"]')?.innerText.includes('19.50%')",
                timeout=8000,
            )

            page.click('[data-testid="edit-rounds-btn"]')
            cost_inputs = page.locator('[data-testid="stock-drawer"] input[type="number"][placeholder="成本"]')
            cost_inputs.first.fill("25")
            page.click('[data-testid="save-rounds-btn"]')
            page.wait_for_function(
                "() => document.querySelector('[data-testid=\"stock-drawer\"]')?.innerText.includes('27.25 港元')",
                timeout=8000,
            )
            page.click('[data-testid="close-drawer-btn"]')
            page.wait_for_selector('[data-testid="stock-drawer"]', state="detached", timeout=5000)

            # 6. Verify Excel download succeeds
            with page.expect_download() as dl_info:
                page.click('[data-testid="export-excel-link"]')
            download = dl_info.value
            assert download.suggested_filename.endswith(".xlsx")

            browser.close()

        assert console_errors == [], f"Console errors: {console_errors}"
        assert page_errors == [], f"Uncaught page errors: {page_errors}"
    finally:
        proc.terminate()
        proc.wait(timeout=5)
