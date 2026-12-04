"""Adresse der Baustelle ist antippbar (Karten). Vorher tests/serve.sh. Aufruf: python3 -I tests/test_adresse.py"""
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
with sync_playwright() as p:
    b = p.chromium.launch()
    for ua, erw, name in [("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15", "https://maps.apple.com/?q=", "iPhone"), ("Mozilla/5.0 (Linux; Android 14) Chrome/120", "geo:0,0?q=", "Android"), ("Mozilla/5.0 (X11; Linux x86_64) Chrome/120", "https://www.google.com/maps/search/?api=1&query=", "Desktop")]:
        ctx = b.new_context(viewport={"width": 390, "height": 844}, user_agent=ua, permissions=["clipboard-read", "clipboard-write"]); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
        pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Karte"); pg.fill("#pf-adresse", "Musterstr. 5, 12345 Köln"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
        pg.get_by_text("Karte").first.click(); pg.wait_for_selector("text=Berichte (0)")
        a = pg.locator("button.maplink")
        check(name + ": Adresse ist antippbar", a.count() == 1 and "Musterstr. 5" in a.inner_text())
        check(name + ": Tippfläche mindestens 48 hoch", a.bounding_box()["height"] >= 47)
        a.click(); pg.wait_for_selector(".modal:not(.closing) a.optlink")
        links = pg.locator(".modal:not(.closing) a.optlink"); hr = [links.nth(i).get_attribute("href") for i in range(links.count())]
        check(name + ": Auswahl enthält " + erw[:25], any(h.startswith(erw) and "Musterstr.%205%2C%2012345%20K%C3%B6ln" in h for h in hr), hr)
        check(name + ": Auswahl enthält Google Maps", any("google.com/maps" in h for h in hr), hr)
        pg.locator(".modal:not(.closing)").get_by_role("button", name="Adresse kopieren").click(); pg.wait_for_timeout(300)
        check(name + ": Auswahl schließt nach Kopieren", pg.locator(".modal:not(.closing)").count() == 0)
        check(name + ": keine JavaScript-Fehler", not errs, errs); ctx.close()
    ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Leerbau"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
    pg.get_by_text("Leerbau").first.click(); pg.wait_for_selector("text=Berichte (0)")
    check("Ohne Adresse: kein Link", pg.locator(".maplink").count() == 0)
    b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
