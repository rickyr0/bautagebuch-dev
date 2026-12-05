"""Runde A Datenschutz: Seite 'Datenschutz und Rechtliches', Platzhalter, Lizenzen und Quellen, Hinweis im Karten-Dialog und beim Wetter. Vorher tests/serve.sh. Aufruf: python3 -I tests/test_recht.py"""
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(1200)
    pg.get_by_role("button", name="Einstellungen").click(); pg.wait_for_timeout(700)
    items = pg.locator(".list-item .t").all_inner_texts(); check("Menü: 5 Punkte, letzter 'Datenschutz und Rechtliches'", len(items) == 5 and items[-1] == "Datenschutz und Rechtliches", items)
    pg.locator(".list-item", has_text="Datenschutz und Rechtliches").click(); pg.wait_for_timeout(700)
    heads = pg.locator("section.card h2").all_inner_texts(); check("Seite: Technische Hinweise, Datenschutzerklärung, Anbieterangaben, Nutzung, Lizenzen", [x.lower() for x in heads] == ["technische hinweise", "datenschutzerklärung", "anbieterangaben (impressum)", "nutzungs- und haftungshinweise", "lizenzen und quellen"], heads)
    check("Platzhalter sind als Hinweis-Kasten markiert (3)", pg.locator("p.notice", has_text="PLATZHALTER").count() == 3)
    txt = pg.locator("#app, main, body").first.inner_text()
    check("Nutzung: kostenlos, Quellcode nicht zur Weitergabe", "kostenlos nutzbar" in txt and "nicht zur Weitergabe" in txt)
    check("Lizenzen: DWD-Quellenangabe, Bright Sky, Karten, eigener Code", all(k in txt for k in ["Quelle: Deutscher Wetterdienst", "Bright Sky", "Apple Karten und Google Maps", "keine fremden Programmbibliotheken"]))
    check("Technische Hinweise sind erreichbar", pg.get_by_role("button", name="Datenschutz-Hinweise lesen").count() == 1)
    # offline lesbar
    ctx.set_offline(True); pg.reload(); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(800)
    pg.get_by_role("button", name="Einstellungen").click(); pg.wait_for_timeout(600); pg.locator(".list-item", has_text="Datenschutz und Rechtliches").click(); pg.wait_for_timeout(600)
    check("Offline lesbar", "Quelle: Deutscher Wetterdienst" in pg.locator("body").inner_text()); ctx.set_offline(False)
    # Wetter-Einschalt-Dialog
    pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(600); pg.locator(".list-item", has_text="Sicherheit").click(); pg.wait_for_timeout(700)
    pg.locator("label[for=o-wetter]").click(); pg.wait_for_timeout(500)
    dlg = pg.locator(".modal:not(.closing)").inner_text(); check("Wetter-Dialog nennt api.brightsky.dev als Dienst eines Dritten mit Standort und IP", "api.brightsky.dev" in dlg and "Dienst eines Dritten" in dlg and "gerundete Koordinaten" in dlg and "IP-Adresse" in dlg, dlg)
    pg.locator(".modal:not(.closing)").get_by_role("button", name="Verstanden").click(); pg.wait_for_timeout(400)
    # Karten-Dialog
    pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(500); pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(600)
    pg.evaluate("mapChoice('Musterstr. 1, 12345 Musterstadt')"); pg.wait_for_timeout(400)
    dlg = pg.locator(".modal:not(.closing)").inner_text(); check("Karten-Dialog: Hinweis, dass die Adresse an Apple bzw. Google geht, Kopieren sendet nichts", "geht die Adresse an Apple bzw. Google" in dlg and "sendet nichts" in dlg, dlg)
    check("Hinweis steht über den Knöpfen", pg.locator(".modal .notice").bounding_box()["y"] < pg.locator(".modal .optlink").first.bounding_box()["y"])
    check("keine JavaScript-Fehler", not errs, errs); ctx.close(); b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
