"""Browser regression checks against a running Streamlit instance (see README)."""
import os
import csv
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

    def test_reset_cancels_run_and_restores_the_start(self):
        from playwright.sync_api import expect

        page, frame = self.open_view(1280, 800)
        field = frame.locator
        button = lambda name: frame.get_by_role("button", name=name, exact=True)
        page.emulate_media(reduced_motion="no-preference")
        button("Comenzar el recorrido").click()
        expect(field("#recorrido")).to_be_in_viewport()
        button("Cómo funciona el tubo").click()
        expect(field("#model-title")).to_be_in_viewport()
        button("Pasar a la predicción").click()
        field("#prediction").fill("Hipótesis de prueba")
        field("#after-prediction").click()
        field("#scan").click()
        expect(field("#run-label")).to_have_text("Corrida A")
        expect(field("#scan")).to_be_enabled()
        field("#sample").fill("30")
        field("#mark-a").click()
        field("#bank-model").click()
        field("[data-model-return]").click()
        expect(field("#sample")).to_have_value("30")
        expect(field("#marks-line")).to_contain_text("6 V")
        button("Reiniciar práctica").click()
        button("Cancelar").click()
        expect(field("#run-label")).to_have_text("Corrida A")
        field("#scan").click()
        expect(field("#scan")).to_be_disabled()
        button("Reiniciar práctica").click()
        button("Borrar y empezar de nuevo").click()
        expect(field("#inicio")).to_be_visible()
        expect(field("#prediction")).to_have_value("")
        expect(field("#route-evidence")).to_contain_text("0 corridas")
        button("Simulador").click()
        expect(field("#csv")).to_be_disabled()
        field("#scan").click()
        expect(field("#run-label")).to_have_text("Corrida A")
        expect(field("#active-run option")).to_have_count(1)

    def test_restore_after_browser_exit_starts_empty(self):
        from playwright.sync_api import expect

        # Close the whole browser, then reopen its previous tabs using the same profile.
        options = dict(channel=os.getenv("FH_BROWSER_CHANNEL"), args=["--restore-last-session"])
        with TemporaryDirectory() as profile:
            old = self.playwright.chromium.launch_persistent_context(profile, **options)
            try:
                page = old.pages[0]
                page.goto(APP_URL)
                frame = page.frame_locator('iframe[title*="franck_hertz"]')
                frame.locator("#prediction").fill("Ensayo anterior")
                frame.locator("#after-prediction").click()
                frame.locator("#scan").click()
                expect(frame.locator("#run-label")).to_have_text("Corrida A")
                frame.get_by_role("button", name="Cuaderno", exact=True).click()
                frame.locator("#conclusion").fill("Conclusión anterior")
            finally:
                old.close()
            reopened = self.playwright.chromium.launch_persistent_context(profile, **options)
            try:
                restored = next(page for page in reopened.pages if page.url.startswith(APP_URL))
                frame = restored.frame_locator('iframe[title*="franck_hertz"]')
                expect(frame.locator("#inicio")).to_be_visible()
                expect(frame.locator("#prediction")).to_have_value("")
                expect(frame.locator("#route-evidence")).to_contain_text("0 corridas")
                frame.get_by_role("button", name="Cuaderno", exact=True).click()
                expect(frame.locator("#conclusion")).to_have_value("")
                expect(frame.locator("#closing-runs")).not_to_contain_text("Corrida A")
            finally:
                reopened.close()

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

    def test_guided_intervals_help_and_notebook(self):
        from playwright.sync_api import expect

        page, frame = self.open_view(390, 844, touch=True)
        field = frame.locator
        button = lambda name: frame.get_by_role("button", name=name, exact=True)
        button("Formular mi predicción").tap()
        field("#prediction").fill("Espero que la corriente crezca.")
        field("#after-prediction").tap()
        expect(field("#open-cal")).to_be_in_viewport()
        field("#open-cal").tap()
        field("#zero").tap()
        expect(field("#cal-comparison p")).to_have_count(1)
        field("#correction").fill("2.7")
        button("Ayuda con el cero").tap()
        expect(field("#help-zero")).to_be_focused()
        field("#guia [data-return]").first.tap()
        expect(field("#correction")).to_be_focused()
        expect(field("#correction")).to_have_value("2.7")
        field("#zero").tap()
        expect(field("#cal-comparison p")).to_have_count(2)
        field("#finish-cal").tap()
        field("#scan").tap()
        expect(field("#run-label")).to_have_text("Corrida A")
        field("#show-curve").tap()
        expect(field("#chart")).to_be_in_viewport(ratio=0.95)
        expect(field("#curve-prediction")).to_have_text("Espero que la corriente crezca.")

        for a, b in [(34, 59), (59, 83)]:
            field("#sample").fill(str(a))
            field("#mark-a").tap()
            field("#sample").fill(str(b))
            field("#mark-b").tap()
            field("#keep-pair").tap()
            expect(field("#keep-pair")).to_be_disabled()
            if a == 34:
                field("#next-pair").tap()
        field("#view-pair").tap()
        expect(field("#pair-1")).to_be_focused()
        expect(field(".pair-record")).to_have_count(2)
        expect(field("#estimate")).to_be_disabled()
        expect(field("#uncertainty")).to_be_disabled()
        field("#interval-1").select_option("4.8")
        field("#note-1").fill("Valle ancho")
        field("#pair-0 button").first.tap()
        expect(field("#sample")).to_have_value("59")
        expect(field("#marks-line")).to_contain_text("Cursor A · 6,8 V")
        field("#sample").press("ArrowLeft")
        button("Ayuda con los cursores").tap()
        expect(field("#help-measure")).to_be_focused()
        page.go_back()
        expect(field("#sample")).to_be_focused()
        expect(field("#sample")).to_have_value("58")
        page.go_forward()
        expect(field("#help-measure")).to_be_focused()
        field("#guia [data-return]").first.tap()
        field("#mark-b").tap()
        button("Actualizar intervalo").tap()
        field("#view-pair").tap()
        expect(field("#pair-0")).to_be_focused()
        expect(field(".pair-record")).to_have_count(2)
        field("#interval-0").select_option("4.8")
        field("#edit-prediction").tap()
        field("#prediction").fill("Mi hipótesis inicial era crecimiento continuo.")
        field("#after-prediction").tap()
        expect(field("#edit-prediction")).to_be_focused()
        expect(field("#closing-prediction")).to_contain_text("crecimiento continuo")
        expect(field("#closing-intervals li")).to_have_count(2)
        field("#estimate").select_option(label="4,8 eV · media de 2 intervalos · corrida A")
        field("#uncertainty").select_option("half")
        field("#interval-1").select_option("omitido")
        expect(field("#estimate")).to_have_value("")
        expect(field("#uncertainty")).to_be_disabled()
        field("#estimate").select_option(label="4,8 eV · intervalo 1 · corrida A")
        field("#uncertainty").select_option(label="0,2 eV · ±½ paso por mínimo")
        downloads = []
        page.on("download", lambda item: downloads.append(item))
        field("#conclusion").fill("Los intervalos son compatibles con mi incertidumbre.")
        button("Guía y modelo").tap()
        field("#guia [data-return]").first.tap()
        expect(field("#conclusion")).to_be_focused()
        with page.expect_download() as event:
            field("#export-notes").tap()
        content = Path(event.value.path()).read_text(encoding="utf-8")
        self.assertEqual(len(downloads), 1)
        for item in ("crecimiento continuo", "Valle ancho", "tramo excluido", "0,2 eV · ±½ paso", "compatibles"):
            self.assertIn(item, content)
        page.reload()
        expect(field("#inicio")).to_be_visible()
        button("Cuaderno").tap()
        expect(field("#conclusion")).to_have_value("")
        expect(field(".pair-record")).to_have_count(0)

    def test_chronicle_from_prediction_to_historical_comparison(self):
        from playwright.sync_api import expect

        for width, touch in [(390, True), (1280, False)]:
            with self.subTest(width=width):
                page, frame = self.open_view(width, 844, touch=touch)
                field = frame.locator
                button = lambda name: frame.get_by_role("button", name=name, exact=True)
                activate = lambda locator: locator.tap() if touch else locator.press("Enter")
                activate(button("Formular mi predicción"))
                field("#prediction").fill("Espero que la corriente siga aumentando.")
                activate(field("#after-prediction"))
                activate(field("#part-meter"))
                activate(field("#meter-cal"))
                activate(field("#zero"))
                expect(field("#cal-comparison p")).to_have_count(1)
                field("#correction").fill("2.7")
                activate(field("#zero"))
                expect(field("#cal-comparison p")).to_have_count(2)
                activate(field("#finish-cal"))
                expect(field("#procedure-title")).to_contain_text("construye")
                activate(field("#part-accelerator"))
                for v in ("4", "14"):
                    field("#probe-voltage").fill(v)
                    activate(field("#probe"))
                    expect(field("#point-result")).to_contain_text(v + " V")
                expect(field("#procedure-hint")).to_contain_text("4 V →")
                expect(field("#procedure-hint")).to_contain_text("14 V →")
                activate(field("#see-points"))
                expect(field("#points-next")).to_be_visible()
                activate(field("#points-next"))
                expect(field("#run-label")).to_have_text("Corrida A")
                activate(field("#show-curve"))
                field("#sample").fill("25")
                activate(field("#drop-start"))
                activate(field("#drop-end"))
                expect(field("#status")).to_contain_text("voltaje mayor")
                field("#sample").fill("34")
                activate(field("#drop-end"))
                expect(field("#drop-readout")).to_contain_text("La corriente cayó")
                expect(field("#drop-next")).to_be_visible()
                activate(field("#measure-valleys"))
                expect(field("#cursor-prompt")).to_be_focused()
                activate(field("#inspect-path"))
                expect(field("#part-brake")).to_have_attribute("aria-pressed", "true")
                activate(field("#return-to-drop"))
                expect(field("#sample")).to_have_value("34")
                activate(button("Ayuda con los cursores"))
                activate(field("#path-summary"))
                field("#phase").fill("68")
                expect(field("#phase-out")).to_have_text("68 %")
                activate(field("#guia [data-return]").first)
                expect(field("#sample")).to_have_value("34")
                activate(field("#mark-a"))
                for b in ("59", "83"):
                    field("#sample").fill(b)
                    activate(field("#mark-b"))
                    activate(field("#keep-pair"))
                    if b == "59":
                        activate(field("#next-pair"))
                        expect(field("#marks-line")).to_contain_text("Cursor A · 11,8 V")
                activate(field("#story-action"))
                for i, difference in enumerate(("5", "4.8")):
                    field("#interval-" + str(i)).select_option(difference)
                field("#estimate").select_option(label="4,9 eV · media de 2 intervalos · corrida A")
                field("#uncertainty").select_option(label="0,1 eV · ±½ paso por mínimo")
                expect(field("#compare-history")).to_be_enabled()
                activate(field("#notebook-contrasts"))
                for mode, run in (("repeat", "B"), ("cold", "C"), ("high", "D")):
                    expect(field("#story-action")).to_have_attribute("data-action", mode)
                    activate(field("#story-action"))
                    activate(field("#scan"))
                    expect(field("#run-label")).to_have_text("Corrida " + run)
                    expect(field("#compare-run")).to_have_value("A")
                activate(field("#story-action"))
                expect(field("#historical-outcome")).to_be_hidden()
                field("#conclusion").fill("La caída de A contradice mi predicción. El tramo alto de D queda recortado.")
                activate(field("#compare-history"))
                expect(field("#historical-outcome")).to_contain_text("ultravioleta")
                with page.expect_download() as event:
                    activate(field("#export-notes"))
                report = Path(event.value.path()).read_text(encoding="utf-8")
                for evidence in ("Punto manual: 4 V", "La corriente cayó", "ΔV anotado 4,8",
                                 "4,9 eV · media de 2 intervalos", "0,1 eV · ±½ paso", "tramo alto de D"):
                    self.assertIn(evidence, report)
                page.close()

    def test_cold_first_keeps_evidence_when_preparing_reference(self):
        from playwright.sync_api import expect

        page, frame = self.open_view(320, 700, touch=True)
        field = frame.locator
        frame.get_by_role("button", name="Abrir el simulador", exact=True).tap()
        tube = field("#tube")
        size = tube.bounding_box()
        tube.tap(position={"x": size["width"] * 0.16, "y": size["height"] * 0.46})
        expect(field("#part-oven")).to_have_attribute("aria-pressed", "true")
        expect(field("#part-oven")).to_be_in_viewport()
        expect(field("#temperature")).to_be_in_viewport()
        field("#temperature").fill("35")
        field("#scan").tap()
        expect(field("#run-label")).to_have_text("Corrida A")
        expect(field("#story-action")).to_have_attribute("data-action", "reference")
        field("#ambiguous summary").tap()
        field("#valley-note").fill("Entre 10 y 20 V no identifico dos mínimos.")
        field("#save-valley").tap()
        field("#story-action").tap()
        field("#scan").tap()
        expect(field("#run-label")).to_have_text("Corrida B")
        expect(field("#compare-run")).to_have_value("A")
        expect(field("#plot-legend")).to_contain_text("35 °C")
        frame.get_by_role("button", name="Cuaderno", exact=True).tap()
        expect(field("#closing-observations")).to_contain_text("Corrida A · valle ilegible")
        expect(field("#closing-runs li")).to_have_count(2)
        expect(field("#historical-outcome")).to_be_hidden()
        page.reload()
        expect(field("#inicio")).to_be_visible()
        expect(field("#prediction")).to_have_value("")

    def test_reference_and_contrasts_share_conditions_with_exports(self):
        from playwright.sync_api import expect

        page, frame = self.open_view(1280, 800)
        field = frame.locator
        frame.get_by_role("button", name="Abrir el simulador", exact=True).click()
        expect(field("#open-cal")).to_be_in_viewport()
        for mode, run, temperature, end in [
            ("reference", "A", "175", "30"), ("repeat", "B", "175", "30"),
            ("cold", "C", "35", "30"), ("high", "D", "175", "55"),
        ]:
            field('[data-prepare="' + mode + '"]').click()
            expect(field("#scan")).to_be_focused()
            expect(field("#temperature")).to_have_value(temperature)
            expect(field("#end")).to_have_value(end)
            field("#scan").click()
            expect(field("#run-label")).to_have_text("Corrida " + run)
            if run != "A":
                expect(field("#compare-run")).to_have_value("A")
        legend = field("#plot-legend")
        expect(legend).to_contain_text("Corrida D · 0–55 V")
        expect(legend).to_contain_text("Corrida A · 0–30 V")
        expect(legend).to_contain_text("Sobreescala")
        field("#active-run").select_option("A")
        with page.expect_download() as event:
            field("#csv").click()
        with Path(event.value.path()).open(encoding="utf-8", newline="") as csv_file:
            rows = list(csv.DictReader(csv_file))
        self.assertEqual(len(rows), 151)
        self.assertEqual(rows[-1]["corrida"], "A")
        frame.get_by_role("button", name="Abrir cuaderno", exact=True).click()
        runs = field("#closing-runs li")
        expect(runs).to_have_count(4)
        for i, label in enumerate(("Referencia", "Repetición", "Horno frío", "Voltaje alto")):
            expect(runs.nth(i)).to_contain_text(label)
