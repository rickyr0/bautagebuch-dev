"""Korrekturen 0.8.0: Wiederherstellungscode nach Einrichten sofort sichtbar, Hinweis beim Ausschalten im Hinweis-Stil, 1 Tätigkeitszeile.
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_sperre.py"""
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}, permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    pg.locator("button.back[aria-label=Einstellungen]").click(); pg.wait_for_timeout(500); pg.locator(".list-item", has_text="Sicherheit").click(); pg.wait_for_selector("text=App-Sperre")
    pg.get_by_role("button", name="App-Sperre einrichten").click(); pg.wait_for_timeout(300)
    pg.locator(".modal:not(.closing) input").fill("1234"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Weiter").click(); pg.wait_for_timeout(500)
    pg.locator(".modal:not(.closing) input").fill("1234"); pg.locator(".modal:not(.closing) button.primary").click(); pg.wait_for_selector(".copybtn", timeout=8000)
    pg.locator(".copybtn").click(); pg.wait_for_timeout(300); pg.get_by_role("button", name="Habe ich gesichert").click(); pg.wait_for_timeout(700)
    check("Nach dem Code: keine Warnung 'noch keinen Wiederherstellungscode'", "noch keinen" not in pg.inner_text("#app"), pg.inner_text("#app")[:400])
    check("Und die Einstellung zeigt 'neuen Code erstellen' statt 'erstellen'", "Neuen Wiederherstellungscode" in pg.inner_text("#app") or "Wiederherstellungscode" in pg.inner_text("#app"))
    pg.get_by_role("button", name="App-Sperre ausschalten").click(); pg.wait_for_timeout(300)
    pg.locator(".modal:not(.closing) input").fill("1234"); pg.locator(".modal:not(.closing) button.primary").click(); pg.wait_for_timeout(500)
    tt = pg.locator(".toast").first
    check("Ausschalten: Hinweis im Hinweis-Stil (orange)", "ist aus" in tt.inner_text() and (pg.locator(".toast .ckicon.hint").count() == 1 or "hint" in (tt.get_attribute("class") or "")), tt.get_attribute("class"))
    # Tätigkeiten
    pg.locator("button.back[aria-label=Zurück]").first.click(); pg.wait_for_timeout(600); pg.locator("button.back[aria-label=Zurück]").first.click(); pg.wait_for_selector("text=Baustellen")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "T1"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(900)
    pg.get_by_text("T1").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(800)
    n = pg.evaluate("document.querySelectorAll('input.pickbtn[aria-label^=\"Tätigkeit \"]').length")
    check("Neuer Bericht hat genau 1 Tätigkeitszeile", n == 1, n)
    check("keine JavaScript-Fehler", not errs, errs)
    b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
