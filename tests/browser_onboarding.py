"""Opt-in Chromium regression: run from repo root with python tests/browser_onboarding.py.
Install the project's backend requirements and playwright; install Playwright Chromium
or set ANTIVE_CHROMIUM to the path of a local Chromium executable. No live services.
"""
from contextlib import contextmanager
import os
from pathlib import Path
from socket import socket
import sys
from threading import Thread
from time import monotonic, sleep
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright
import uvicorn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@contextmanager
def serve(app):
    """Each fixture gets its own loopback endpoint and ephemeral in-memory store."""
    with socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", lifespan="off"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = monotonic() + 10
            while not server.started:
                assert thread.is_alive() and monotonic() < deadline, "Fixture failed to start"
                sleep(0.02)
            yield "http://127.0.0.1:" + str(sock.getsockname()[1])
        finally:
            server.should_exit = True
            thread.join(10)


def set_up(page, origin, name="Ani", income="700000", balance="500000", limit="300000", payday="2027-01-04", every="weekly"):
    """Login page, then the budget form, as someone without an account."""
    page.goto(origin)
    page.locator("#guest").click()
    page.locator("#nickname").fill(name)
    page.locator(f'label[for="every-{every}"]').click()
    for field, value in (("#income", income), ("#payday", payday), ("#balance", balance), ("#limit", limit)):
        page.locator(field).fill(value)
    page.locator("#finish").click()
    page.wait_for_url("**/beranda.html")


def main():
    from app import app
    executable = os.getenv("ANTIVE_CHROMIUM")
    with sync_playwright() as playwright, serve(app) as origin:
        browser = playwright.chromium.launch(**({"executable_path": executable} if executable else {}))
        context = browser.new_context(service_workers="block", timezone_id="Asia/Jakarta", viewport={"width": 390, "height": 844})
        context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
        page = context.new_page()
        errors, writes = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: writes.append((urlsplit(request.url).path, request.post_data or "")) if request.method == "POST" else None)
        page.clock.install(time="2026-12-29T09:00:00+07:00")
        budget = lambda: page.evaluate("async () => { const p = await Antive.api.profile(); return [p.budget.balance, p.budget.room, p.settings.obligations.length, p.budget.due_before_income.length] }")

        page.goto(origin + "/beranda.html")
        page.wait_for_url("**/onboarding.html")
        expect(page.locator("#google")).to_be_disabled()
        page.locator("#guest").click()
        page.locator("#finish").click()
        expect(page.locator("#setup-error")).to_contain_text("pemasukan")
        print("PASS login page first, empty form explained")

        set_up(page, origin)
        expect(page.locator("#page")).to_contain_text("Halo, Ani")
        assert budget() == [500_000, 300_000, 0, 0], budget()
        page.go_back()
        page.wait_for_timeout(500)
        assert "onboarding" not in page.url
        print("PASS own figures on Home, login page stays closed")

        page.goto(origin + "/riwayat.html")
        page.locator('[data-sheet="expense-sheet"]').first.click()
        page.locator("#e-item").fill("Kopi")
        page.locator("#e-amount").fill("50.000")
        page.locator("#expense-sheet [type=submit], #expense-form [type=submit]").first.click()
        expect(page.locator("#page")).to_contain_text("Kopi")
        assert budget()[:2] == [450_000, 250_000], budget()
        print("PASS logged expense lowers balance and spending room")

        page.goto(origin + "/cek.html")
        page.locator("#text").fill("mau beli tas 100 ribu bayar tunai")
        parsed = page.evaluate("async () => (await Antive.api.preview('mau beli tas 100 ribu bayar tunai')).draft.price")
        assert parsed == 100_000
        reason = {"code": "broken", "note": "tas lama robek dan tidak bisa dipakai"}
        page.evaluate("""async (reason) => {
          const buy = async (purchase, action) => { const saved = await Antive.api.saveCheck({bucket:"flexible", ...purchase}, crypto.randomUUID()); await Antive.api.decide(saved.id, {action, reason}); };
          await buy({item:"Tas", price:100000, payment_method:"cash"}, "buy_cash");
          await buy({item:"HP", price:900000, payment_method:"installment", installment:{payment:80000, months:12, upfront:20000, first_due:"2027-01-02"}}, "buy_installment");
        }""", reason)
        assert budget() == [330_000, 130_000, 0, 1], budget()
        page.goto(origin + "/beranda.html")
        expect(page.locator("#page")).to_contain_text("Cicilan HP 1/12")
        print("PASS purchases lower the balance, instalments become bills")

        page.clock.set_system_time("2027-01-05T09:00:00+07:00")
        page.reload()
        expect(page.locator("#page")).to_contain_text("5 Jan 2027")
        assert budget()[0] == 330_000 - 80_000 + 700_000, budget()
        assert budget()[1] == 300_000, budget()
        print("PASS a week later: payday and instalment counted, limit renewed")

        page.goto(origin + "/pengaturan.html#saldo")
        page.locator('[name="balance"]').fill("1000000")
        page.locator("#local-save").click()
        page.wait_for_url("**/profil.html")
        assert budget()[0] == 1_000_000, budget()
        page.goto(origin + "/pengaturan.html#pemasukan")
        page.locator('[name="income-next"]').fill("2027-03-01")
        page.locator("#local-save").click()
        expect(page.locator("#settings-error")).to_contain_text("satu periode")
        print("PASS balance corrected, impossible payday explained")

        assert all("500000" not in body and "700000" not in body for _, body in writes), writes
        page.goto(origin + "/pengaturan-aplikasi.html")
        page.locator('[data-sheet="delete-sheet"]').click()
        page.locator("#confirm-delete").click()
        page.wait_for_url("**/onboarding.html")
        assert page.evaluate("Object.keys(localStorage).filter(k => /journal|expense|budget|live/.test(k))") == []
        page.evaluate("localStorage.setItem('antive-v2-live', JSON.stringify({profile:'mahasiswa', profiles:{}, demoNames:{mahasiswa:'Lama'}}))")
        page.goto(origin + "/beranda.html")
        page.wait_for_url("**/onboarding.html")
        assert not errors, errors
        print("PASS delete clears everything, old sample profiles return to the login page")

        wide = browser.new_context(service_workers="block", viewport={"width": 1280, "height": 720})
        wide.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
        page = wide.new_page()
        page.goto(origin)
        page.locator("#guest").click()
        expect(page.locator("#nickname")).to_be_visible(timeout=1000)
        print("PASS a quick first click works on a wide screen")
        browser.close()


if __name__ == "__main__":
    main()
