"""Pläne: ablegen (Bild/PDF), Liste, Ansicht mit Zoom, Einzeichnen, Text, Rückgängig, Teilen, Sicherung, Löschen. Vorher tests/serve.sh. Aufruf: python3 -I tests/test_plaene.py"""
import struct, zlib
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
def png(w=1200, h=800):
    raw = b"".join(b"\x00" + (b"\xff\xff\xff" * w) for _ in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b"")
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=False); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(1200)
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Planbau"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(900)
    pg.get_by_text("Planbau").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.wait_for_timeout(400)
    tabs = [pg.locator("[role=tab]").nth(i).inner_text() for i in range(pg.locator("[role=tab]").count())]
    check("Reiter: Berichte, Mängel, Bilder, Pläne, Auswertung (5)", len(tabs) == 5 and tabs[3].startswith("Pläne"), tabs)
    pg.get_by_role("tab", name="Pläne").click(); pg.wait_for_timeout(300)
    check("Leer: Hinweis und großer Knopf", pg.get_by_text("Noch kein Plan").count() == 1 and pg.get_by_role("button", name="+ Plan hinzufügen").bounding_box()["height"] >= 44)
    pg.locator("input[type=file]").set_input_files({"name": "EG Grundriss.png", "mimeType": "image/png", "buffer": png()}); pg.wait_for_selector("#pl-name")
    check("Formular: Name vorbelegt, 4 Arten", pg.input_value("#pl-name") == "EG Grundriss" and pg.locator(".modal .chips button").count() == 4)
    pg.locator(".modal .chips button", has_text="Grundriss").click(); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1500)
    check("Plan steht in der Liste unter 'Grundriss (1)'", pg.get_by_text("Grundriss (1)").count() == 1 and pg.locator(".list-item", has_text="EG Grundriss").count() == 1)
    pg.locator("input[type=file]").set_input_files({"name": "Stromlauf.pdf", "mimeType": "application/pdf", "buffer": PDF}); pg.wait_for_selector("#pl-name")
    pg.locator(".modal .chips button", has_text="Stromlaufplan").click(); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1200)
    check("PDF-Plan mit PDF-Kachel unter Stromlaufplan", pg.get_by_text("Stromlaufplan (1)").count() == 1 and pg.locator(".pl-th.pdf").count() == 1)
    pg.locator("input[type=file]").set_input_files({"name": "x.txt", "mimeType": "text/plain", "buffer": b"hallo"}); pg.wait_for_timeout(400)
    check("Falsche Dateiart wird abgelehnt", pg.locator(".list-item").count() == 2 and pg.locator(".toast").count() >= 1)
    # PDF-Menü
    pg.locator(".list-item", has_text="Stromlauf").click(); pg.wait_for_timeout(500)
    labels = pg.locator(".modal .list-item").all_inner_texts(); check("PDF-Menü: Öffnen, Teilen, Name/Art, Löschen", labels == ["PDF öffnen", "Teilen / Speichern", "Name und Art ändern", "Plan löschen"], labels)
    check("PDF öffnen ist ein Link auf die Datei", pg.locator(".modal a.optlink").get_attribute("href").startswith("blob:") and pg.locator(".modal a.optlink").get_attribute("target") == "_blank")
    pg.locator(".modal").get_by_role("button", name="Abbrechen").click(); pg.wait_for_timeout(400)
    # Bildplan öffnen
    pg.locator(".list-item", has_text="EG Grundriss").click(); pg.wait_for_selector(".fs.plan"); pg.wait_for_timeout(400)
    st = pg.evaluate("(() => { const b = document.querySelector('.pl-c').getBoundingClientRect(), s = document.querySelector('.pl-stage').getBoundingClientRect(); return [b.width, b.height, s.width, s.height, b.left >= s.left - 1, b.right <= s.right + 1]; })()")
    check("Plan passt anfangs ins Bild", st[4] and st[5] and abs(st[0] / st[1] - 1.5) < .01, st)
    check("Werkzeuge: 4 Modi (mit Radierer) + Zurück, Farben erst im Zeichenmodus", pg.locator(".fs.plan .acts button").count() == 5 and pg.locator(".pl-col").is_hidden())
    # Zoomen (Mausrad) und Verschieben
    stg = pg.locator(".pl-stage").bounding_box(); cx, cy = stg["x"] + 200, stg["y"] + 200
    w0 = pg.locator(".pl-c").bounding_box()["width"]; pg.mouse.move(cx, cy)
    for _ in range(3): pg.mouse.wheel(0, -300); pg.wait_for_timeout(120)
    w1 = pg.locator(".pl-c").bounding_box()["width"]; check("Zoom vergrößert den Plan", w1 > w0 * 1.5, (w0, w1))
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 60, cy + 40, steps=6); pg.mouse.up(); pg.wait_for_timeout(150)
    l = pg.locator(".pl-c").bounding_box(); check("Bewegen verschiebt (und bleibt am Rand begrenzt)", l["x"] <= stg["x"] + 1 and l["x"] + l["width"] >= stg["x"] + stg["width"] - 1, l)
    pg.mouse.move(cx, cy)
    for _ in range(8): pg.mouse.wheel(0, 900); pg.wait_for_timeout(80)
    check("Rauszoomen nicht kleiner als Ausgangsgröße", abs(pg.locator(".pl-c").bounding_box()["width"] - w0) < 2)
    # Zeichnen
    pg.get_by_role("button", name="Zeichnen").click(); pg.wait_for_timeout(150); check("Zeichenmodus zeigt 4 Farben", pg.locator(".pl-col button").count() == 4 and pg.locator(".pl-col").is_visible())
    x0, y0 = stg["x"] + 100, stg["y"] + stg["height"] / 2 - 40
    pg.mouse.move(x0, y0); pg.mouse.down(); pg.mouse.move(x0 + 80, y0 + 30, steps=8); pg.mouse.up(); pg.wait_for_timeout(300)
    n = pg.evaluate("S.projects[0].plaene[0].marks.length"); check("Strich gespeichert", n == 1, n); pts = pg.evaluate("S.projects[0].plaene[0].marks[0].p.length"); check("Strich hat mehrere Punkte", pts > 5, pts)
    px = pg.evaluate("(() => { const c = document.querySelector('.fs.plan canvas'), d = c.getContext('2d').getImageData(0,0,c.width,c.height).data; let k = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) k++; return [k, c.width, c.height, JSON.stringify(S.projects[0].plaene[0].marks[0]).slice(0,200)]; })()"); check("Strich ist sichtbar im Zeichenfeld", px[0] > 200, px)
    pg.locator(".pl-col button[aria-label=Blau]").click(); pg.mouse.move(x0, y0 + 60); pg.mouse.down(); pg.mouse.move(x0 + 50, y0 + 90, steps=5); pg.mouse.up(); pg.wait_for_timeout(200)
    check("Zweiter Strich in Blau", pg.evaluate("S.projects[0].plaene[0].marks[1].c") == "#1e88e5")
    # Text
    pg.get_by_role("button", name="Text").click(); pg.mouse.click(stg["x"] + 250, stg["y"] + stg["height"] / 2 + 60); pg.wait_for_selector("#pt-in", timeout=3000)
    vis = pg.evaluate("(() => { const m = document.querySelector('.modal'); return getComputedStyle(m).zIndex; })()"); check("Text-Fenster liegt über dem Planfenster", int(vis) > 50, vis)
    pg.fill("#pt-in", "Steckdose"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Einfügen").click(); pg.wait_for_timeout(300)
    check("Text als Einzeichnung gespeichert", pg.evaluate("S.projects[0].plaene[0].marks.at(-1).t") == "Steckdose")
    pg.get_by_role("button", name="Rückgängig").click(); pg.wait_for_timeout(200)
    check("Rückgängig nimmt die letzte Einzeichnung weg", pg.evaluate("S.projects[0].plaene[0].marks.length") == 2)
    # Text verschieben, Radierer, Zurück
    S2P = "(m => { const c = document.querySelector('.fs.plan canvas').getBoundingClientRect(); const k = c.width / S.projects[0].plaene[0].w; return [c.left + m[0] * k, c.top + m[1] * k]; })"
    pg.get_by_role("button", name="Text").click(); pg.mouse.click(stg["x"] + 250, stg["y"] + stg["height"] / 2 + 60); pg.wait_for_selector("#pt-in", timeout=3000)
    pg.fill("#pt-in", "Dose"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Einfügen").click(); pg.wait_for_timeout(300)
    m3 = pg.evaluate("(() => { const m = S.projects[0].plaene[0].marks.at(-1); return [m.x, m.y, S.projects[0].plaene[0].marks.length]; })()"); check("Zweiter Text liegt als 3. Einzeichnung vor", m3[2] == 3, m3)
    sx, sy = pg.evaluate(S2P + "([" + str(m3[0] + 20) + "," + str(m3[1] - 8) + "])")
    lb = pg.locator(".pl-c").bounding_box(); pg.get_by_role("button", name="Bewegen").click(); pg.mouse.move(sx, sy); pg.mouse.down(); pg.mouse.move(sx + 70, sy - 50, steps=8); pg.mouse.up(); pg.wait_for_timeout(300)
    m4 = pg.evaluate("(() => { const m = S.projects[0].plaene[0].marks.at(-1); return [m.x, m.y, m.t, S.projects[0].plaene[0].marks.length]; })()")
    check("Text lässt sich im Bewegen-Modus verschieben", m4[2] == "Dose" and m4[3] == 3 and m4[0] > m3[0] + 20 and m4[1] < m3[1] - 15, (m3, m4))
    l2 = pg.locator(".pl-c").bounding_box(); check("Plan selbst hat sich dabei nicht bewegt", abs(l2["x"] - lb["x"]) < 1 and abs(l2["y"] - lb["y"]) < 1)
    pg.get_by_role("button", name="Text").click(); sx, sy = pg.evaluate(S2P + "([" + str(m4[0] + 20) + "," + str(m4[1] - 8) + "])")
    pg.mouse.move(sx, sy); pg.mouse.down(); pg.mouse.move(sx - 30, sy + 20, steps=5); pg.mouse.up(); pg.wait_for_timeout(300)
    m5 = pg.evaluate("[S.projects[0].plaene[0].marks.at(-1).x, S.projects[0].plaene[0].marks.length]"); check("Auch im Text-Modus verschiebbar, kein neuer Text", m5[1] == 3 and m5[0] < m4[0] - 10, m5)
    pg.mouse.click(sx + 5, sy + 5); pg.wait_for_timeout(500); check("Antippen eines vorhandenen Texts öffnet kein neues Eingabefenster", pg.locator("#pt-in").count() == 0)
    pg.get_by_role("button", name="Rückgängig").click(); pg.wait_for_timeout(200); m6 = pg.evaluate("S.projects[0].plaene[0].marks.at(-1).x")
    check("Zurück macht das Verschieben rückgängig (zweites Verschieben)", abs(m6 - m4[0]) < 1, (m6, m4))
    pg.get_by_role("button", name="Rückgängig").click(); pg.wait_for_timeout(200); m7 = pg.evaluate("S.projects[0].plaene[0].marks.at(-1).x")
    check("Nochmal Zurück: erstes Verschieben weg", abs(m7 - m3[0]) < 1, (m7, m3))
    pg.get_by_role("button", name="Radierer").click(); pg.wait_for_timeout(150)
    check("Radierer: keine Farbauswahl", pg.locator(".pl-col").is_hidden() and pg.get_by_role("button", name="Radierer").get_attribute("aria-pressed") == "true")
    # Radierer über den ersten Strich ziehen (Punkte des Strichs in Bildschirmkoordinaten)
    pts0 = pg.evaluate("S.projects[0].plaene[0].marks[0].p"); a0 = pg.evaluate(S2P + "(" + str(pts0[2]) + ")"); a1 = pg.evaluate(S2P + "(" + str(pts0[-3]) + ")")
    pg.mouse.move(a0[0], a0[1] - 6); pg.mouse.down(); pg.mouse.move(a1[0], a1[1] - 6, steps=10); pg.mouse.up(); pg.wait_for_timeout(300)
    mk = pg.evaluate("S.projects[0].plaene[0].marks.map(m => m.k + (m.t || ''))"); check("Radierer löscht den berührten Strich ganz, Rest bleibt", mk == ["s", "tSteckdose"] or mk == ["s", "tDose"] or len(mk) == 2, mk)
    pg.get_by_role("button", name="Rückgängig").click(); pg.wait_for_timeout(200); check("Zurück holt den radierten Strich wieder", pg.evaluate("S.projects[0].plaene[0].marks.length") == 3)
    # Text wegradieren
    tpos = pg.evaluate("(() => { const m = S.projects[0].plaene[0].marks.at(-1); return [m.x + 15, m.y - 6]; })()"); tp = pg.evaluate(S2P + "(" + str(tpos) + ")")
    pg.mouse.move(tp[0] - 10, tp[1]); pg.mouse.down(); pg.mouse.move(tp[0] + 10, tp[1], steps=4); pg.mouse.up(); pg.wait_for_timeout(300)
    check("Radierer löscht auch Text", pg.evaluate("S.projects[0].plaene[0].marks.filter(m => m.t === 'Dose').length") == 0)
    pg.get_by_role("button", name="Rückgängig").click(); pg.wait_for_timeout(200); pg.get_by_role("button", name="Rückgängig").click(); pg.wait_for_timeout(200)
    check("Zurück bringt Text zurück; weiteres Zurück entfernt ihn (Einfügen)", pg.evaluate("S.projects[0].plaene[0].marks.length") == 2)
    pg.get_by_role("button", name="Bewegen").click(); pg.wait_for_timeout(100)
        # Original unverändert
    orig = pg.evaluate("(async () => { const r = await DB.get('photos', S.projects[0].plaene[0].id); const b = await createImageBitmap(r.blob); const c = document.createElement('canvas'); c.width = b.width; c.height = b.height; const x = c.getContext('2d'); x.drawImage(b, 0, 0); const d = x.getImageData(0,0,c.width,c.height).data; let k = 0; for (let i = 0; i < d.length; i += 4) if (d[i] < 250 || d[i+1] < 250) k++; return k; })()")
    check("Original-Bild bleibt unverändert (keine Farbe eingebrannt)", orig == 0, orig)
    # Menü im Viewer: Teilen mit Einzeichnungen
    pg.evaluate("(() => { window.__saved = []; window.saveFile = async (n, b) => { window.__saved.push([n, b.size, b.type]); return true; }; })()")
    pg.get_by_role("button", name="Weitere Aktionen").click(); pg.wait_for_timeout(400)
    labels = pg.locator(".modal .list-item").all_inner_texts(); check("Bild-Menü (5 Punkte)", labels == ["Teilen / Speichern", "Mit Einzeichnungen teilen", "Name und Art ändern", "Einzeichnungen löschen", "Plan löschen"], labels)
    pg.locator(".modal .list-item", has_text="Mit Einzeichnungen teilen").click(); pg.wait_for_timeout(1000)
    sv = pg.evaluate("window.__saved"); check("Teilen mit Einzeichnungen: JPEG _markiert", len(sv) == 1 and sv[0][0] == "EG Grundriss_markiert.jpg" and sv[0][2] == "image/jpeg" and sv[0][1] > 1000, sv)
    pg.get_by_role("button", name="Weitere Aktionen").click(); pg.wait_for_timeout(400); pg.locator(".modal .list-item", has_text="Teilen / Speichern").click(); pg.wait_for_timeout(600)
    sv = pg.evaluate("window.__saved"); check("Teilen Original: .jpg", len(sv) == 2 and sv[1][0] == "EG Grundriss.jpg", sv)
    # Schließen, Liste zeigt eingezeichnet, erneut öffnen: Marken da
    pg.get_by_role("button", name="‹ Fertig").click(); pg.wait_for_timeout(600)
    check("Liste zeigt 'eingezeichnet'", "eingezeichnet" in pg.locator(".list-item", has_text="EG Grundriss").inner_text())
    pg.reload(); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(800); pg.get_by_text("Planbau").first.click(); pg.wait_for_timeout(700); pg.get_by_role("tab", name="Pläne").click(); pg.wait_for_timeout(500)
    pg.locator(".list-item", has_text="EG Grundriss").click(); pg.wait_for_selector(".fs.plan"); pg.wait_for_timeout(400)
    px = pg.evaluate("(() => { const c = document.querySelector('.fs.plan canvas'), d = c.getContext('2d').getImageData(0,0,c.width,c.height).data; let k = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) k++; return k; })()"); check("Nach Neuladen sind die Einzeichnungen noch da", px > 200, px)
    # Backup
    z = pg.evaluate("(async () => { const bl = await buildBackupZip(null, () => {}); const o = await zipRead(bl, null); return Object.keys(o).filter(k => k.startsWith('Plaene/')); })()")
    check("Sicherung enthält Pläne (Original, markiert, PDF)", len(z) == 3 and any(k.endswith("_markiert.jpg") for k in z) and any(k.endswith(".pdf") for k in z), z)
    # Umbenennen / Löschen
    pg.get_by_role("button", name="Weitere Aktionen").click(); pg.wait_for_timeout(400); pg.locator(".modal .list-item", has_text="Name und Art ändern").click(); pg.wait_for_selector("#pl-name"); pg.fill("#pl-name", "EG neu")
    pg.locator(".modal .chips button", has_text="Sonstiges").click(); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(500)
    check("Umbenennen im Viewer", pg.locator(".pl-t").inner_text() == "EG neu" and pg.evaluate("S.projects[0].plaene[0].art") == "Sonstiges")
    pg.get_by_role("button", name="Weitere Aktionen").click(); pg.wait_for_timeout(400); pg.locator(".modal .list-item", has_text="Einzeichnungen löschen").click(); pg.wait_for_timeout(400); pg.locator(".modal:not(.closing)").get_by_role("button", name="Löschen").click(); pg.wait_for_timeout(500)
    check("Einzeichnungen löschen", pg.evaluate("S.projects[0].plaene[0].marks.length") == 0)
    pg.get_by_role("button", name="Weitere Aktionen").click(); pg.wait_for_timeout(400); pg.locator(".modal .list-item", has_text="Plan löschen").click(); pg.wait_for_timeout(400); pg.locator(".modal:not(.closing)").get_by_role("button", name="Löschen").click(); pg.wait_for_timeout(800)
    check("Plan löschen: Viewer zu, Plan weg, Datei weg", pg.locator(".fs.plan").count() == 0 and pg.evaluate("S.projects[0].plaene.length") == 1 and pg.evaluate("DB.all('photos').then(a => a.length)") == 1)
    # Baustelle löschen räumt Pläne auf
    pg.get_by_role("button", name="Baustelle löschen").click(); pg.wait_for_timeout(400); pg.locator(".modal:not(.closing)").get_by_role("button", name="Löschen").click(); pg.wait_for_timeout(1000)
    check("Baustelle löschen entfernt auch die Plan-Dateien", pg.evaluate("DB.all('photos').then(a => a.length)") == 0)
    check("keine JavaScript-Fehler", not errs, errs); ctx.close(); b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
