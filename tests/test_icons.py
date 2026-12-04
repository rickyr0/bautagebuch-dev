"""Runde 5: Icons blenden ineinander über (Auge, Kopieren -> Haken), Hinweise im Meldungs-Stil.
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_icons.py"""
import sys, os, re
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
def run(reduce):
    tag = "[reduziert] " if reduce else ""
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce" if reduce else "no-preference", permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
        pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Icons"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
        pg.get_by_text("Icons").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(800)
        # Auge
        eye = pg.locator("button.eye").first
        check(tag + "Auge: genau ein Symbol im Ruhezustand", eye.locator(".ic").count() == 1)
        paths0 = eye.evaluate("e => e.querySelectorAll('path').length")
        eye.click(); pg.wait_for_timeout(60)
        n = eye.locator(".ic").count(); both = pg.evaluate("(()=>{const e=document.querySelector('button.eye');return [e.querySelectorAll('.ic.out').length, e.querySelectorAll('.ic.in').length]})()")
        if reduce: check(tag + "Auge: Wechsel sofort ohne Überblendung", n == 1, n)
        else: check("Auge: alt und neu überblenden gleichzeitig (1 raus, 1 rein)", both == [1, 1], both)
        pg.wait_for_timeout(350); check(tag + "Auge: danach nur noch das neue Symbol", eye.locator(".ic").count() == 1)
        check(tag + "Auge: Symbol hat gewechselt (durchgestrichen)", eye.evaluate("e => e.querySelectorAll('path').length") != paths0)
        check(tag + "Auge: Beschriftung für Screenreader passt", "einblenden" in (eye.get_attribute("aria-label") or ""))
        eye.click(); pg.wait_for_timeout(400); check(tag + "Auge: zurück zum offenen Auge", eye.evaluate("e => e.querySelectorAll('path').length") == paths0 and eye.locator(".ic").count() == 1)
        # Kopier-Knopf
        pg.evaluate("(()=>{makeRecovery(); return 0})()"); pg.wait_for_selector(".copybtn", timeout=5000); pg.wait_for_timeout(400)
        cb = pg.locator(".copybtn"); check(tag + "Kopieren: Symbol 'Kopieren' (zwei Rechtecke) und Text", cb.locator("rect").count() == 1 and "Kopieren" in cb.inner_text() and "Kopiert" not in cb.inner_text())
        cb.click(); pg.wait_for_timeout(70)
        two = cb.locator(".ic").count()
        if reduce: check(tag + "Kopieren: Wechsel sofort", two == 1, two)
        else: check("Kopieren: Symbole blenden ineinander über", two == 2, two)
        pg.wait_for_timeout(350)
        check(tag + "Kopieren -> Haken, Text 'Kopiert'", cb.locator("rect").count() == 0 and cb.locator("path").count() == 1 and "Kopiert" in cb.inner_text(), cb.inner_text())
        if not reduce: check("Kopieren: Knopf pulsiert einmal", pg.evaluate("document.querySelector('.copybtn').classList.contains('pulse')"))
        check(tag + "Kopieren: Zwischenablage enthält den Code", re.fullmatch(r"[A-Z0-9\- ]{8,}", pg.evaluate("navigator.clipboard.readText()").strip() or "x") is not None)
        pg.wait_for_timeout(2400); check(tag + "Kopieren: nach ca. 2 s wieder Kopieren mit Kopier-Symbol", cb.locator("rect").count() == 1 and "Kopieren" in cb.inner_text() and "Kopiert" not in cb.inner_text() and cb.locator(".ic").count() == 1)
        # Hinweise im Meldungs-Stil
        pg.evaluate("toast('Bitte erst unterschreiben', 'hint')")
        check(tag + "Hinweis: orange Ausrufezeichen-Meldung", pg.locator(".toast.hint .ckicon.hint").count() == 1 and pg.locator(".toast.ok,.toast.warn").count() == 0)
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app.js"), encoding="utf-8").read()
        plain = re.findall(r'toast\("(?:Bitte |Die PIN braucht|Die beiden |Das Passwort braucht|Kein früherer|Alle Mängel dieses)[^;]*?\);', src)
        check(tag + f"Alle {len(plain)} Hinweise im Code sind Hinweis-Meldungen", len(plain) >= 9 and all('"hint"' in x for x in plain), [x for x in plain if '"hint"' not in x])
        check(tag + "Keine JavaScript-Fehler", not errs, errs)
        pg.evaluate("indexedDB.deleteDatabase('bautagebuch-dev')"); b.close()
run(False); run(True)
print("\nALLES GUT" if ok else "\nES GIBT FEHLER"); sys.exit(0 if ok else 1)
