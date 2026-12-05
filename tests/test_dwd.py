"""0.16.0: DWD-Quellenvermerk beim Wetter (App, PDF, Druck). Vorher: sh /home/claude/work/up.sh. Aufruf: python3 -I tests/test_dwd.py"""
import json
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
NOTE = "Datenbasis: Deutscher Wetterdienst, eigene Bearbeitung (zusammengefasst und gerundet)"
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}, permissions=["geolocation"], geolocation={"latitude": 52.5, "longitude": 13.4}, accept_downloads=True)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "DWD"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
    pg.get_by_text("DWD").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(800)
    pg.evaluate("(()=>{S.settings.wetter=true;render()})()"); pg.wait_for_timeout(300)
    day = pg.evaluate("S.reports[0].date")
    rows = [{"timestamp": "%sT%02d:00:00+01:00" % (day, h), "source_id": 1, "temperature": 5 + h / 4, "wind_speed": 12, "cloud_cover": 20, "precipitation": 0, "condition": "dry"} for h in range(24)]
    pg.route("https://api.brightsky.dev/**", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps({"weather": rows})))
    sec = pg.locator("details.sec", has_text="Wetter").first; sec.locator("summary").click(); pg.wait_for_timeout(400)
    note = lambda: pg.evaluate("(()=>{const e=[...document.querySelectorAll('p.muted')].find(x=>x.textContent.includes('Datenbasis'));return e&&getComputedStyle(e).display!=='none'?e.textContent:''})()")
    check("Neuer Bericht: kein Vermerk", note() == "", note())
    pg.locator("input[aria-label='Wind']").fill("schwach"); pg.locator("input[aria-label='Temperatur max']").fill("12"); pg.wait_for_timeout(200)
    check("Handeingabe: kein Vermerk", note() == "", note())
    pg.evaluate("window.__t=[]; if(!PdfDoc.prototype.__w){const o=PdfDoc.prototype.text; PdfDoc.prototype.text=function(s,...a){__t.push(s); return o.call(this,s,...a)}; PdfDoc.prototype.__w=1} void 0")
    pg.evaluate("buildReportPdf(S.reports[0], S.projects[0])"); pg.wait_for_timeout(1500)
    check("PDF bei Handeingabe: ohne Vermerk", not any(NOTE in t for t in pg.evaluate("__t")))
    check("Druck bei Handeingabe: ohne Vermerk", "Datenbasis" not in pg.evaluate("reportHTML(S.reports[0], S.projects[0])"))
    pg.get_by_role("button", name="Wetter online abrufen").click(); pg.locator(".modal:not(.closing)").get_by_role("button", name="Abrufen").click()
    for _ in range(80):
        if note(): break
        pg.wait_for_timeout(100)
    check("Nach Abruf: Vermerk steht unter den Wetterwerten", NOTE in note(), note())
    check("Vermerk beginnt mit 'Wetterdaten'", note().startswith("Wetterdaten"), note())
    pg.locator("input[aria-label='Temperatur max']").fill("55"); pg.wait_for_timeout(200)
    check("In der App: Wert von Hand geändert, Vermerk verschwindet sofort", note() == "", note())
    pg.get_by_role("button", name="Wetter online abrufen").click(); pg.locator(".modal:not(.closing)").get_by_role("button", name="Abrufen").click()
    for _ in range(80):
        if note(): break
        pg.wait_for_timeout(100)
    check("Erneuter Abruf: Vermerk wieder da", NOTE in note(), note())
    # ---------- Negative Temperaturen von Hand (±-Knopf) ----------
    sec_ = pg.locator("details.sec", has_text="Wetter").first
    tmin = sec_.locator("input[aria-label='Temperatur min']"); tmax = sec_.locator("input[aria-label='Temperatur max']")
    pm = lambda lab: sec_.locator("button[aria-label^='Vorzeichen']").nth(0 if lab == "min" else 1)
    check("±-Knopf ist mindestens 48 px groß (Handschuhe)", pm("min").bounding_box()["width"] >= 47.5 and pm("min").bounding_box()["height"] >= 47.5, pm("min").bounding_box())
    tmin.fill(""); pm("min").click(); tmin.type("3")
    check("± dann 3 ergibt -3", tmin.input_value() == "-3", tmin.input_value())
    check("Wert ist gespeichert (-3)", pg.evaluate("S.reports[0].weather.tmin") == "-3", pg.evaluate("S.reports[0].weather.tmin"))
    pm("min").click(); check("± nochmal macht das Minus wieder weg", tmin.input_value() == "3", tmin.input_value())
    tmax.fill("-1,5"); check("Eintippen von -1,5 geht", tmax.input_value() == "-1,5", tmax.input_value())
    tmax.fill("a-b2x"); check("Buchstaben werden ausgefiltert", tmax.input_value() == "-2", tmax.input_value())
    tmax.fill(""); pm("max").click(); tmax.blur(); pg.wait_for_timeout(200)
    check("Nur ein Minus ohne Zahl wird zu leer", tmax.input_value() == "" and pg.evaluate("S.reports[0].weather.tmax") == "", tmax.input_value())
    tmin.fill("-4"); tmax.fill("2"); pg.wait_for_timeout(200)
    check("Anzeige: -4 bis 2 °C", "-4 bis 2 °C" in pg.evaluate("wLabel(S.reports[0].weather)"), pg.evaluate("wLabel(S.reports[0].weather)"))
    pg.get_by_role("button", name="Wetter online abrufen").click(); pg.locator(".modal:not(.closing)").get_by_role("button", name="Abrufen").click()
    for _ in range(80):
        if note(): break
        pg.wait_for_timeout(100)
    pg.wait_for_timeout(1500)  # Speichern abwarten
    pg.reload(); pg.wait_for_selector("text=Baustellen"); pg.get_by_text("DWD").first.click(); pg.wait_for_selector("text=Berichte (1)"); pg.locator(".card, li, button", has_text=day[-2:]).first.click() if False else None
    pg.evaluate("go2('report', S.reports[0].id)") if False else None
    # PDF und Druck mit Markierung
    pg.evaluate("window.__t=[]; if(!PdfDoc.prototype.__w){const o=PdfDoc.prototype.text; PdfDoc.prototype.text=function(s,...a){__t.push(s); return o.call(this,s,...a)}; PdfDoc.prototype.__w=1} void 0")
    pg.evaluate("buildReportPdf(S.reports[0], S.projects[0])"); pg.wait_for_timeout(1500)
    check("PDF: Vermerk steht drin", any(NOTE in t for t in pg.evaluate("__t")), pg.evaluate("__t.slice(0,30)"))
    check("Druck: Vermerk steht drin", NOTE in pg.evaluate("reportHTML(S.reports[0], S.projects[0])"))
    check("Markierung gespeichert (überlebt Neuladen)", pg.evaluate("Object.keys(S.reports[0].weather.dwd||{}).length") >= 3, pg.evaluate("JSON.stringify(S.reports[0].weather)"))
    # Handänderung: Vermerk weg
    pg.go_back() if False else None
    pg.evaluate("S.reports[0].weather.tmax='99'")
    check("Nach Handänderung (Daten): kein Vermerk in Druck", "Datenbasis" not in pg.evaluate("reportHTML(S.reports[0], S.projects[0])"))
    pg.evaluate("window.__t=[]"); pg.evaluate("buildReportPdf(S.reports[0], S.projects[0])"); pg.wait_for_timeout(1500)
    check("Nach Handänderung: kein Vermerk im PDF", not any(NOTE in t for t in pg.evaluate("__t")))
    pg.evaluate("S.reports[0].weather.tmax=S.reports[0].weather.dwd.tmax")
    check("Wert zurückgesetzt: Vermerk wieder da", NOTE in pg.evaluate("reportHTML(S.reports[0], S.projects[0])"))
    pg.evaluate("S.reports[0].hidden={wetter:true}")
    check("Wetter-Block im Bericht ausgeblendet: kein Vermerk", "Datenbasis" not in pg.evaluate("reportHTML(S.reports[0], S.projects[0])"))
    # ---------- Excel und CSV ----------
    ex = pg.evaluate("excelSheets()[0].rows"); check("Excel: Spalte 'Wetterdaten-Quelle' am Ende", ex[0][-1] == "Wetterdaten-Quelle", ex[0])
    pg.evaluate("S.reports[0].weather.tmax='8'"); ex = pg.evaluate("excelSheets()[0].rows"); check("Excel: Handwerte ohne Quelle", ex[1][-1] == "", ex[1])
    pg.evaluate("(()=>{const w=S.reports[0].weather; w.dwd={tmin:w.tmin,tmax:w.tmax}})()")
    ex = pg.evaluate("excelSheets()[0].rows"); check("Excel: DWD-Wert mit Vermerk", ex[1][-1] == NOTE, ex[1])
    pg.evaluate("S.reports[0].weather.tmax='7'"); ex = pg.evaluate("excelSheets()[0].rows"); check("Excel: Handänderung, Vermerk weg", ex[1][-1] == "", ex[1])
    pg.evaluate("S.reports[0].weather.tmax=S.reports[0].weather.dwd.tmax")
    with pg.expect_download() as dl:
        pg.evaluate("exportCSV(S.projects[0])")
    csv = open(dl.value.path(), encoding="utf-8").read().replace("\ufeff", "").split("\n")
    check("CSV: Spalte 'Wetterdaten-Quelle' und Vermerk in der Zeile", csv[0].endswith("Wetterdaten-Quelle") and csv[1].endswith(NOTE), csv[:2])
    check("Keine JavaScript-Fehler", not errs, errs)
    b.close()
print("\nALLES GUT" if ok else "\nFEHLER")
