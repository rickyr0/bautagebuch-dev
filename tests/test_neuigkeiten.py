"""0.16.3: Karte „Neuigkeiten“ wird einmal erzwungen, wenn das Gerät Daten, aber keine gemerkte Version hat (Update von 1.9.1).
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_neuigkeiten.py"""
import sys
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(1500)
    check("Frisch installiert (keine Daten): keine Karte, Version wird gemerkt", pg.locator(".news").count() == 0 and pg.evaluate("S.settings.seenVersion === VERSION"))
    # Baustelle anlegen = Gerät hat Daten
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Altbau"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
    # Zustand wie nach Update von 1.9.1: keine gemerkte Version
    pg.evaluate("(()=>{delete S.settings.seenVersion; saveSettings(); return 0})()"); pg.wait_for_timeout(1500)
    pg.reload(); pg.wait_for_selector("text=Altbau"); pg.wait_for_timeout(1000)
    check("Gerät mit Daten, ohne gemerkte Version: Karte 'Neu in Version' erscheint", "Neu in Version" in (pg.inner_text(".news") if pg.locator(".news").count() else ""), pg.locator(".news").count())
    check("Karte zeigt die Liste", pg.locator(".news li").count() >= 1)
    pg.get_by_role("button", name="Verstanden").click(); pg.wait_for_timeout(600)
    check("Verstanden: Karte weg, Version gemerkt", pg.locator(".news").count() == 0 and pg.evaluate("S.settings.seenVersion === VERSION"))
    pg.wait_for_timeout(1500); pg.reload(); pg.wait_for_selector("text=Altbau"); pg.wait_for_timeout(1000)
    check("Nach Neuladen: Karte kommt nicht wieder (nur einmal)", pg.locator(".news").count() == 0)
    check("Keine JavaScript-Fehler", not errs, errs)
    pg.evaluate("indexedDB.deleteDatabase('bautagebuch-dev')"); b.close()
print("\nALLES GUT" if ok else "\nES GIBT FEHLER"); sys.exit(0 if ok else 1)
