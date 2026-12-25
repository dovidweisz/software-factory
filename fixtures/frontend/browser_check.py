"""Exercise the fixture with a locally installed Playwright and Chromium."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


fixture = Path(__file__).resolve().parent
handler = partial(SimpleHTTPRequestHandler, directory=fixture)
with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
    server_thread = Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path="/usr/bin/chromium")
            for width in (360, 1280):
                page = browser.new_page(viewport={"width": width, "height": 640})
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                button = page.get_by_role("button", name="Compact layout")
                page.keyboard.press("Tab")
                expect(button).to_be_focused()
                expect(button).to_have_css("outline-style", "solid")
                expect(button).to_have_attribute("aria-pressed", "false")
                page.keyboard.press("Space")
                expect(button).to_have_attribute("aria-pressed", "true")
                expect(page.locator("body")).to_have_css("margin-left", "16px")
                button.click()
                expect(button).to_have_attribute("aria-pressed", "false")
                expect(page.locator("body")).to_have_css("margin-left", "32px")
                assert page.locator("body").evaluate(
                    "(body) => body.scrollWidth <= document.documentElement.clientWidth"
                )
                page.close()
            browser.close()
            print("Keyboard, focus, toggle and layout passed at 360px and 1280px.")
    finally:
        server.shutdown()
        server_thread.join()
