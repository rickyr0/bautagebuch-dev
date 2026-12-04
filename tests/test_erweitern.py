"""Runde 8: Element erweitern. Seite und Dialog wachsen aus dem angetippten Eintrag.
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_erweitern.py"""
import re
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
def run(b, reduce):
    tag = "[reduziert] " if reduce else ""
    ctx = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce" if reduce else "no-preference"); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Wachs"); pg.fill("#pf-adresse", "Weg 1, Köln"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
    card = pg.locator("button.list-item", has_text="Wachs").first; bb = card.bounding_box()
    pg.mouse.click(bb["x"] + 40, bb["y"] + bb["height"] / 2); pg.wait_for_timeout(60)
    anims = pg.evaluate("document.getElementById('app').getAnimations().length"); snap = pg.evaluate("document.querySelectorAll('.swl.prev').length")
    if reduce: check(tag + "Baustelle öffnen: keine Animation", anims == 0 and snap == 0, (anims, snap))
    else:
        kf = pg.evaluate("document.getElementById('app').getAnimations()[0].effect.getKeyframes()[0].clipPath")
        nums = [float(x) for x in re.findall(r"[\d.]+(?=px)", kf.split("round")[0])]
        check("Baustelle öffnen: Seite wächst (Maske startet beim angetippten Eintrag)", anims >= 1 and abs(nums[0] - bb["y"]) < 3, (kf, bb))
        check("Altes Bild bleibt darunter stehen und blendet aus", snap == 1, snap)
    pg.wait_for_selector("text=Berichte (0)"); pg.wait_for_timeout(700)
    check(tag + "Danach alles aufgeräumt (keine Maske, kein Altbild)", pg.evaluate("document.getElementById('app').getAnimations().length") == 0 and pg.locator(".swl").count() == 0 and pg.evaluate("getComputedStyle(document.getElementById('app')).clipPath") == "none")
    # Zurück-Pfeil: weiterhin Slide, kein Maskenwachstum
    pg.locator("header.top button.back[aria-label=Zurück]").click(); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(700)
    check(tag + "Zurück: Startseite sichtbar", "Wachs" in pg.inner_text("#app"))
    # Dialog aus Adress-Knopf
    card = pg.locator("button.list-item", has_text="Wachs").first; card.click(); pg.wait_for_selector("text=Berichte (0)"); pg.wait_for_timeout(700)
    ml = pg.locator("button.maplink"); mb = ml.bounding_box(); pg.mouse.click(mb["x"] + 30, mb["y"] + mb["height"] / 2); pg.wait_for_selector(".modal .box"); pg.wait_for_timeout(40)
    grow = pg.evaluate("document.querySelector('.modal').classList.contains('grow')"); n = pg.evaluate("document.querySelector('.modal .box').getAnimations().length")
    if reduce: check(tag + "Dialog: ohne Wachsen", not grow)
    else: check("Dialog wächst aus dem angetippten Eintrag (grow + Animation)", grow and n >= 1, (grow, n))
    pg.wait_for_timeout(500)
    pg.locator(".modal:not(.closing)").get_by_role("button", name="Abbrechen").click(); pg.wait_for_timeout(400)
    check(tag + "Dialog schließt normal", pg.locator(".modal:not(.closing)").count() == 0)
    check(tag + "keine JavaScript-Fehler", not errs, errs); ctx.close()
with sync_playwright() as p:
    b = p.chromium.launch(); run(b, False); run(b, True); b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
