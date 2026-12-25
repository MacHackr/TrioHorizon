"""Exercise the static site at a project prefix with an isolated local browser."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import threading
import unittest
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[2] / "docs"
PREFIX = "/TrioHorizon/"
AXE = os.environ.get("AXE_PATH")
BROWSER = os.environ.get("HORIZON_BROWSER", "chromium")
WIDTHS = (320, 360, 375, 390, 430, 510, 650, 740, 745, 768, 820, 940, 960, 1024, 1280, 1440, 1920)


class SiteHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if not self.path.startswith(PREFIX):
            return self.send_error(404)
        self.path = self.path[len(PREFIX) - 1:]
        return super().do_GET()

    def log_message(self, *_):
        pass


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SiteHandler, directory=DOCS))
        cls.base = f"http://127.0.0.1:{server.server_port}" + PREFIX
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.server_close)
        cls.addClassCleanup(server.shutdown)
        engine = sync_playwright().start()
        cls.addClassCleanup(engine.stop)
        if BROWSER not in ("chromium", "firefox", "webkit"):
            raise ValueError(f"Unknown browser: {BROWSER}")
        browser_type = getattr(engine, BROWSER)
        executable = os.environ.get(BROWSER.upper())
        if BROWSER == "chromium" and not executable:
            executable = shutil.which("chromium")
        cls.browser = browser_type.launch(executable_path=executable)
        print(f"Testing {BROWSER} {cls.browser.version}", flush=True)
        cls.addClassCleanup(cls.browser.close)

    def start(self, path="index.html", javascript=True, width=1280):
        self.errors = []
        p = self.browser.new_page(viewport={"width": width, "height": 900}, java_script_enabled=javascript,
                                  reduced_motion="reduce", locale="de-DE")
        self.addCleanup(p.close)
        p.set_default_timeout(8000)
        p.on("pageerror", lambda e: self.errors.append(str(e)))
        p.on("response", lambda r: self.errors.append((r.status, r.url)) if r.status >= 400 else None)
        p.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)

        def local(route):
            if route.request.url.startswith(self.base):
                route.continue_()
            else:
                self.errors.append(("unexpected request", route.request.url))
                route.abort()
        p.route("**/*", local)
        if AXE and javascript:
            p.add_init_script(path=AXE)
        p.goto(self.base + path)
        if javascript:
            p.evaluate("document.fonts.ready")
        self.assertEqual(p.evaluate("""() => [...document.querySelectorAll('[id]')].map(e=>e.id)
            .filter((name, i, all) => all.indexOf(name) !== i)"""), [], "duplicate HTML id")
        self.p = p
        return p

    def tearDown(self):
        self.assertEqual(getattr(self, "errors", []), [])

    def check_layout(self, p):
        for width in WIDTHS:
            p.set_viewport_size({"width": width, "height": 840})
            with self.subTest(width=width):
                self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), width)
                self.assertEqual(p.evaluate("""() => [...document.querySelectorAll('button, summary, select, p, a, h1, h2, h3')]
                    .filter(n => n.getBoundingClientRect().right > innerWidth + 1)
                    .map(n => n.outerHTML.slice(0,100))"""), [])

    def check_axe(self):
        violations = self.p.evaluate("""async () => (await axe.run(document)).violations.map(v =>
            [v.id, v.nodes.slice(0,4).map(n => [n.target, n.failureSummary])])""")
        self.assertEqual(violations, [])

    def test_project_layout_and_assets(self):
        p = self.start()
        self.assertTrue(p.evaluate("Array.from(document.images).every(i => i.complete && i.naturalWidth)"))
        self.assertTrue(p.evaluate("""document.fonts.check('500 italic 32px Newsreader') &&
                                      document.fonts.check('600 18px "DM Sans"')"""))
        self.check_layout(p)
        p.locator("details").evaluate_all("ds => ds.forEach(d => d.open = true)")
        self.check_layout(p)

    def test_large_text_reflow(self):
        for path in ("index.html", "labor.html"):
            p = self.start(path)
            p.locator("details").evaluate_all("ds => ds.forEach(d => d.open = true)")
            for width in (320, 375, 430, 700, 780, 960, 1024, 1280, 1440):
                p.set_viewport_size({"width": width, "height": 840})
                for size in (20, 24, 32):
                    with self.subTest(path=path, width=width, size=size):
                        p.evaluate("size => document.documentElement.style.fontSize = size+'px'", size)
                        self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), width)
                        self.assertEqual(p.evaluate("""() => [...document.querySelectorAll(
                            'h1,h2,h3,button,.select,.selected-value,summary,p,.brand,dd,a,th,td,label,span')]
                            .filter(n => n.getBoundingClientRect().right > innerWidth+1 ||
                                         n.getBoundingClientRect().left < -1)
                            .map(n => n.outerHTML.slice(0,100))"""), [])
            p.set_viewport_size({"width": 320, "height": 520})
            for field in p.locator("select").all():
                for value in field.locator("option:enabled").evaluate_all("opts => opts.map(o => o.value)"):
                    field.select_option(value)
                    self.assertTrue(field.evaluate("""field => {
                      const shown = field.nextElementSibling;
                      return shown.textContent === field.selectedOptions[0].label &&
                             shown.scrollWidth <= shown.clientWidth + 1 &&
                             shown.scrollHeight <= shown.clientHeight + 1;
                    }"""), (path, value))
            if path == "labor.html":
                p.locator("#prior [aria-pressed=true]").press("ArrowUp")
                self.assertEqual(p.locator("#case-id").inner_text(), "Fall 44")
            else:
                p.locator('[data-case="basal"]').click()
                self.assertEqual(p.locator(".case-picker .selected-value").inner_text(), "Weitere Beispiele")
                p.locator(".menu-button").click()
                self.assertTrue(p.locator("#nav").is_visible())
                p.set_viewport_size({"width": 1280, "height": 900})
                p.evaluate("document.documentElement.style.fontSize = '16px'")
                p.locator('.menu-button[aria-expanded="false"]').wait_for(state="attached")
            self.assertEqual(self.errors, [])

    def test_demo_projection_and_navigation(self):
        p = self.start()
        examples = p.evaluate("window.HorizonData.demo.samples")
        self.assertEqual(len(examples), 10)
        references = p.evaluate("window.HorizonData.demo.reference")
        study = p.evaluate("window.HorizonData.cases.map(item => item.name)")
        series = json.loads((DOCS.parent / "Horizon/Results/H18.json").read_text())
        readings = {case["name"]: view for case, view in
                    zip(series["cases"], series["locales"]["de_DE"]["primary"], strict=True)}
        measured = 0
        before = {}
        for slug, frames in examples.items():
            if slug in ("basal", "bolus"):
                p.locator(f'[data-case="{slug}"]').click()
                before[slug] = p.locator("#old-status").inner_text()
            else:
                p.select_option("#other-case", slug)
            view = readings.get(references.get(slug, {}).get("name"))
            self.assertEqual(p.locator("#example-case").is_visible(), view is not None)
            if view:
                number = study.index(references[slug]["name"]) + 1
                self.assertEqual(p.locator("#example-case").get_attribute("href"), f"labor.html?fall={number}#fall")
            else:
                self.assertIsNone(p.locator("#example-case").get_attribute("href"))
            self.assertEqual(p.locator("#status-words").evaluate("el => el.hidden"), view is None)
            self.assertEqual(p.locator("#release-label").text_content(), view["label"] if view else "")
            self.assertEqual(p.locator("#release-title").text_content(), view["sheet"]["title"] if view else "")
            measured += int(view is not None)
            self.assertEqual(p.locator("#phase").input_value(), str(len(frames)))
            p.locator("#restart").click()
            self.assertTrue(p.locator("#back").is_disabled())
            for index, frame in enumerate(frames):
                with self.subTest(slug=slug, index=index):
                    if index:
                        p.locator("#next").click()
                    self.assertEqual(p.locator("#horizon-step").inner_text(), frame["step"])
                    self.assertEqual(p.locator(".reply strong").all_text_contents(), frame["replies"])
                    self.assertEqual(p.locator("#details p").all_text_contents(), frame["details"])
                    self.assertEqual(p.locator("#caveat").is_visible(),
                                     "caveat" in frame or "separate" in frame)
                    if "uncertainDelivery" in frame["states"]:
                        self.assertIn("Ob eine Warnung ankam", p.locator("#caveat").inner_text())
            self.assertTrue(p.locator("#next").is_disabled())
            p.locator("#phase").press("ArrowLeft")
            self.assertEqual(p.locator("#phase").input_value(), str(len(frames) - 1))
        self.assertEqual(measured, 6)
        self.assertEqual(before["basal"], before["bolus"])
        p.select_option("#other-case", "gap")
        self.assertIn("Unbestätigter Hinweis", p.locator("#caveat").inner_text())
        self.assertEqual(p.locator(".reply strong").all_text_contents(), ["Unbekannt", "Unbekannt"])
        p.locator("#back").click()
        self.assertIn("Lücke", p.locator("#demo-takeaway").inner_text())
        self.assertFalse(p.locator("#caveat").is_visible())
        p.select_option("#other-case", "error")
        self.assertIn("keine Alarme", p.locator("#caveat").inner_text())

    def test_results_and_retention(self):
        p = self.start()
        expected = {"all": [64, 80, 96, 96], "routine": [64] * 4,
                    "double": [0, 0, 16, 16], "connected": [28, 48, 112, 112]}
        for key, values in expected.items():
            p.select_option("#group", key)
            self.assertEqual(p.locator("progress").evaluate_all("bars=>bars.map(b=>b.value)"), values)
            self.assertEqual(p.locator("progress").evaluate_all("bars=>bars.map(b=>b.max)"), [max(values)] * 4)
        control = p.locator("#history-count")
        control.focus()
        for step in range(1, 13):
            if step > 1:
                control.press("ArrowRight")
            self.assertEqual(p.locator(".timeline .known").count(), step)
            self.assertEqual(p.locator("#retained-count").inner_text(), "4 von 4" if step < 12 else "0 von 4")
        control.press("Home")
        self.assertEqual(p.locator("#retained-count").inner_text(), "4 von 4")

    def test_ring_text_pairs(self):
        p = self.start("index.html#ringtext", width=320)
        root = DOCS.parent / "Horizon/Results"
        selected = p.locator('#ring-controls input[type=radio]:checked')
        self.assertEqual(selected.input_value(), "release")
        selected.press("ArrowRight")
        self.assertEqual(selected.input_value(), "horizon")
        visited = set()
        for version, filename in (("release", "H17-before"), ("horizon", "H17")):
            p.locator(f'#ring-controls input[value="{version}"]').check()
            results = json.loads((root / (filename + ".json")).read_text())["locales"]
            for language, report in results.items():
                p.select_option("#ring-lang", language)
                for case in report["pairs"]:
                    with self.subTest(version=version, language=language, cause=case["cause"], running=case["running"]):
                        p.select_option("#ring-event", case["cause"])
                        p.locator("#ring-running").set_checked(case["running"])
                        visited.add((version, language, case["cause"], case["running"]))
                        for side, slug in (("left", "original"), ("right", "contrast")):
                            output = p.locator("#ring-" + slug)
                            self.assertEqual(output.text_content(), case[side]["label"])
                            self.assertEqual(output.get_attribute("lang"), language.replace("_", "-"))
                        self.assertEqual(p.locator("#ring-contrast mark").count(), int(not case["identical"]))
                        self.assertIn("Grün", p.locator("#ring-first").inner_text())
                        self.assertIn("Rot", p.locator("#ring-second").inner_text())
                        self.assertIn("derselbe Text" if case["identical"] else "Zusatz", p.locator("#ring-result").inner_text())
                        self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 320)
        self.assertEqual(len(visited), 24)
        p.locator('#ringtext a[href="labor.html#ringvergleich"]').click()
        p.locator('#ringvergleich a[href="index.html#ringtext"]').wait_for(state="visible")

    def test_waiting_and_delayed_delivery(self):
        p = self.start("labor.html#rueckstau", width=320)
        self.assertTrue(p.locator("#batch").is_visible())
        for batch, peak, waiting in [("0", "6.848", 0), ("7", "7", 73), ("1", "1", 512)]:
            p.select_option("#batch", batch)
            self.assertEqual(p.locator("#peak").inner_text(), f"Früher {peak} · jetzt 1")
            self.assertEqual(p.locator("#pending-count").inner_text(), f"Früher 512 · jetzt {waiting}")
        p.locator("#warten summary").click()
        p.locator('#warten a[href*="pending"]').click()
        p.wait_for_url(self.base + "index.html?fall=pending#demo", wait_until="load")
        self.assertEqual(p.locator("#other-case").input_value(), "pending")
        self.assertIn("Antwort offen", p.locator("#bolus strong").inner_text())

    def test_all_typed_errors_and_alert_requests(self):
        p = self.start("labor.html#alarme", width=320)
        self.assertTrue(p.locator("#alert-call").is_visible())
        observations = {"error": "Aufruffehler, Abgabe offen", "uncertainDelivery": "Abgabe laut Treiber ungewiss"}
        alerts = {None: "Vorerst zurückgehalten", "deliveryUncertain": "Abgabe ungewiss · kritisch",
                  "occlusion": "Verschluss · kritisch", "commsTransient": "Kommunikationsfehler · aktiv"}
        measured = json.loads((DOCS.parent / "Horizon/Results/H8.json").read_text())["variants"]["details"]
        self.assertEqual(len(measured), 20)
        for row in measured:
            stage, fault = row["condition"].split("-")
            p.select_option("#alert-call", stage)
            p.select_option("#alert-start", "person" if row["requested"] else "auto")
            p.select_option("#alert-fault", fault)
            response = row["replies"][0 if stage == "basal" else 1]
            self.assertEqual(p.locator("#alert-observation").inner_text(), observations[response])
            self.assertEqual(p.locator("#alert-request").inner_text(), alerts[row["request"]])
            self.assertTrue(p.locator("#alert-context").inner_text())
            self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 320)

    def test_log_information_limits(self):
        p = self.start("labor.html#protokoll", width=360)
        self.assertTrue(p.locator("#log-data").is_visible())
        self.assertEqual(p.locator("#log-score").inner_text(), "80 von 96")
        self.assertEqual(p.locator("#log-example strong").all_text_contents(), ["H1 · Fall 21", "H1 · Fall 23"])
        self.assertEqual(p.locator("#log-received").inner_text(), "Basal ohne Fehlermeldung")
        p.select_option("#log-model", "either")
        p.locator('#log-controls [value="2"]').press("Space")
        self.assertEqual(p.locator("#log-score").inner_text(), "96 von 96")
        self.assertFalse(p.locator("#log-example").is_visible())
        p.locator('#log-controls [value="4"]').click()
        self.assertEqual(p.locator("#log-score").inner_text(), "80 von 96")
        data = json.loads((DOCS.parent / "Horizon/Results/H9.json").read_text())
        snapshots = p.evaluate("""() => {
            const node = id => document.getElementById("log-" + id);
            const items = [...node("controls").querySelectorAll('input[type="checkbox"]')];
            const values = id => [...node(id).options].map(opt => opt.value);
            const results = [];
            for (const group of values("data")) for (const layer of values("layer"))
              for (const model of values("model")) for (let mask = 0; mask < 16; ++mask) {
                node("data").value = group;
                node("layer").value = layer;
                node("model").value = model;
                items.forEach(item => item.checked = Boolean(Number(item.value) & mask));
                node("model").dispatchEvent(new Event("change", {bubbles: true}));
                results.push([group, layer, model, mask, node("bar").value, node("bar").max,
                    node("score").textContent, node("pairs").textContent, node("example").hidden]);
              }
            return results;
        }""")
        self.assertEqual(len(snapshots), 384)
        for group, layer, model, mask, n, total, score, complete, hidden in snapshots:
            with self.subTest(group=group, layer=layer, model=model, mask=mask):
                result = data[group]["scores"][layer][model]
                self.assertEqual(total, data[group]["questions"])
                self.assertEqual(n, result["guaranteed"][mask])
                self.assertEqual(complete, f"{result['complete'][mask]} von {total // 2}")
                self.assertEqual(score, f"{n} von {total}")
                self.assertEqual(hidden, n == total)

    def test_missing_source_observations(self):
        p = self.start("labor.html#auslassung", width=320)
        self.assertTrue(p.locator("#loss").is_visible())
        correct = "Basal · Ohne Fehler\nBolus · Ungewiss"
        wrong = "Basal · Kein Aufruf erfasst\nBolus · Ungewiss"
        moved = "Basal · Ungewiss\nBolus · Kein Aufruf erfasst"
        unknown = "Basal · Unbekannt\nBolus · Unbekannt"
        for key, old, updated in [("transition", moved, unknown), ("first", wrong, unknown),
                                  ("control", correct, correct), ("shared", wrong, wrong)]:
            p.select_option("#loss", key)
            self.assertEqual(p.locator("#loss-before").text_content(), old)
            self.assertEqual(p.locator("#loss-after").text_content(), updated)
            self.assertTrue(p.locator("#loss-result").text_content())
            self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 320)

    def test_compatible_histories(self):
        p = self.start("labor.html#belege", width=320)
        self.assertTrue(p.locator("#support-model").is_visible())
        self.assertEqual(p.locator("#support-list li").count(), 3)
        self.assertEqual(p.locator("#support-bolus").text_content(), "Offen")
        p.select_option("#support-model", "E")
        self.assertEqual(p.locator("#support-bolus").text_content(), "Ungewiss")
        p.locator('#support-controls [value="O"]').press("Space")
        self.assertEqual(p.locator("#support-basal").text_content(), "Widerspruch")
        table = json.loads((DOCS.parent / "Horizon/Results/H11.json").read_text())["model"]["words"]
        rows = p.evaluate("""words => {
            const node = id => document.getElementById("support-" + id);
            const results = [];
            for (const word of words) for (const policy of ["E", "W"]) {
              node("model").value = policy;
              node("end").value = word.slice(-1);
              for (const item of node("controls").querySelectorAll('input')) item.checked = word.includes(item.value);
              node("model").dispatchEvent(new Event("change", {bubbles: true}));
              results.push([word, policy, node("basal").textContent, node("bolus").textContent,
                            [...node("list").children].map(li => li.textContent)]);
            }
            return results;
        }""", [r["observed"] for r in table])
        self.assertEqual(len(rows), 384)
        translations = {"returned": "Ohne Fehler", "notCalled": "Kein Aufruf",
                        "error": "Fehler", "uncertainDelivery": "Ungewiss"}
        outcomes = {r["observed"]: r for r in table}
        for word, policy, first, second, displayed in rows:
            with self.subTest(word=word, policy=policy):
                pairs = outcomes[word].get(policy, [])
                for i, label in enumerate([first, second]):
                    values = {row[i] for row in pairs}
                    answer = translations[values.pop()] if len(values) == 1 else "Offen" if values else "Widerspruch"
                    self.assertEqual(label, answer)
                self.assertEqual(displayed, [f"Basal · {translations[a]} / Bolus · {translations[b]}" for a, b in pairs])

    def test_callback_results(self):
        p = self.start("labor.html#fehlerort", width=320)
        self.assertTrue(p.locator("#witness-data").is_visible())
        root = DOCS.parent / "Horizon/Results"
        previous = json.loads((root / "H11.json").read_text())
        current = json.loads((root / "H12.json").read_text())
        for label in ("H1", "H5"):
            p.select_option("#witness-data", label)
            for group in ("complete", "partial", "previous", "hiddenCall", "absent", "swapped"):
                with self.subTest(label=label, group=group):
                    p.select_option("#witness-group", group)
                    row = (previous[label]["groups"]["hiddenCall"]["H10"] if group == "previous"
                           else current[label]["groups"][group])
                    def count(field):
                        value = p.locator("#witness-" + field).text_content()
                        return int(value.split()[0].replace(".", ""))
                    self.assertEqual(count("total"), row["questions"])
                    self.assertEqual(count("missed"), row["falseNotCalled"])
                    self.assertEqual(count("site"), row["wrong"] - row["falseNotCalled"])
                    offset = 0
                    for field, bar, key in [("correct", "good", "correct"), ("unknown", "open", "unknown"),
                                            ("errors", "wrong", "wrong")]:
                        self.assertEqual(count(field), row[key])
                        rect = p.locator("#witness-" + bar)
                        self.assertAlmostEqual(float(rect.get_attribute("x")), offset * 1000 / row["questions"])
                        self.assertAlmostEqual(float(rect.get_attribute("width")), row[key] * 1000 / row["questions"])
                        offset += row[key]
                    self.assertEqual(offset, row["questions"])
                    self.assertTrue(p.locator("#witness-context").text_content())
                    self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 320)

    def test_notification_pairs(self):
        p = self.start("labor.html#alarme", width=375)
        p.locator('#alarme a[href="#weitergabe"]').click()
        p.locator("#handoff").wait_for(state="visible")
        selected = p.locator('#handoff input:checked')
        self.assertEqual(selected.input_value(), "299")
        self.assertEqual(p.locator("#second-order").inner_text(), "Kein neuer Auftrag")
        selected.press("ArrowRight")
        self.assertEqual(selected.input_value(), "300")
        self.assertEqual(p.locator("#second-order").inner_text(), "Neuer Auftrag")
        p.locator('#handoff input[value="299"]').check()
        p.select_option("#handoff-action", "refused")
        self.assertEqual(p.locator("#first-order").inner_text(), "Auftrag mit Fehler")
        self.assertEqual(p.locator("#second-order").inner_text(), "Kein neuer Auftrag")
        # Traverse all rendered combinations independently of the bundled lookup table.
        observed = p.evaluate("""() => {
            const node = key => document.getElementById(key);
            const results = [];
            for (const first of node('handoff-first').options)
              for (const key of node('handoff-key').options)
                for (const action of node('handoff-action').options) {
                  for (const option of [first, key, action]) {
                    option.selected = true;
                    option.parentElement.dispatchEvent(new Event('change', { bubbles: true }));
                  }
                  for (const gap of node('handoff').querySelectorAll('input')) {
                    gap.click();
                    results.push([first.value, key.value, action.value, Number(gap.value),
                        ...['first-loop','second-loop','first-order','second-order','handoff-result']
                            .map(k => node(k).textContent)]);
                  }
                }
            return results;
        }""")
        measured = json.loads((DOCS.parent / "Horizon/Results/H13.json").read_text())["pairs"]
        rows = {(r["first"], r["same"], r["action"], r["seconds"]): r for r in measured}
        self.assertEqual(len(observed), 160)
        for first, key, action, gap, left, right, order, next_order, result in observed:
            row = rows.pop((first, key == "same", action, gap))
            self.assertIn("Basalrate" if first == "basal" else "Bolus", left)
            self.assertIn("Bolus" if first == "basal" else "Basalrate", right)
            self.assertEqual(order, "Auftrag mit Fehler" if row["warnings"] else "Auftrag erteilt")
            self.assertEqual(next_order, "Kein neuer Auftrag" if row["secondHeld"] else "Neuer Auftrag")
            self.assertTrue(result.startswith("Ein Auftrag" if row["adds"] == 1 else "Zwei Aufträge"))
        self.assertFalse(rows)
        self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 375)

    def test_skipped_or_hidden(self):
        p = self.start("labor.html#fehlerort", width=320)
        p.locator('#fehlerort a[href="#zweige"]').click()
        p.locator("#branch-data").wait_for(state="visible")
        root = DOCS.parent / "Horizon/Results"
        h12, h14 = [json.loads((root / (code + ".json")).read_text()) for code in ("H12", "H14")]
        for label in ("H1", "H5"):
            p.select_option("#branch-data", label)
            for prefix, version in (("earlier", h12), ("later", h14)):
                row = version[label]["groups"]["hiddenCall"]
                self.assertIn(f" {row['runs']} ", p.locator("#branch-total").inner_text())
                offset = 0
                for field, bar, key in [("correct", "good", "correct"), ("unknown", "open", "unknown"),
                                        ("errors", "wrong", "wrong")]:
                    count = p.locator(f"#{prefix}-{field}").inner_text().split()[0]
                    self.assertEqual(int(count.replace(".", "")), row[key])
                    rect = p.locator(f"#{prefix}-{bar}")
                    self.assertAlmostEqual(float(rect.get_attribute("x")), offset * 1000 / row["questions"])
                    self.assertAlmostEqual(float(rect.get_attribute("width")), row[key] * 1000 / row["questions"])
                    offset += row[key]
                self.assertEqual(offset, row["questions"])
            corrupt = h14[label]["groups"]["falseSkip"]
            self.assertIn(f"{corrupt['wrongRuns']} von {corrupt['runs']}", p.locator("#branch-false").inner_text())
            self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 320)

    def test_independent_message_losses(self):
        p = self.start("labor.html#abschluss", width=375)
        p.locator('#abschluss a[href="#hinweis"]').click()
        p.locator("#ending").wait_for(state="visible")
        exit_box, report_box = p.locator("#ending-exit"), p.locator("#ending-report")
        self.assertFalse(exit_box.is_checked())
        self.assertTrue(report_box.is_checked())
        self.assertIn("Unbestätigter Hinweis", p.locator("#ending-note").inner_text())
        report_box.press("Space")
        self.assertFalse(report_box.is_checked())
        self.assertIn("Antwort offen", p.locator("#ending-bolus").inner_text())
        self.assertFalse(p.locator("#ending-note").is_visible())
        self.assertIn("schon geantwortet", p.locator("#ending-context").inner_text())
        controls = json.loads((DOCS.parent / "Horizon/Results/H16.json").read_text())["controls"]
        frames = p.evaluate("window.HorizonData.demo.endings")
        for label in ("H1", "H5"):
            p.select_option("#ending-data", label)
            for key, exit_ok, report_ok in (("intact", True, True), ("exit", False, True),
                                            ("report", True, False), ("both", False, False)):
                with self.subTest(label=label, key=key):
                    exit_box.set_checked(exit_ok)
                    report_box.set_checked(report_ok)
                    frame, row = frames[key], controls[label][key]
                    self.assertEqual(p.locator("#ending-headline").inner_text(), frame["headline"])
                    self.assertEqual(p.locator("#ending-note").text_content(), frame.get("caveat", ""))
                    self.assertEqual(p.locator("#ending dd").all_inner_texts(), frame["replies"])
                    self.assertTrue(p.locator("#ending-context").inner_text())
                    count = sum(row["uncertainty"].values())
                    self.assertIn(f"{count} von {row['runs']} Läufen aus {label}", p.locator("#ending-count").inner_text())
                    for target, name in (("earlier", "previousUncertainty"), ("later", "uncertainty")):
                        suffix = {"unassigned": "ohne Zuordnung erhalten", "right": "richtig zugeordnet",
                                  "lost": "verloren"}
                        result, = [k for k, v in row[name].items() if v > 0]
                        self.assertEqual(p.locator("#ending-" + target).inner_text(), f"{count} {suffix[result]}")
                    self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 375)

    def test_status_timeline(self):
        p = self.start("labor.html#zeitbezug", width=375)
        point = p.locator("#time-point")
        self.assertEqual(point.input_value(), "60")
        for expected in (61, 90, 91):
            p.locator("#time-forward").click()
            self.assertEqual(point.input_value(), str(expected))
        self.assertIn("gelb", p.locator("#time-color").inner_text())
        p.locator("#time-back").click()
        self.assertEqual(point.input_value(), "90")
        self.assertIn("grün", p.locator("#time-color").inner_text())
        point.press("End")
        self.assertTrue(p.locator("#time-forward").is_disabled())
        point.press("Home")
        self.assertTrue(p.locator("#time-back").is_disabled())
        point.press("ArrowRight")
        self.assertEqual(point.get_attribute("aria-valuetext"), "1 Sekunde seit Abschluss")
        p.select_option("#time-prior", "0")
        self.assertTrue(p.locator("#time-back").is_disabled())
        self.assertTrue(p.locator("#time-forward").is_disabled())
        measured = p.evaluate("""() => {
          const el = key => document.getElementById("time-" + key);
          const paths = {};
          for (const test of el("case").options) {
            el("case").value = test.value;
            el("case").dispatchEvent(new Event("change"));
            for (const prior of el("prior").options) {
              el("prior").value = prior.value;
              el("prior").dispatchEvent(new Event("change"));
              const changes = [];
              let previous;
              for (let t = 0; t <= 660; t++) {
                el("point").value = t;
                el("point").dispatchEvent(new Event("input"));
                if (el("readout").textContent !== String(t)) throw new Error("Time readout drift");
                const now = [el("ring").textContent, el("title").textContent, el("color").dataset.color];
                if (JSON.stringify(now) !== previous) changes.push([t, ...now]);
                previous = JSON.stringify(now);
              }
              paths[el("run").textContent] = {
                changes, origin: el("origin").textContent, error: el("error").textContent,
                replies: [el("basal").textContent, el("bolus").textContent]
              };
            }
          }
          return paths;
        }""")
        report = json.loads((DOCS.parent / "Horizon/Results/H18.json").read_text())
        phrases = p.evaluate("window.HorizonData.demo.phrases")
        self.assertEqual(len(measured), 8)
        for number, path in report["locales"]["de_DE"]["paths"].items():
            with self.subTest(case=number):
                row = measured[f"H1 · Fall {number}"]
                case = report["cases"][int(number) - 1]
                self.assertEqual(row["replies"], [phrases[c] for c in case["calls"]])
                self.assertIn({None: "Keine", "new": "08:59:59", "old": "08:56"}[case["visible"]], row["origin"])
                self.assertIn("ein Fehler separat" if case["error"] else "kein Fehler", row["error"])
                self.assertEqual(row["changes"], [
                    [s["start"], s["view"]["label"], s["view"]["sheet"]["title"], s["view"]["color"]]
                    for s in path["intervals"]])

    def test_error_sources_and_minute(self):
        p = self.start("labor.html#fehlerzeit", width=375)
        self.assertIn("09:01", p.locator("#error-before").inner_text())
        self.assertTrue(p.locator('input[name="sender"][value="driver"]').is_checked())
        p.locator('input[name="sender"][value="driver"]').press("ArrowRight")
        self.assertIn("manuellen Vorgang", p.locator("#error-origin").inner_text())
        results = DOCS.parent / "Horizon/Results"
        original, revised = [json.loads((results / name).read_text())["locales"]["de_DE"]
                             for name in ("H19-before.json", "H19.json")]
        self.assertEqual(len(revised["times"]), 12)
        for key, explanation in (("driver", "separat vom Gerät"), ("loop", "Überschrift passt"),
                                 ("manual", "manuellen Vorgang")):
            p.locator(f'input[name="sender"][value="{key}"]').check()
            for old, new in zip(original["times"], revised["times"], strict=True):
                with self.subTest(source=key, sent=old["sent"], delay=old["delay"]):
                    p.select_option("#error-send", str(old["sent"]))
                    p.select_option("#error-delay", str(old["delay"]))
                    detail = original["examples"][key]
                    self.assertEqual(p.locator(".error-pair p").all_text_contents(),
                                     [old["heading"], detail, new["heading"], detail])
                    self.assertIn(explanation, p.locator("#error-origin").inner_text())
                    clue = ("zusammen" if old["delay"] == 0 else
                            "bleibt gleich" if old["sameMinute"] else "geändert")
                    self.assertIn(clue, p.locator("#error-minute").inner_text())
                    self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 375)

    def test_mobile_menu_and_local_anchors(self):
        p = self.start(width=360)
        toggle = p.locator(".menu-button")
        toggle.press("Enter")
        self.assertTrue(p.locator("#nav").is_visible())
        p.keyboard.press("Tab")
        self.assertEqual(p.evaluate("document.activeElement.hash"), "#demo")
        p.keyboard.press("Escape")
        self.assertTrue(toggle.evaluate("t=>t===document.activeElement"))
        toggle.press("Space")
        p.keyboard.press("Tab")
        p.keyboard.press("Enter")
        self.assertFalse(p.locator("#nav").is_visible())
        self.assertEqual(urlsplit(p.url).fragment, "demo")
        self.assertTrue(p.evaluate("""() => [...document.querySelectorAll('a[href^="#"]')].every(a =>
                  document.getElementById(a.hash.slice(1)))"""))

    def test_without_scripting(self):
        p = self.start(javascript=False, width=360)
        self.assertTrue(p.locator("noscript p").is_visible())
        self.assertTrue(p.locator("#nav").is_visible())
        self.assertFalse(p.locator(".case-picker").is_visible())
        self.assertEqual(p.locator("progress").count(), 4)
        self.assertIn("kein", p.locator("#bolus").inner_text().lower())
        # If JavaScript is unavailable the first demonstration must still be accurate.
        selector = ("#old-label,#old-status p,#release-label,#release-title,#horizon-step,.reply strong,"
                    "#caveat,#details p,#demo-takeaway,#boundary,#source-note")
        self.assertTrue(p.locator("#caveat").is_visible())
        static = p.locator(selector).all_text_contents()
        self.assertEqual(self.errors, [])
        p = self.start(width=360)
        self.assertEqual(static, p.locator(selector).all_text_contents())

    def test_lab_static_case_matches_default(self):
        selector = "#case-name,#case-plan,#possible,#peer-numbers,#answers td"
        p = self.start("labor.html", javascript=False, width=320)
        self.assertTrue(p.locator("noscript p").is_visible())
        self.assertFalse(p.locator(".board").is_visible())
        static = p.locator(selector).all_text_contents()
        self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 320)
        self.assertEqual(self.errors, [])
        p = self.start("labor.html", width=320)
        self.assertEqual(static, p.locator(selector).all_text_contents())

    def test_delayed_data_does_not_show_the_wrong_case(self):
        p = self.start(width=375)
        paths = (("labor.html?fall=46#fall", "#case-id", "Fall 46"),
                 ("index.html?fall=bolus#demo", "#bolus strong", "Abgabe laut Treiber ungewiss"))
        for path, target, result in paths:
            with self.subTest(path=path):
                held = []
                p.route("**/assets/data.js", lambda route: held.append(route))
                p.goto(self.base + path, wait_until="commit")
                p.locator(target).wait_for(state="attached")
                self.assertEqual(len(held), 1)
                self.assertFalse(p.locator(target).is_visible())
                held[0].continue_()
                p.wait_for_load_state()
                self.assertTrue(p.locator(target).is_visible())
                self.assertEqual(p.locator(target).inner_text(), result)
                p.unroute("**/assets/data.js")
        # A missing data object still allows a clearly identified fallback.
        p.route("**/assets/data.js", lambda route: route.fulfill(status=200, content_type="text/javascript", body=""))
        p.goto(self.base + "labor.html?fall=46#fall")
        self.assertIn("Daten fehlen", p.locator("#layer-copy").inner_text())
        self.assertEqual(p.locator("#case-id").inner_text(), "Fall 48")
        self.assertTrue(p.locator("#case-id").is_visible())
        self.assertFalse(p.locator("#peer-controls").is_visible())

    def test_switch_matched_cases_and_open_exact_links(self):
        p = self.start("index.html?fall=basal#demo", width=375)
        p.locator("#example-case").click()
        p.wait_for_load_state()
        self.assertEqual(p.locator("#case-id").inner_text(), "Fall 46")
        self.assertEqual(p.locator("#time-run").text_content(), "H1 · Fall 46")
        peer = p.locator('#peer-controls [aria-label^="Fall 48 "]')
        peer.press("Enter")
        self.assertTrue(peer.evaluate("el => el === document.activeElement"))
        self.assertEqual(peer.get_attribute("aria-pressed"), "true")
        self.assertEqual(p.locator("#case-id").inner_text(), "Fall 48")
        self.assertIn("Ungewissheit beim Bolus", p.locator("#case-name").inner_text())
        self.assertEqual(p.locator("#prior [aria-pressed=true]").inner_text(), "48")
        p.select_option("#layer", "extended")
        self.assertEqual(p.locator("#peer-controls button").all_text_contents(), ["46", "48"])
        p.locator("#peer-controls button").first.press("Space")
        p.locator("#case-link").click()
        p.wait_for_load_state()
        self.assertEqual(p.locator("#case-id").inner_text(), "Fall 46")
        self.assertEqual(p.locator("#layer").input_value(), "extended")
        self.assertIn("Erweiterte Daten", p.locator("#layer-name").inner_text())
        self.assertEqual(p.locator("#layer + .selected-value").inner_text(), "Erweiterte Daten")
        p.locator('.lab-topics [href="#zeitbezug"]').click()
        p.locator("#clocks").wait_for(state="visible")
        self.assertEqual(p.locator("#time-run").inner_text(), "H1 · Fall 46")
        p.goto(self.base + "labor.html?fall=24&sicht=protokoll#zeitbezug")
        self.assertEqual(p.locator("#time-run").inner_text(), "H1 · Fall 24")
        self.assertEqual(p.locator("#layer").input_value(), "extendedWithLog")
        self.assertFalse(p.locator("#peer-controls").is_visible())
        for invalid in ("49", "0", "constructor", "3e1"):
            p.goto(self.base + "labor.html?fall=" + invalid + "&sicht=erweitert#fall")
            self.assertEqual(p.locator("#case-id").inner_text(), "Fall 48")
            self.assertEqual(p.locator("#layer").input_value(), "status")
            self.assertEqual(p.evaluate("document.documentElement.scrollWidth"), 375)

    def test_equivalence_classes_and_download(self):
        p = self.start("labor.html")
        self.assertEqual(p.locator(".tiles button").count(), 48)
        rows = p.evaluate("window.HorizonData.cases")
        scores = p.evaluate("window.HorizonData.primary")
        labels = {None: "Offen", "notCalled": "Kein Aufruf", "returned": "Ohne Fehler",
                  "uncertainDelivery": "Ungewiss", "error": "Fehler"}
        for layer in ("status", "extended", "extendedWithLog"):
            p.select_option("#layer", layer)
            samples = p.evaluate("""() => [...document.querySelectorAll('.tiles button')].map(button => {
              button.click();
              return {
                peers: [...document.querySelectorAll('.tiles button.peer')].map(el=>Number(el.textContent)),
                selected: [...document.querySelectorAll('.tiles button[aria-pressed=true]')].map(el=>Number(el.textContent)),
                alternatives: [...document.querySelectorAll('#peer-controls button')].map(el=>Number(el.textContent)),
                link: document.querySelector('#case-link').getAttribute("href"),
                responses: [...document.querySelectorAll('#answers td')].map(el=>el.textContent)
              };
            })""")
            correct = 0
            for n, (row, sample) in enumerate(zip(rows, samples, strict=True), 1):
                group = [i for i, peer in enumerate(rows, 1) if peer["groups"][layer] == row["groups"][layer]]
                self.assertEqual(sample["selected"], [n])
                self.assertEqual(sample["peers"], [i for i in group if i != n])
                self.assertEqual(sample["alternatives"], group if len(group) > 1 else [])
                view = {"status": "status", "extended": "erweitert", "extendedWithLog": "protokoll"}[layer]
                self.assertEqual(sample["link"], f"labor.html?fall={n}&sicht={view}#fall")
                answers = []
                for column in range(2):
                    options = {rows[i-1]["truth"][column] for i in group}
                    answers.append(next(iter(options)) if len(options) == 1 else None)
                self.assertEqual(answers, row[layer])
                correct += sum(answer is not None for answer in answers)
                expected = answers + row["horizon"] + row["truth"]
                self.assertEqual(sample["responses"], [labels[reply] for reply in expected])
            self.assertEqual(correct, scores[layer]["correct"])
        with p.expect_download() as save:
            p.locator("#download").click()
        downloaded = json.loads(save.value.path().read_text())
        self.assertEqual(downloaded["cases"], rows)
        self.assertEqual(downloaded["scores"], scores)

    def test_lab_keyboard_and_sizes(self):
        p = self.start("labor.html")
        p.locator("#prior [aria-pressed=true]").focus()
        for key, result in [("ArrowLeft",47), ("ArrowUp",41), ("Home",25), ("ArrowDown",31), ("End",48)]:
            p.keyboard.press(key)
            self.assertEqual(p.locator("#case-id").inner_text(), f"Fall {result}")
            self.assertEqual(p.evaluate("Number(document.activeElement.textContent)"), result)
            self.assertEqual(p.locator('.tiles button[tabindex="0"]').count(), 2)
        p.locator("details").evaluate_all("ds => ds.forEach(d => d.open = true)")
        self.check_layout(p)

    @unittest.skipUnless(AXE, "set AXE_PATH to the local axe-core JS file")
    def test_lab_accessibility(self):
        p = self.start("labor.html")
        self.check_axe()
        p.locator("details").evaluate_all("ds => ds.forEach(d => d.open = true)")
        p.set_viewport_size({"width": 320, "height": 800})
        self.check_axe()

    @unittest.skipUnless(AXE, "set AXE_PATH to the local axe-core JS file")
    def test_automated_accessibility(self):
        p = self.start()
        self.check_axe()
        p.select_option("#other-case", "separate")
        p.locator('#ring-controls input[value="horizon"]').check()
        p.select_option("#ring-lang", "en_US")
        p.locator("details").evaluate_all("ds => ds.forEach(d => d.open = true)")
        p.set_viewport_size({"width": 360, "height": 800})
        self.check_axe()
        p.locator(".menu-button").click()
        self.check_axe()


if __name__ == "__main__":
    unittest.main(verbosity=2)
