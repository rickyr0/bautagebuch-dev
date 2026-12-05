"""Runde 4b: Fortschritt direkt am Knopf (PDF, Sicherung, Wetter, Fotos, Diktat) und echte Sicherungs-Erfolgsmeldung.
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_fortschritt.py"""
import sys, io, time, json, struct, zlib
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
def png(w=60, h=40):  # kleines gültiges PNG, ohne Zusatzpakete
    raw = b"".join(b"\x00" + bytes([200, 120, 40] * w) for _ in range(h)); c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw)) + c(b"IEND", b"")
FAKE_SR = """window.webkitSpeechRecognition = window.SpeechRecognition = class { start(){ setTimeout(()=>this.onstart && this.onstart(), 700) } stop(){ setTimeout(()=>this.onend && this.onend(), 400) } abort(){} };"""
WEATHER = {"weather": [{"timestamp": "%s-%02dT%02d:00:00+01:00" % ("2000-01", 1, h), "source_id": 1, "temperature": 5 + h / 4, "wind_speed": 12, "cloud_cover": 20, "precipitation": 0, "condition": "dry"} for h in range(24)]}
def txt(pg, sel): return pg.evaluate("(s)=>{const e=document.querySelector(s);return e?e.textContent:null}", sel)
def wait_gone(pg, sel, tries=80):
    for _ in range(tries):
        if pg.locator(sel).count() == 0: return True
        pg.wait_for_timeout(100)
    return False
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True, permissions=["geolocation"], geolocation={"latitude": 52.5, "longitude": 13.4}); ctx.add_init_script(FAKE_SR)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Fortschritt"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
    pg.get_by_text("Fortschritt").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(800)
    pg.evaluate("(()=>{S.settings.wetter=true;S.settings.diktat=true;render()})()"); pg.wait_for_timeout(300)

    # ---------- PDF ----------
    pg.evaluate("(()=>{const o=buildReportPdf; window.buildReportPdf = async (...a) => { await new Promise(r => setTimeout(r, 900)); return o(...a); };})()")
    pg.evaluate("document.querySelectorAll('.toast').forEach(e=>e.remove())"); btn = pg.locator(".bar button", has_text="PDF"); t0 = time.time(); btn.click(); pg.wait_for_selector(".bar button.busy", timeout=1000); dt = (time.time() - t0) * 1000
    check(f"PDF: Knopf reagiert sofort ({dt:.0f} ms)", dt < 400)
    check("PDF: Text 'PDF wird erstellt …' am Knopf", "PDF wird erstellt" in txt(pg, ".bar button.busy"), txt(pg, ".bar button.busy"))
    check("PDF: Knopf gesperrt und als beschäftigt markiert", pg.evaluate("(()=>{const e=document.querySelector('.bar button.busy');return e.disabled && e.getAttribute('aria-busy')==='true' && !!e.querySelector('.spin')})()"))
    check("PDF: keine zusätzliche Meldung 'wird erstellt'", pg.locator(".toast").count() == 0)
    check("PDF: Knopf behält seine Breite", pg.evaluate("document.querySelector('.bar button.busy').style.minWidth !== ''"))
    with pg.expect_download(timeout=10000): pass
    pg.wait_for_selector(".toast.ok", timeout=3000); check("PDF: Bestätigung 'PDF erstellt' mit Haken", "PDF erstellt" in txt(pg, ".toast.ok"), txt(pg, ".toast.ok"))
    check("PDF: danach Knopf wieder normal ('PDF')", wait_gone(pg, ".bar button.busy") and pg.locator(".bar button", has_text="PDF").first.is_enabled() and txt(pg, ".bar button") .strip() == "PDF", txt(pg, ".bar button"))
    # PDF: Teilen-Fenster abgebrochen -> Warnung
    pg.evaluate("document.querySelectorAll('.toast').forEach(e=>e.remove()); window.__sf0 = saveFile; window.saveFile = async () => false")
    btn.click(); pg.wait_for_selector(".toast.warn", timeout=5000); check("PDF abgebrochen: Warnung mit rotem Kreuz", "PDF wurde abgebrochen" in (txt(pg, ".toast.warn") or "") and pg.locator(".toast.ok").count() == 0, txt(pg, ".toast.warn"))
    pg.evaluate("(()=>{window.saveFile = window.__sf0; return 0})()"); pg.wait_for_timeout(300)
    # Doppeltipp -> nur ein Download
    n = {"d": 0}; pg.on("download", lambda d: n.__setitem__("d", n["d"] + 1))
    btn.dblclick(); pg.wait_for_timeout(2500); check("PDF: Doppeltipp erzeugt nur eine Datei", n["d"] == 1, n)
    pg.evaluate("window.buildReportPdf = undefined; void 0") if False else None

    # ---------- Wetter ----------
    pg.route("https://api.brightsky.dev/**", lambda route: (time.sleep(0.8), route.fulfill(status=200, content_type="application/json", body=json.dumps({"weather": [dict(x, timestamp=x["timestamp"].replace("2000-01-01", pg.evaluate("r=S.reports[0].date;r") if False else "x")) for x in WEATHER["weather"]]}))) if False else None)
    day = pg.evaluate("S.reports[0].date")
    rows = [{"timestamp": "%sT%02d:00:00+01:00" % (day, h), "source_id": 1, "temperature": 5 + h / 4, "wind_speed": 12, "cloud_cover": 20, "precipitation": 0, "condition": "dry"} for h in range(24)]
    seen = []
    def slow(route): seen.append(route.request.url); time.sleep(0.9); route.fulfill(status=200, content_type="application/json", body=json.dumps({"weather": rows}))
    pg.route("https://api.brightsky.dev/**", slow)
    pg.locator("details.sec", has_text="Wetter").first.locator("summary").click(); pg.wait_for_timeout(500)  # neue leere Berichte starten mit zugeklappten Karten
    wb = pg.get_by_role("button", name="Wetter online abrufen"); wb.click(); pg.locator(".modal:not(.closing)").get_by_role("button", name="Abrufen").click()
    pg.wait_for_selector("button.busy", timeout=3000); lab = txt(pg, "button.busy")
    check("Wetter: Fortschritt am Knopf ('Standort …' oder 'Wetter wird geladen …')", "Standort" in lab or "Wetter wird geladen" in lab, lab)
    pg.wait_for_selector(".toast.ok", timeout=8000); check("Wetter: danach Erfolgsmeldung und Knopf wieder normal", wait_gone(pg, "button.busy") and "Wetter eingetragen" in txt(pg, ".toast.ok"))
    import re
    check("Wetter: Standort wird auf eine Nachkommastelle gerundet (etwa 10 km)", len(seen) == 1 and re.search(r"[?&]lat=-?\d+\.\d(&|$)", seen[0]) and re.search(r"[&]lon=-?\d+\.\d(&|$)", seen[0]), seen)
    pg.unroute("https://api.brightsky.dev/**")

    # ---------- Fotos ----------
    pg.evaluate("(()=>{const o=shrink; window.shrink = async (...a) => { await new Promise(r => setTimeout(r, 500)); return o(...a); };})()")
    pg.evaluate("(()=>{S.open.fotos=true;render()})()"); pg.wait_for_timeout(300)
    files = [{"name": f"f{i}.png", "mimeType": "image/png", "buffer": png()} for i in range(3)]
    before = pg.evaluate("S.reports[0].fotos.length")
    pg.locator("button", has_text="Aus Galerie wählen").click() if False else None
    # Knopf antippen (öffnet die Auswahl) und Dateien setzen
    pg.get_by_role("tab", name="Abschluss").click(); pg.wait_for_timeout(300); pg.evaluate("document.querySelector('details.sec[data-tab=abschluss]').open = true"); pg.wait_for_timeout(500)
    with pg.expect_file_chooser() as fc: pg.get_by_role("button", name="Aus Galerie wählen").click()
    fc.value.set_files(files)
    pg.wait_for_selector("button.busy", timeout=3000); seen = set()
    for _ in range(40):
        t = txt(pg, "button.busy")
        if t: seen.add(t.strip())
        if not t: break
        pg.wait_for_timeout(60)
    check("Fotos: 'Foto 1 von 3 …' bis 'Foto 3 von 3 …' am Knopf", any("Foto 1 von 3" in x for x in seen) and any("Foto 3 von 3" in x for x in seen), seen)
    pg.wait_for_selector(".toast.ok", timeout=3000); check("Fotos: Bestätigung '3 Fotos gespeichert'", "3 Fotos gespeichert" in txt(pg, ".toast.ok"), txt(pg, ".toast.ok"))
    check("Fotos: danach alle 3 gespeichert, Knopf normal", pg.evaluate("S.reports[0].fotos.length") == before + 3 and pg.locator("button.busy").count() == 0)

    # ---------- Diktat ----------
    dk = pg.get_by_role("button", name="Ganzen Bericht diktieren"); t0 = time.time(); dk.click(); dt = (time.time() - t0) * 1000
    lab = pg.evaluate("[...document.querySelectorAll('button')].find(b=>/Starte|Stopp/.test(b.textContent)).textContent")
    check(f"Diktat: sofortige Reaktion am Knopf ({dt:.0f} ms): '{lab.strip()}'", "Starte" in lab and dt < 400, lab)
    pg.wait_for_timeout(1000); lab = pg.evaluate("[...document.querySelectorAll('button')].find(b=>/Stopp/.test(b.textContent)).textContent")
    check("Diktat: läuft die Aufnahme, steht 'Stopp (0)' da", lab.strip().startswith("Stopp (0)"), lab)
    pg.evaluate("[...document.querySelectorAll('button')].find(b=>/Stopp/.test(b.textContent)).click()"); pg.wait_for_timeout(100)
    lab = pg.evaluate("[...document.querySelectorAll('button')].find(b=>/übernommen|Ganzen Bericht/.test(b.textContent)).textContent")
    check("Diktat: nach Stopp 'Wird übernommen …'", "übernommen" in lab, lab)
    pg.wait_for_timeout(2200); check("Diktat: danach wieder 'Ganzen Bericht diktieren'", pg.get_by_role("button", name="Ganzen Bericht diktieren").count() == 1)

    # ---------- Sicherung ----------
    def backup(expect_toast):
        pg.evaluate("go('settings'); nav.sub = 'daten'; render(false)"); pg.wait_for_timeout(400)
        pg.get_by_role("button", name="Sicherung erstellen").click()
        pg.fill(".modal:not(.closing) #pt-in", "testpasswort-123456"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Weiter", exact=True).click()
        pg.fill(".modal:not(.closing) #pt-in", "testpasswort-123456"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Sichern", exact=True).click()
    # (a) Teilen-Fenster abgebrochen
    pg.evaluate("(()=>{window.__sf = saveFile; window.saveFile = async () => { await new Promise(r => setTimeout(r, 700)); return false; };})()")
    backup(None); pg.wait_for_selector("button.busy", timeout=4000); lab = txt(pg, "button.busy")
    check("Sicherung: Fortschritt am Knopf", "Sicherung" in lab or "Bericht" in lab or "verschlüsselt" in lab, lab)
    pg.wait_for_selector(".toast.warn", timeout=15000); t = txt(pg, ".toast.warn") or ""
    check("Sicherung abgebrochen: KEINE Erfolgsmeldung, sondern Warnung mit rotem Kreuz", "Nicht gespeichert" in t and pg.locator(".toast.ok").count() == 0 and pg.locator(".toast.warn .ckicon.bad").count() == 1, t)
    check("Sicherung abgebrochen: 'letzte Sicherung' bleibt unverändert", pg.evaluate("S.settings.lastBackup") is None, pg.evaluate("S.settings.lastBackup"))
    # (b) echt gespeichert
    pg.evaluate("(()=>{window.saveFile = async () => true; return 0})()"); pg.get_by_role("button", name="Sicherung erstellen").click()
    pg.fill(".modal:not(.closing) #pt-in", "testpasswort-123456"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Weiter", exact=True).click()
    pg.fill(".modal:not(.closing) #pt-in", "testpasswort-123456"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Sichern", exact=True).click()
    pg.wait_for_selector(".toast.ok", timeout=15000); check("Sicherung gespeichert: Erfolgsmeldung mit Haken", "Sicherung erstellt" in txt(pg, ".toast.ok"))
    check("Sicherung gespeichert: 'letzte Sicherung' gesetzt", pg.evaluate("S.settings.lastBackup") is not None)
    check("Keine JavaScript-Fehler", not errs, errs)
    pg.evaluate("indexedDB.deleteDatabase('bautagebuch-dev')"); b.close()
print("\nALLES GUT" if ok else "\nES GIBT FEHLER"); sys.exit(0 if ok else 1)
