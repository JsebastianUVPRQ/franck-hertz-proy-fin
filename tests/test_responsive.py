"""Browser regression checks against a running Streamlit instance (see README)."""
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


APP_URL = os.getenv("FH_BROWSER_TEST_URL")


@unittest.skipUnless(APP_URL, "Set FH_BROWSER_TEST_URL to run browser tests")
class TestResponsiveLaboratory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright

        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch(channel=os.getenv("FH_BROWSER_CHANNEL"))
        cls.addClassCleanup(cls.browser.close)

    def open_view(self, width, height, touch=False):
        context = self.browser.new_context(
            viewport={"width": width, "height": height},
            has_touch=touch, is_mobile=touch, reduced_motion="reduce",
        )
        self.addCleanup(context.close)
        page = context.new_page()
        page.goto(APP_URL)
        frame = page.frame_locator('iframe[title*="franck_hertz"]')
        frame.locator("#inicio h1").wait_for()
        return page, frame

    def test_desktop_wheel_and_keyboard_reach_footer(self):
        from playwright.sync_api import expect

        page, frame = self.open_view(1280, 720)
        main = frame.get_by_role("main")
        page.mouse.move(600, 400)
        page.mouse.wheel(0, 720)
        expect(frame.locator(".hero h1")).not_to_be_in_viewport()
        self.assertGreater(main.evaluate("e => e.scrollTop"), 0)
        main.focus()
        page.keyboard.press("End")
        expect(frame.locator("footer")).to_be_in_viewport(ratio=0.95)

    def test_math_in_guide_notebook_and_offline_download(self):
        from playwright.sync_api import expect

        page, frame = self.open_view(320, 700)
        frame.get_by_role("button", name="Cuaderno", exact=True).click()
        expect(frame.locator("#cuaderno math").first).to_be_visible()
        frame.get_by_role("button", name="Guía y modelo", exact=True).click()
        heading = "2. Modelo físico y matemático"
        frame.get_by_text(heading, exact=True).click()
        guide = frame.locator("#guide-body")
        expect(guide.locator("msqrt").first).to_be_visible()
        self.assertEqual(guide.locator(".tex").count(), guide.locator("math").count())
        self.assertTrue(guide.locator(".display-math").evaluate_all(
            "rows => rows.every(row => row.scrollWidth <= row.clientWidth + 1)"
        ))
        with TemporaryDirectory() as directory:
            with page.expect_download() as event:
                frame.get_by_role("link", name="Descargar soporte").click()
            filename = Path(directory) / "soporte.html"
            event.value.save_as(filename)
            offline = page.context.new_page()
            page.context.set_offline(True)
            offline.goto(filename.as_uri())
            offline.get_by_text(heading, exact=True).click()
            expect(offline.locator("msqrt").first).to_be_visible()
            self.assertEqual(guide.locator("math").count(), offline.locator("math").count())
            self.assertTrue(offline.locator(".display-math").evaluate_all(
                "rows => rows.every(row => row.scrollWidth <= row.clientWidth + 1)"
            ))
            self.assertEqual(offline.locator("script").count(), 0)

    def test_touch_scroll_and_compact_actions(self):
        from playwright.sync_api import expect

        page, frame = self.open_view(390, 844, touch=True)
        client = page.context.new_cdp_session(page)
        main = frame.get_by_role("main")
        main.evaluate("""el => el.addEventListener('scrollend', () => {
            el.dataset.swipeFinished = 'true';
        }, {once: true})""")
        for event, y in [("touchStart", 640), ("touchMove", 570), ("touchMove", 450),
                         ("touchMove", 330), ("touchEnd", None)]:
            client.send("Input.dispatchTouchEvent", {
                "type": event, "touchPoints": [] if y is None else [{"x": 160, "y": y}],
            })
        expect(frame.locator(".hero h1")).not_to_be_in_viewport()
        # A tap during a native fling stops the scroll before activating controls.
        expect(main).to_have_attribute("data-swipe-finished", "true")
        frame.get_by_role("button", name="Simulador", exact=True).tap()
        controls = frame.locator("#controls")
        self.assertFalse(controls.evaluate("e => e.open"))
        expect(frame.locator("#scan")).to_be_in_viewport()
        frame.locator("#scan").tap()
        expect(frame.locator("#run-label")).to_have_text("Corrida A", timeout=15000)
        for width, height in [(820, 1180), (667, 375), (320, 568), (1280, 720)]:
            page.set_viewport_size({"width": width, "height": height})
            self.assertTrue(main.evaluate("e => e.scrollWidth <= e.clientWidth + 1"))
            expect(frame.locator("#run-label")).to_have_text("Corrida A")
        self.assertTrue(controls.evaluate("e => e.open"))
