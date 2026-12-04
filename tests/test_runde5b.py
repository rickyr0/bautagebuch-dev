"""Runde 5b: Kopier-Knopf in einer Zeile mit 'Habe ich gesichert', kein Toast; Pfeile gleich gross, rechts, drehen weich; Auge-Hinweis im Hint-Stil.
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_runde5b.py"""
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page()
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Pfeil"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
    pg.get_by_text("Pfeil").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(800)
    # Pfeile
    info = pg.evaluate("""(()=>[...document.querySelectorAll('details.sec>summary')].map(s=>{const a=getComputedStyle(s,'::after');const r=s.getBoundingClientRect();return [s.querySelector('.st').textContent,a.width,a.height,a.marginLeft,a.marginRight]}))()""")
    print(info)
    check("alle Pfeile gleich gross", len({(i[1], i[2]) for i in info}) == 1)
    # rechte Kante des Pfeils: Position ueber Summary-Breite und padding pruefen via Screenshot-Pixel nicht noetig: Pfeilbox rechts = Summary rechts - padding - margin-right
    pg.screenshot(path="/tmp/report.png")
    # Weiche Drehung
    d = pg.locator("details.sec").first; s = d.locator("summary")
    t0 = pg.evaluate("getComputedStyle(document.querySelector('details.sec>summary'),'::after').transform")
    s.click(); pg.wait_for_timeout(90); tm = pg.evaluate("getComputedStyle(document.querySelector('details.sec>summary'),'::after').transform"); pg.wait_for_timeout(400); t1 = pg.evaluate("getComputedStyle(document.querySelector('details.sec>summary'),'::after').transform")
    check("Pfeil dreht weich (Zwischenstand != Anfang und != Ende)", tm not in (t0, t1) and t0 != t1, (t0, tm, t1))
    pg.screenshot(path="/tmp/report_open.png")
    # Auge-Hinweis
    pg.locator("button.eye").first.click(); pg.wait_for_timeout(300)
    check("Auge: Hinweis im Hint-Stil", pg.locator(".toast .ckicon.hint").count() == 1 or pg.locator(".toast.hint").count() == 1, pg.locator(".toast").first.get_attribute("class"))
    # Kopieren
    pg.evaluate("(()=>{makeRecovery(); return 0})()"); pg.wait_for_selector(".copybtn", timeout=5000); pg.wait_for_timeout(400)
    cb = pg.locator(".copybtn"); ok_btn = pg.locator(".modal .acts .primary")
    bc, bo = cb.bounding_box(), ok_btn.bounding_box()
    check("Kopieren-Knopf links vom 'Habe ich gesichert' in einer Zeile", bc["x"] < bo["x"] and abs(bc["y"] - bo["y"]) < 3 and bc["x"] + bc["width"] <= bo["x"], (bc, bo))
    pg.screenshot(path="/tmp/rec1.png")
    cb.click(); pg.wait_for_timeout(500)
    check("Kein extra 'Code kopiert'-Hinweis", pg.locator(".toast", has_text="Code kopiert").count() == 0)
    bc2 = cb.bounding_box(); check("Knopf bleibt an gleicher Stelle/Breite beim Wechsel", abs(bc2["x"] - bc["x"]) < 3 and abs(bc2["width"] - bc["width"]) < 8, (bc, bc2))
    pg.screenshot(path="/tmp/rec2.png")
    b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
