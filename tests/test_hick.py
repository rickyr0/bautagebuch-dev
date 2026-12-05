"""Runde 9 (Hick): Berichts-Reiter, Einstellungen in 4 Bereichen, Löschen hinter ⋯, Karte Neuigkeiten. Vorher tests/serve.sh. Aufruf: python3 -I tests/test_hick.py"""
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(1500)
    # Neuigkeiten
    check("Frisch installiert: keine Karte Neuigkeiten", pg.locator(".news").count() == 0)
    pg.evaluate("S.update = '9.9.9'; render()"); pg.wait_for_timeout(300)
    check("Update-Hinweis steht in der Karte Neuigkeiten", pg.locator(".news").count() == 1 and "9.9.9" in pg.inner_text(".news") and pg.locator(".toast.upd").count() == 0)
    pg.evaluate("S.update = null; S.settings.seenVersion = '0.0.1'; render()"); pg.wait_for_timeout(300)
    check("Nach Update: 'Neu in Version' mit Liste und Verstanden", "Neu in Version" in pg.inner_text(".news") and pg.locator(".news li").count() >= 1)
    pg.get_by_role("button", name="Verstanden").click(); pg.wait_for_timeout(400)
    check("Verstanden blendet die Karte aus (und bleibt weg)", pg.locator(".news").count() == 0 and pg.evaluate("S.settings.seenVersion === VERSION"))
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Hickbau"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(900)
    pg.evaluate("render()"); pg.wait_for_timeout(300)
    # Einstellungen
    pg.get_by_role("button", name="Einstellungen").click(); pg.wait_for_timeout(700)
    check("Einstellungen: genau 5 Menüpunkte", pg.locator(".list-item").count() == 5 and pg.locator("section.card").count() == 0)
    pg.locator(".list-item", has_text="Listen").click(); pg.wait_for_timeout(700)
    check("Listen: öffnet Unterseite mit 5 Listen-Karten", pg.locator("h1").inner_text().lower() == "listen" and pg.locator("section.card").count() == 5, (pg.locator("h1").all_inner_texts(), pg.locator("section.card").count()))
    pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(700)
    check("Zurück-Pfeil führt ins Menü (nicht zur Startseite)", pg.locator("h1").inner_text().lower() == "einstellungen" and pg.locator(".list-item").count() == 5)
    pg.locator(".list-item").filter(has=pg.get_by_text("Daten", exact=True)).click(); pg.wait_for_timeout(700)
    check("Daten: Sicherung, Speicher, Löschen (Datenschutz ist umgezogen)", all(pg.get_by_role("heading", name=n).count() for n in ["Sicherung", "Speicher", "Alle Daten löschen"]) and pg.get_by_role("heading", name="Datenschutz und Hilfe").count() == 0)
    pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(600)
    pg.locator(".list-item", has_text="Datenschutz und Rechtliches").click(); pg.wait_for_timeout(700)
    pg.get_by_role("button", name="Datenschutz-Hinweise lesen").click(); pg.wait_for_timeout(700); pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(700)
    check("Von den technischen Hinweisen zurück: wieder in 'Datenschutz und Rechtliches'", pg.locator("h1").inner_text().lower() == "datenschutz und rechtliches")
    pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(600); pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(700)
    check("Zweimal zurück: Startseite", pg.locator("h1").inner_text().lower() == "bautagebuch")
    pg.get_by_role("button", name="Einstellungen").click(); pg.wait_for_timeout(600)
    check("Einstellungen öffnen beginnt wieder im Menü", pg.locator(".list-item").count() == 5); pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(600)
    # Bericht
    pg.get_by_text("Hickbau").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.wait_for_timeout(400)
    pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(1000)
    tabs = pg.locator("[role=tab]"); check("Bericht: 4 Reiter", tabs.count() == 4 and [tabs.nth(i).inner_text() for i in range(4)] == ["Tag", "Arbeit", "Notizen", "Abschluss"])
    def vis(): return pg.evaluate("[...document.querySelectorAll('details.sec')].filter(d => !d.hidden).map(d => d.querySelector('.st').textContent)")
    check("Reiter Tag", vis() == ["Wetter und Arbeitszeit", "Personal", "Geräte und Maschinen"], vis())
    for n, exp in [("Arbeit", ["Ausgeführte Leistungen", "Material", "Zählerstände", "Messprotokoll Elektro"]), ("Notizen", ["Anmerkungen", "Anordnungen und Absprachen", "Mängel und offene Punkte"]), ("Abschluss", ["Fotos", "Unterschriften"])]:
        pg.get_by_role("tab", name=n).click(); pg.wait_for_timeout(250); check("Reiter " + n, vis() == exp, vis())
    pg.get_by_role("button", name="Abschließen").click(); pg.wait_for_timeout(600)
    check("Abschließen ohne Unterschrift: wechselt zu Abschluss, Unterschrift offen", pg.evaluate("S.open.sign") is True and "Unterschriften" in vis())
    # Löschen hinter ⋯
    bar = pg.locator(".bar button"); check("Leiste: PDF, Abschließen, ⋯ (kein Löschen mehr)", [bar.nth(i).inner_text() for i in range(bar.count())] == ["PDF", "Abschließen", "⋯"])
    pg.get_by_role("button", name="Weitere Aktionen").click(); pg.wait_for_timeout(500)
    check("⋯ öffnet Menü mit 'Bericht löschen'", pg.locator(".modal").get_by_role("button", name="Bericht löschen").count() == 1)
    bx = pg.get_by_role("button", name="Weitere Aktionen").bounding_box(); check("⋯-Knopf groß genug (≥44 px)", bx["width"] >= 44 and bx["height"] >= 44, bx)
    pg.locator(".modal").get_by_role("button", name="Abbrechen").click(); pg.wait_for_timeout(400)
    check("Abbrechen löscht nichts", pg.evaluate("S.reports.length") == 1)
    check("keine JavaScript-Fehler", not errs, errs); ctx.close(); b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
