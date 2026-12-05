"""Prüft, dass Live und Dev sich NICHT stören (gleiche Adresse, getrennte Pfade).
Vorher: tests/serve.sh <Live-Ordner> <Dev-Ordner> starten. Aufruf: python3 -I tests/test_isolation.py"""
import sys, os, json, tempfile
from playwright.sync_api import sync_playwright, expect
BASE = "http://localhost:8765"; LIVE = BASE + "/bautagebuch/"; DEV = BASE + "/bautagebuch-dev/"
ok = True
VERS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "version.json")))["version"]
def check(name, cond, info=""):
    global ok; ok &= bool(cond); print(("OK    " if cond else "FEHLER"), name, info if not cond else "")

def idb_names(pg): return pg.evaluate("indexedDB.databases().then(l=>l.map(d=>d.name).sort())")
def idb_count(pg, db, store):
    return pg.evaluate("""([db,st])=>new Promise((res,rej)=>{const r=indexedDB.open(db);r.onsuccess=()=>{const d=r.result;
      if(!d.objectStoreNames.contains(st)){d.close();return res(-1)}
      const q=d.transaction(st).objectStore(st).count();q.onsuccess=()=>{d.close();res(q.result)}};r.onerror=()=>rej(r.error)})""", [db, st := store])
def new_project(pg, name):
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", name); pg.get_by_role("button", name="Speichern").click()
    expect(pg.get_by_text(name).first).to_be_visible(); pg.wait_for_timeout(800)

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
    errs = []
    def page(url):
        pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(url); pg.wait_for_selector("text=Baustellen"); return pg

    # 1) Live anlegen + Daten
    live = page(LIVE); pg_live_title = live.title()
    check("Live: Name unverändert", pg_live_title == "Bautagebuch", pg_live_title)
    check("Live: kein DEV-Band", live.locator(".devband").count() == 0)
    new_project(live, "LIVE-Baustelle")
    check("Live: Datenbank 'bautagebuch' hat 1 Baustelle", idb_count(live, "bautagebuch", "projects") == 1)

    # 2) Dev öffnen: leer, eigene Datenbank
    dev = page(DEV)
    check("Dev: Titel", dev.title() == "Bautagebuch DEV", dev.title())
    check("Dev: DEV-Band sichtbar", dev.locator(".devband").is_visible())
    check("Dev: zeigt keine Live-Baustelle", dev.get_by_text("LIVE-Baustelle").count() == 0)
    names = idb_names(dev)
    check("Beide Datenbanken existieren getrennt", names == ["bautagebuch", "bautagebuch-dev"], names)
    check("Dev-Datenbank ist leer", idb_count(dev, "bautagebuch-dev", "projects") == 0)

    # 3) Dev schreibt -> Live bleibt unberührt
    new_project(dev, "DEV-Baustelle")
    check("Dev: Datenbank 'bautagebuch-dev' hat 1 Baustelle", idb_count(dev, "bautagebuch-dev", "projects") == 1)
    check("Live-Datenbank weiterhin genau 1 Baustelle", idb_count(dev, "bautagebuch", "projects") == 1)
    live.reload(); live.wait_for_selector("text=Baustellen")
    check("Live zeigt nur die eigene Baustelle", live.get_by_text("LIVE-Baustelle").count() >= 1 and live.get_by_text("DEV-Baustelle").count() == 0)

    # 4) Service Worker / Cache getrennt
    for pg in (live, dev): pg.reload(); pg.wait_for_timeout(1500)
    live_sw = live.evaluate("navigator.serviceWorker.getRegistration().then(r=>r&&r.scope)")
    dev_sw = dev.evaluate("navigator.serviceWorker.getRegistration().then(r=>r&&r.scope)")
    check("Service-Worker-Bereiche getrennt", live_sw == LIVE and dev_sw == DEV, (live_sw, dev_sw))
    caches_ = live.evaluate("caches.keys()")
    check("Eigener Cache-Name in Dev", "bautagebuch-dev-" + VERS in caches_ and "bautagebuch-dev-meta" in caches_ and "bautagebuch-v12" in caches_, caches_)

    # 5) Dev-App räumt den Cache der Live-App nicht ab (Dev-Update-Aufräumen)
    dev.evaluate("caches.open('bautagebuch-v99-test')")  # fremder Cache der Live-Reihe
    dev.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.update())"); dev.wait_for_timeout(500)
    check("Dev löscht keine fremden Caches", "bautagebuch-v99-test" in dev.evaluate("caches.keys()"))
    dev.evaluate("caches.delete('bautagebuch-v99-test')")

    # 6) Manifest
    mf = json.loads(dev.evaluate("fetch('manifest.webmanifest').then(r=>r.text())"))
    check("Manifest: Name/Scope/Start Dev", mf["name"] == "Bautagebuch DEV" and mf["scope"] == "./" and mf["start_url"] == "./" and mf["theme_color"] == "#1f6fd0")
    check("Manifest im Dev-Pfad aufgelöst", dev.evaluate("new URL(document.querySelector('link[rel=manifest]').href).pathname") == "/bautagebuch-dev/manifest.webmanifest")

    # 7) Sicherung aus Live erstellen -> in Dev einlesen -> Live unverändert
    live.get_by_role("button", name="Einstellungen").click()
    live.get_by_role("button", name="Sicherung erstellen").click()
    live.fill(".modal:not(.closing) #pt-in", "testpasswort-123456"); live.locator(".modal:not(.closing)").get_by_role("button", name="Weiter", exact=True).click()
    live.fill(".modal:not(.closing) #pt-in", "testpasswort-123456")
    with live.expect_download(timeout=30000) as d: live.locator(".modal:not(.closing)").get_by_role("button", name="Sichern", exact=True).click()
    path = os.path.join(tempfile.mkdtemp(), d.value.suggested_filename); d.value.save_as(path)
    check("Live-Sicherung heißt wie bisher", os.path.basename(path).startswith("Bautagebuch-Sicherung-"), os.path.basename(path))
    dev.reload(); dev.wait_for_selector("text=Baustellen")
    dev.get_by_role("button", name="Einstellungen").click(); dev.wait_for_timeout(500); dev.locator(".list-item").filter(has=dev.get_by_text("Daten", exact=True)).click(); dev.wait_for_timeout(500)
    dev.set_input_files("input[type=file][accept*='zip'], input[type=file]:not([accept*='image'])", path)
    dev.fill(".modal:not(.closing) #pt-in", "testpasswort-123456"); dev.locator(".modal:not(.closing)").get_by_role("button", name="Öffnen", exact=True).click()
    dev.locator(".modal:not(.closing)").get_by_role("button", name="Einlesen", exact=True).click(); dev.wait_for_timeout(1200)
    check("Dev hat nach dem Einlesen 2 Baustellen", idb_count(dev, "bautagebuch-dev", "projects") == 2)
    check("Live weiterhin 1 Baustelle", idb_count(dev, "bautagebuch", "projects") == 1)

    # 8) Dev-Sicherung heißt anders
    dev.get_by_role("button", name="Sicherung erstellen").click()
    dev.fill(".modal:not(.closing) #pt-in", "testpasswort-123456"); dev.locator(".modal:not(.closing)").get_by_role("button", name="Weiter", exact=True).click()
    dev.fill(".modal:not(.closing) #pt-in", "testpasswort-123456")
    with dev.expect_download(timeout=30000) as d2: dev.locator(".modal:not(.closing)").get_by_role("button", name="Sichern", exact=True).click()
    check("Dev-Sicherung heißt Bautagebuch-DEV-Sicherung-…", d2.value.suggested_filename.startswith("Bautagebuch-DEV-Sicherung-"), d2.value.suggested_filename)

    # 9) 'Alle Daten löschen' in Dev lässt Live in Ruhe
    dev.get_by_role("button", name="Alle Daten löschen", exact=True).click()
    dev.locator(".modal:not(.closing)").get_by_role("button", name="Weiter", exact=True).click(); dev.locator(".modal:not(.closing)").get_by_role("button", name="Alles löschen", exact=True).click(); dev.wait_for_timeout(800)
    check("Dev leer nach Löschen", idb_count(dev, "bautagebuch-dev", "projects") == 0)
    check("Live-Daten nach Dev-Löschen noch da", idb_count(dev, "bautagebuch", "projects") == 1)

    # 10) Umgekehrt: Live löschen lässt Dev in Ruhe
    new_project(dev, "DEV-Baustelle-2")
    live.reload(); live.wait_for_selector("text=Baustellen"); live.get_by_role("button", name="Einstellungen").click()
    live.get_by_role("button", name="Alle Daten löschen", exact=True).click(); live.locator(".modal:not(.closing)").get_by_role("button", name="Weiter", exact=True).click(); live.locator(".modal:not(.closing)").get_by_role("button", name="Alles löschen", exact=True).click(); live.wait_for_timeout(800)
    check("Live leer nach Löschen", idb_count(live, "bautagebuch", "projects") == 0)
    check("Dev-Daten nach Live-Löschen noch da", idb_count(live, "bautagebuch-dev", "projects") == 1)

    check("Keine JavaScript-Fehler", not errs, errs)
    b.close()
print("\nALLES GUT" if ok else "\nES GIBT FEHLER"); sys.exit(0 if ok else 1)
