"""Datenschutz Runde B: GPS/EXIF weg bei Fotos und Bildplänen, PDF-Pläne unverändert (bekannte Lücke), Sicherungs-Passwort 14, Namen-Hinweis, 'Letzte Sicherung' beim Löschen. Vorher tests/serve.sh. Aufruf: python3 -I tests/test_datenschutz_b.py"""
import io
from PIL import Image
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
def gps_jpeg():
    im = Image.new("RGB", (800, 600), (200, 60, 60)); ex = Image.Exif(); ex[0x010F] = "TestKamera"; ex[0x0110] = "Modell-X"
    g = ex.get_ifd(0x8825); g[1] = "N"; g[2] = (52.0, 31.0, 12.0); g[3] = "E"; g[4] = (13.0, 24.0, 36.0); ex[0x8825] = g
    b = io.BytesIO(); im.save(b, "JPEG", exif=ex); return b.getvalue()
def has_meta(data):
    ex = Image.open(io.BytesIO(data)).getexif(); return bool(ex) or bool(ex.get_ifd(0x8825)) or b"Exif\x00\x00" in data or b"TestKamera" in data
SRC = gps_jpeg()
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\n4 0 obj<</Author(Max Mustermann)/Producer(TestProgramm)>>endobj\ntrailer<</Root 1 0 R/Info 4 0 R>>\n%%EOF"
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    check("Testbild enthält wirklich GPS, Hersteller und Exif", has_meta(SRC))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(1200)
    # Foto-Pfad (shrink wie bei Berichtsfotos 1600 und Plänen 3200)
    for mx, q in [(1600, 0.82), (3200, 0.88)]:
        out = pg.evaluate("async ([a, mx, q]) => { const f = new File([new Uint8Array(a)], 'gps.jpg', { type: 'image/jpeg' }); const bl = await shrink(f, mx, q); return Array.from(new Uint8Array(await bl.arrayBuffer())); }", [list(SRC), mx, q])
        check("shrink(%d): Ergebnis ist ein JPEG ohne GPS, Hersteller und Exif" % mx, bytes(out)[:2] == b"\xff\xd8" and not has_meta(bytes(out)) and Image.open(io.BytesIO(bytes(out))).size == (800, 600))
    # Bildplan über die Oberfläche
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Datenbau"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(900)
    pg.get_by_text("Datenbau").first.click(); pg.wait_for_timeout(700); pg.get_by_role("tab", name="Pläne").click(); pg.wait_for_timeout(300)
    pg.locator("input[type=file]").set_input_files({"name": "gps.jpg", "mimeType": "image/jpeg", "buffer": SRC}); pg.wait_for_selector("#pl-name"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1500)
    out = pg.evaluate("(async () => { const r = await DB.get('photos', S.projects[0].plaene[0].id); return Array.from(new Uint8Array(await r.blob.arrayBuffer())); })()")
    check("Bildplan in der Datenbank: kein GPS, kein Exif", not has_meta(bytes(out)) and len(out) > 500)
    pg.locator("input[type=file]").set_input_files({"name": "Stromlauf.pdf", "mimeType": "application/pdf", "buffer": PDF}); pg.wait_for_selector("#pl-name"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1200)
    out = pg.evaluate("(async () => { const r = await DB.get('photos', S.projects[0].plaene[1].id); return Array.from(new Uint8Array(await r.blob.arrayBuffer())); })()")
    check("PDF-Plan bleibt unverändert, Metadaten (Autor) stecken noch drin (bekannte Lücke, siehe To-Do)", bytes(out) == PDF and b"Max Mustermann" in bytes(out))
    # Sicherungs-Passwort
    pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(700)
    pg.get_by_role("button", name="Einstellungen").click(); pg.wait_for_timeout(700); pg.locator(".list-item").filter(has=pg.get_by_text("Daten", exact=True)).click(); pg.wait_for_timeout(700)
    pg.get_by_role("button", name="Sicherung erstellen").click(); pg.wait_for_selector("#pt-in")
    dlg = pg.locator(".modal:not(.closing)").inner_text(); check("Dialog verlangt mindestens 14 Zeichen", "mindestens 14 zeichen" in dlg.lower() and "mindestens 10" not in dlg.lower(), dlg)
    check("Dialog warnt: Namen in der ZIP ohne Passwort lesbar", "Namen von Baustellen, Berichten und Bildern in der ZIP-Datei sind auch ohne Passwort lesbar" in dlg)
    mt = lambda: (pg.locator(".mtxt").inner_text(), pg.locator(".mbar").get_attribute("aria-valuenow"), pg.locator(".mbar").get_attribute("class"), pg.evaluate("document.querySelector('.mfill').style.width"))
    check("Fortschrittsbalken ist da, bei 0 Zeichen leer", pg.locator(".mbar").count() == 1 and mt()[0] == "0 von 14 Zeichen" and mt()[3] == "0%", mt())
    pg.fill("#pt-in", "1234567"); check("7 Zeichen: halber Balken, noch nicht grün", mt()[0] == "7 von 14 Zeichen" and mt()[1] == "7" and "ok" not in mt()[2] and mt()[3] == "50%", mt())
    pg.fill("#pt-in", "1234567890123"); check("13 Zeichen: fast voll, noch nicht grün", mt()[0] == "13 von 14 Zeichen" and "ok" not in mt()[2], mt())
    pg.fill("#pt-in", "12345678901234"); check("14 Zeichen: voll, grün, 'das reicht'", "das reicht" in mt()[0] and "ok" in mt()[2] and mt()[3] == "100%", mt())
    pg.fill("#pt-in", "123456789012345678"); check("Mehr als 14: Balken bleibt bei 100 %", mt()[3] == "100%" and mt()[1] == "14", mt())
    pg.fill("#pt-in", "123"); check("Wieder weniger: Balken geht zurück, wieder nicht grün", "ok" not in mt()[2] and mt()[3].startswith("21"), mt())
    check("Balken hat Mindesthöhe und sitzt im Dialog", pg.locator(".mbar").bounding_box()["height"] >= 10 and pg.locator(".modal:not(.closing) .mbar").count() == 1)
    pg.fill("#pt-in", "")
    pg.fill("#pt-in", "abcdefghijkl"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Weiter").click(); pg.wait_for_timeout(400)
    check("12 Zeichen werden abgelehnt (Hinweis, kein zweiter Dialog)", pg.locator(".toast").count() >= 1 and "14" in pg.locator(".toast").last.inner_text() and pg.locator("#pt-in").count() == 0, pg.locator(".toast").all_inner_texts())
    pg.get_by_role("button", name="Sicherung erstellen").click(); pg.wait_for_selector("#pt-in"); pg.fill("#pt-in", "abcdefghijklmn"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Weiter").click(); pg.wait_for_timeout(500)
    check("Genau 14 Zeichen gehen durch (Wiederholen-Dialog)", pg.locator(".modal:not(.closing) h2").inner_text().lower() == "passwort wiederholen")
    pg.locator(".modal:not(.closing)").get_by_role("button", name="Abbrechen").click(); pg.wait_for_timeout(400)
    # Löschen: Hinweis zur letzten Sicherung
    def wipe_dialog(expect):
        pg.get_by_role("button", name="Alle Daten löschen").click(); pg.wait_for_timeout(400); pg.locator(".modal:not(.closing)").get_by_role("button", name="Weiter").click(); pg.wait_for_timeout(500)
        t = pg.locator(".modal:not(.closing)").inner_text(); check("Letzte Rückfrage zeigt: " + expect, expect in t and "Hast du eine Sicherung?" in t, t)
        pg.locator(".modal:not(.closing)").get_by_role("button", name="Abbrechen").click(); pg.wait_for_timeout(400)
    pg.evaluate("S.settings.lastBackup = null"); wipe_dialog("Noch nie gesichert!")
    pg.evaluate("S.settings.lastBackup = new Date(Date.now() - 3 * 864e5).toISOString()"); wipe_dialog("Letzte Sicherung: vor 3 Tagen.")
    pg.evaluate("S.settings.lastBackup = new Date().toISOString()"); wipe_dialog("Letzte Sicherung: heute.")
    check("Abbrechen hat nichts gelöscht", pg.evaluate("S.projects.length") == 1)
    check("keine JavaScript-Fehler", not errs, errs); ctx.close(); b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
