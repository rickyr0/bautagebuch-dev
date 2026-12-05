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
    heads = pg.locator("section.card h2").all_inner_texts(); check("Seite: Datenschutzerklärung, Anbieterangaben, Nutzung, Lizenzen (keine Technischen Hinweise mehr)", [x.lower() for x in heads] == ["datenschutzerklärung", "anbieterangaben (impressum)", "nutzungs- und haftungshinweis", "lizenzen und quellen"], heads)
    txt = pg.locator("body").inner_text()
    check("Platzhalter stehen im Text und sind an einer Stelle gesammelt", all(k in txt for k in ["[NAME oder FIRMA]", "[PROJEKT-E-MAIL]", "[DATUM]", "[wird nachgetragen, sobald die Angaben feststehen]"]) and pg.evaluate("Object.keys(PLATZHALTER).join()") == "NAME,MAIL,DATUM,ANBIETER")
    check("Nichts von 'NICHT IN DIE APP' steht in der App", not any(k in txt for k in ["schützt rechtlich nicht", "Offene Punkte für Januar", "Anweisung für den Dev-Chat", "Vorlage für die Firma", "Wortlaut der DWD-Quellenangabe"]))
    check("Abschnitte 1 bis 4 übernommen (Stichproben)", all(k in txt for k in ["Kurz gesagt: Das Bautagebuch speichert deine Eingaben nur auf deinem Gerät.", "Art. 6 Abs. 1 lit. f DSGVO", "Eine Datenschutzerklärung dieses Dienstes konnten wir nicht finden.", "Dieses Bautagebuch ist ein kostenloses Projekt in der Testphase.", "Weitergabe und Veränderung brauchen die Zustimmung des Anbieters.", "Datenbasis: Deutscher Wetterdienst, eigene Bearbeitung (zusammengefasst und gerundet), abgerufen über den Dienst Bright Sky (brightsky.dev).", "Es werden nur Systemschriften verwendet.", "auf etwa 10 km gerundete Standort", "Auch der gerundete Standort kann auf die Gegend einer Baustelle hindeuten.", "Daten anderer Personen und Firmendaten: Trag nur ein, was du wirklich brauchst", "Klär mit deinem Chef, ob und welche Firmendaten du eintragen darfst"]))
    cards = pg.locator("section.card")
    check("Layout: 7 Zwischenüberschriften, Nutzung 5 und Lizenzen 4 Listenpunkte", cards.nth(0).locator("h3").count() == 7 and cards.nth(2).locator("li").count() == 5 and cards.nth(3).locator("li").count() == 4, (cards.nth(0).locator("h3").count(), cards.nth(2).locator("li").count(), cards.nth(3).locator("li").count()))
    check("Nutzungshinweis: Passwort allein reicht für die Sicherung (kein Wiederherstellungscode mehr im Text)", "Ohne das Passwort sind verschlüsselte Sicherungen nicht lesbar." in txt and "Wiederherstellungscode" not in txt)
    check("Die alte Seite Technische Hinweise ist weg (kein Knopf, kein Abschnitt)", pg.get_by_role("button", name="Datenschutz-Hinweise lesen").count() == 0 and "Ohne deine Zustimmung" not in txt and pg.evaluate("typeof viewPrivacy") == "undefined")
    # offline lesbar
    ctx.set_offline(True); pg.reload(); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(800)
    pg.get_by_role("button", name="Einstellungen").click(); pg.wait_for_timeout(600); pg.locator(".list-item", has_text="Datenschutz und Rechtliches").click(); pg.wait_for_timeout(600)
    check("Offline lesbar", "Datenbasis: Deutscher Wetterdienst, eigene Bearbeitung" in pg.locator("body").inner_text()); ctx.set_offline(False)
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
