"""Optional end-to-end check: python tests/browser_smoke.py (Playwright + Chromium required).
Uses a fake model adapter and deterministic resource fixtures, not real Ollama.
"""
import os
import threading
from playwright.sync_api import sync_playwright, expect
from test_adaptive import FakeAdapter, PROFILES, sample
from engine import Engine
from telemetry import Telemetry
from server import NexusServer

class BrowserTelemetry(Telemetry):
    def sample(self):
        measured=super().sample()
        measured.update(sample(20,8000))
        measured["memory"]["used_percent"]=50
        return measured

def main():
    adapter=FakeAdapter()
    s=NexusServer(0,token="browser-test-only",engine=Engine(BrowserTelemetry(),adapter,profiles=PROFILES))
    t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
    try:
        with sync_playwright() as p:
            executable=os.environ.get("NEXUS_CHROMIUM")
            browser=p.chromium.launch(**({"executable_path":executable} if executable else {}))
            try:
                page=browser.new_page(viewport={"width":1280,"height":900})
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                page.goto(f"http://127.0.0.1:{s.server_port}")
                page.locator("#token").fill("browser-test-only")
                page.get_by_role("button",name="Connect to runtime").click()
                expect(page.locator("#profileCount")).to_have_text("3")
                page.get_by_role("button",name="Plan CPU workload").click()
                expect(page.locator("#proposalData")).to_contain_text("adaptive_guard")
                expect(page.locator("#proposalData")).to_contain_text('"milliseconds": 1000')
                page.get_by_role("button",name="Authorize this operation").click()
                expect(page.locator("#result")).to_contain_text("COMPLETED",timeout=10000)
                page.locator("#strategy").select_option("fast")
                page.locator("#adaptivePrompt").fill("browser model fixture")
                page.get_by_role("button",name="Plan model workload").click()
                expect(page.locator("#proposalData")).to_contain_text("small:1")
                page.get_by_role("button",name="Authorize this operation").click()
                expect(page.locator("#result")).to_contain_text("mock only",timeout=10000)
                assert adapter.calls==[("small:1","browser model fixture")]
                page.get_by_role("button",name="Propose QUADRA research suite").click()
                expect(page.locator("#proposalData")).to_contain_text("quadra_demo")
                page.get_by_role("button",name="Authorize this operation").click()
                expect(page.locator("#result")).to_contain_text("sequential_four_layer_research_suite",timeout=10000)
                for width in (768, 390, 320):
                    page.set_viewport_size({"width":width,"height":844})
                    overflow=page.evaluate("""() => ({
                      viewport: innerWidth,
                      actual: document.documentElement.scrollWidth,
                      offenders: [...document.querySelectorAll('body *')]
                        .filter(e => e.getBoundingClientRect().right > innerWidth + 1 &&
                          getComputedStyle(e).display !== 'none')
                        .slice(0, 12).map(e => e.id || e.tagName)
                    })""")
                    assert overflow["actual"] <= overflow["viewport"], f"Horizontal overflow at {width}: {overflow}"
                page.get_by_role("button",name="Disconnect").click()
                expect(page.locator("#login")).to_be_visible()
                assert not errors,errors
                print("Browser smoke test passed.")
            finally:
                browser.close()
    finally:
        s.shutdown();s.server_close();t.join()
if __name__=="__main__":main()
