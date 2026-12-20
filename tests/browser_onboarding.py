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


def exercise(browser, origin, template, nickname, demo):
    with browser.new_context(service_workers="block") as ctx:
        # Run the real app and API; only third-party font requests are blocked.
        ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/")
                  else route.abort())
        page = ctx.new_page()
        errors, traffic = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda r: traffic.append(
            (r.request.method, urlsplit(r.url).path, r.status, r.request.post_data or "")))
        page.goto(origin)
        page.locator("#to-step-2").click()
        page.locator(f'[data-profile="{template}"]').click()
        if nickname:
            page.locator("#nickname").fill(nickname)
        if demo:
            expect(page.locator("#profile-intro")).to_contain_text("browser ini")
        page.locator("#finish").click()
        page.wait_for_url("**/beranda.html")
        budget = ctx.request.get(f"{origin}/profiles/{template}/budget").json()
        for reload in (False, True):
            if reload:
                page.reload()
            expect(page.locator("#room-label")).to_be_visible()
            expect(page.locator(".h-display.amount")).to_have_text("Rp" + f"{budget['room']:,}".replace(",", "."))
            if nickname:
                expect(page.locator("#page h1")).to_have_text(f"Halo, {nickname}.")
            else:
                expect(page.locator("#page h1")).to_have_count(0)
        selected = page.evaluate("Antive.state.profile")
        if demo:
            assert selected == template
            assert all(m == "GET" and s < 400 for m, p, s, _ in traffic if p.startswith("/profiles"))
            if nickname:
                assert all(nickname not in body for _, _, _, body in traffic)
            assert ctx.request.get(f"{origin}/profiles/{template}").json()["name"] != nickname
        else:
            assert selected.startswith(template + "-")
            assert any((m, p, s) == ("POST", "/profiles", 201) for m, p, s, _ in traffic)
            assert any((m, p, s) == ("PATCH", "/profiles/" + selected, 200) for m, p, s, _ in traffic)
        # The immediate next step uses the actual calculation, not a saved/imaginary result.
        page.locator('.decision-hero + section a[href="cek.html"]').click()
        page.locator("#manual").click()
        page.locator("#item").fill("Sepatu")
        page.locator("#price").fill("275000")
        page.locator("#next").click()
        expect(page.locator("article.option").first).to_be_visible()
        assert any((m, p, s) == ("POST", "/profiles/" + selected + "/checks/evaluate", 200)
                   for m, p, s, _ in traffic)
        assert not errors, errors


def main():
    os.environ["ANTIVE_DB"] = ":memory:"
    from app import app as demo
    from antive.ai.local import app as writable
    with sync_playwright() as pw, pw.chromium.launch(executable_path=os.getenv("ANTIVE_CHROMIUM")) as browser:
        with serve(demo) as url:
            for template in ("pekerja", "mahasiswa"):
                for nickname in ("Gerald", ""):
                    exercise(browser, url, template, nickname, True)
                    print(f"PASS demo {template}, nickname={bool(nickname)}, reload + calculation")
        with serve(writable) as url:
            exercise(browser, url, "pekerja", "Nama lokal", False)
            print("PASS native write, rename, reload + calculation")


if __name__ == "__main__":
    main()
