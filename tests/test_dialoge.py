"""Runde 2: Dialoge dimmen den Hintergrund, schließen sanft, reagieren sofort, respektieren 'Bewegung reduzieren'.
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_dialoge.py"""
import sys, time
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
def run(reduce):
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce" if reduce else "no-preference"); pg = ctx.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
        tag = "[reduziert] " if reduce else ""
        t0 = time.time(); pg.get_by_text("+ Neue Baustelle").click(); pg.wait_for_selector(".modal .box", state="attached"); dt = (time.time() - t0) * 1000
        check(tag + f"Dialog erscheint sofort ({dt:.0f} ms, Grenze 400)", dt < 400)
        pg.wait_for_timeout(500)
        st = pg.evaluate("(()=>{const m=document.querySelector('.modal'),c=getComputedStyle(m),b=getComputedStyle(m.querySelector('.box'));return {bg:c.backgroundColor,blur:c.backdropFilter||c.webkitBackdropFilter,op:b.opacity,tr:b.transform}})()")
        check(tag + "Hintergrund abgedunkelt", st["bg"].replace(" ", "") == "rgba(0,0,0,0.55)", st)
        check(tag + "Hintergrund unscharf (Endzustand)", "blur(5px)" in st["blur"], st)
        check(tag + "Dialog nach dem Öffnen voll sichtbar und ohne Verschiebung", st["op"] == "1" and st["tr"] in ("none", "matrix(1, 0, 0, 1, 0, 0)"), st)
        pg.locator(".modal").get_by_role("button", name="Abbrechen").click(); pg.wait_for_timeout(40)
        n = pg.evaluate("[document.querySelectorAll('.modal').length, document.querySelectorAll('.modal.closing').length]")
        if reduce: check(tag + "Dialog verschwindet sofort (keine Animation)", n[0] == 0, n)
        else: check("Dialog blendet aus (noch da, Klasse closing)", n == [1, 1], n)
        pg.wait_for_timeout(400); check(tag + "Dialog danach wirklich entfernt", pg.locator(".modal").count() == 0)
        # schnell zweimal tippen: darf nichts doppelt auslösen
        pg.get_by_text("+ Neue Baustelle").click(); pg.wait_for_selector(".modal .box")
        pg.locator(".modal").get_by_role("button", name="Abbrechen").dblclick(); pg.wait_for_timeout(500)
        check(tag + "Doppeltipp auf Abbrechen: sauber geschlossen", pg.locator(".modal").count() == 0 and not errs, errs)
        # Sperren schließt offene Dialoge sofort (auch ohne Animation)
        pg.get_by_text("+ Neue Baustelle").click(); pg.wait_for_selector(".modal .box"); pg.wait_for_timeout(300)
        left = pg.evaluate("(()=>{S.settings.pin='x';lockNow();return document.querySelectorAll('.modal').length})()")
        check(tag + "Beim Sperren sofort kein Dialog mehr sichtbar", left == 0, left)
        check(tag + "Keine JavaScript-Fehler", not errs, errs)
        pg.evaluate("indexedDB.deleteDatabase('bautagebuch-dev')"); b.close()
run(False); run(True)
print("\nALLES GUT" if ok else "\nES GIBT FEHLER"); sys.exit(0 if ok else 1)
