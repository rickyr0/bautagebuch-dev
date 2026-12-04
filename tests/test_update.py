"""Runde 4a: Updates werden nur auf Knopfdruck übernommen. Simuliert eine Veröffentlichung, indem eine
Kopie der Dev-App nach dem ersten Start auf eine neue Versionsnummer gesetzt wird.
Aufruf: python3 -I tests/test_update.py   (startet seinen eigenen Server auf Port 8766)"""
import sys, os, re, shutil, tempfile, threading, functools, http.server, json
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.abspath(os.path.join(HERE, ".."))
ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
root = tempfile.mkdtemp(); site = os.path.join(root, "bautagebuch-dev")
shutil.copytree(SRC, site, ignore=shutil.ignore_patterns(".git", "tests"))
CACHE_SECONDS = [600]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self): self.send_header("Cache-Control", "max-age=%d" % CACHE_SECONDS[0] if CACHE_SECONDS[0] else "no-cache"); super().end_headers()  # wie GitHub Pages: 10 Minuten Zwischenspeicher
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8766), functools.partial(H, directory=root)); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://localhost:8766/bautagebuch-dev/"
def ver(v):
    for f, pat in (("app.js", r'version: "[0-9.]+", basis'), ("version.json", r'"[0-9.]+"}')):
        p = os.path.join(site, f); s = open(p).read()
        s = re.sub(pat, 'version: "%s", basis' % v if f == "app.js" else '"%s"}' % v, s, count=1); open(p, "w").write(s)
    p = os.path.join(site, "app.js"); s = open(p).read(); open(p, "w").write(s + "\n/* build " + v + " */\n")
cur = json.load(open(os.path.join(site, "version.json")))["version"]; NEW = "9.9.9"
running = lambda pg: pg.evaluate("VERSION")
def wait_ver(pg, v, tries=60):  # (wait_for_function geht wegen der Sicherheitsregeln der App nicht)
    for _ in range(tries):
        try:
            if running(pg) == v: return
        except Exception: pass
        pg.wait_for_timeout(250)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}); ctx.set_default_timeout(60000); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector("text=Baustellen"); 
    pg.wait_for_timeout(2500)
    caches_ = pg.evaluate("caches.keys()")
    check("Erster Start: Stand festgehalten (Cache + Pin)", ("bautagebuch-dev-" + cur) in caches_ and "bautagebuch-dev-meta" in caches_, caches_)
    check("Erster Start: läuft auf " + cur, running(pg) == cur)
    # Daten anlegen, damit wir sehen, dass Updates sie nicht anfassen
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Updatetest"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1200)
    # Offline läuft die App aus dem Speicher
    pg.reload(); pg.wait_for_selector("text=Baustellen"); ctx.set_offline(True); pg.reload(); pg.wait_for_selector("text=Baustellen")
    check("Offline: App startet aus dem Speicher", running(pg) == cur); ctx.set_offline(False)
    # --- Veröffentlichung simulieren ---
    ver(NEW)
    pg.reload(); pg.wait_for_selector("text=Baustellen"); pg.wait_for_selector("text=Neue Version " + NEW, timeout=8000)
    check("Hinweis 'Neue Version' erscheint (trotz 10-Minuten-Zwischenspeicher)", True)
    check("ABER: App läuft weiter auf der alten Version", running(pg) == cur, running(pg))
    # Schließen und neu öffnen = neue Seite im selben Browser-Profil
    pg.close(); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(URL); pg.wait_for_selector("text=Baustellen")
    check("Neu gestartet: immer noch die alte Version (kein Auto-Update)", running(pg) == cur, running(pg))
    pg.wait_for_selector("text=Neue Version " + NEW, timeout=8000)
    # Update ohne Netz: darf nichts kaputt machen
    ctx.set_offline(True); pg.get_by_role("button", name="Jetzt aktualisieren").click(); pg.wait_for_selector("text=Update nicht möglich", timeout=8000); ctx.set_offline(False)
    check("Update ohne Netz: Meldung, alter Stand bleibt gültig, kein Halb-Download", sorted(pg.evaluate("caches.keys()")) == sorted(["bautagebuch-dev-" + cur, "bautagebuch-dev-meta"]), pg.evaluate("caches.keys()"))
    pg.reload(); pg.wait_for_selector("text=Baustellen"); check("Nach gescheitertem Update: läuft weiter auf " + cur, running(pg) == cur, running(pg))
    pg.wait_for_selector("text=Neue Version " + NEW, timeout=8000)
    # Update mit Netz
    pg.get_by_role("button", name="Jetzt aktualisieren").click(); wait_ver(pg, NEW)
    check("Nach Tipp auf 'Jetzt aktualisieren': neue Version " + NEW, running(pg) == NEW)
    check("Alter Datei-Stand wurde aufgeräumt", sorted(pg.evaluate("caches.keys()")) == sorted(["bautagebuch-dev-" + NEW, "bautagebuch-dev-meta"]), pg.evaluate("caches.keys()"))
    check("Daten sind nach dem Update noch da", pg.get_by_text("Updatetest").count() >= 1)
    pg.reload(); pg.wait_for_selector("text=Baustellen"); check("Nach Neustart bleibt die neue Version", running(pg) == NEW)
    ctx.set_offline(True); pg.reload(); pg.wait_for_selector("text=Baustellen"); check("Offline mit neuer Version", running(pg) == NEW); ctx.set_offline(False)
    # Alle Caches von außen gelöscht (z. B. durch die Live-App): App startet trotzdem und holt sich den Stand neu
    pg.evaluate("caches.keys().then(k=>Promise.all(k.map(n=>caches.delete(n))))"); pg.reload(); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(2500)
    check("Caches fremd gelöscht: App startet, Stand wird neu festgehalten", running(pg) == NEW and ("bautagebuch-dev-" + NEW) in pg.evaluate("caches.keys()"), pg.evaluate("caches.keys()"))
    check("Keine JavaScript-Fehler", not errs, errs); b.close()
# --- Übergang: jetzige Dev-App (alter Service Worker, Stand 0.4.0 aus Git) -> neue Technik ---
import subprocess
OLD = subprocess.run(["git", "-C", SRC, "rev-list", "-n", "1", "99b9046"], capture_output=True, text=True).stdout.strip()
if OLD:
    shutil.rmtree(site); os.makedirs(site)
    for f in ["index.html", "app.js", "sw.js", "manifest.webmanifest", "version.json", "icon-192.png", "icon-512.png", "apple-touch-icon.png"]:
        open(os.path.join(site, f), "wb").write(subprocess.run(["git", "-C", SRC, "show", OLD + ":" + f], capture_output=True).stdout)
    b2 = p2 = None
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs2 = []; pg.on("pageerror", lambda e: errs2.append(str(e)))
        pg.goto(URL); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(2000); pg.reload(); pg.wait_for_selector("text=Baustellen")
        check("Übergang: alter Stand läuft", running(pg) == "0.4.0", running(pg))
        pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "AlteDaten"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1200)
        for f in ["index.html", "app.js", "sw.js", "manifest.webmanifest", "version.json"]:  # neue Dateien veröffentlichen
            shutil.copy(os.path.join(SRC, f), os.path.join(site, f))
        CACHE_SECONDS[0] = 0; ctx.new_cdp_session(pg).send("Network.clearBrowserCache")  # "10 Minuten später": Zwischenspeicher der alten Dateien ist abgelaufen
        pg.reload(); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(3500)
        if running(pg) == "0.4.0": pg.reload(); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(3500)
        check("Übergang: neuer Stand läuft (einmalig automatisch)", running(pg) == cur, running(pg))
        names = pg.evaluate("caches.keys()"); check("Übergang: Pin gesetzt", "bautagebuch-dev-meta" in names and ("bautagebuch-dev-" + cur) in names, names)
        check("Übergang: Daten noch da", pg.get_by_text("AlteDaten").count() >= 1)
        ctx.set_offline(True); pg.reload(); pg.wait_for_selector("text=Baustellen"); check("Übergang: offline ok", running(pg) == cur); ctx.set_offline(False)
        check("Übergang: keine JavaScript-Fehler", not errs2, errs2); b.close()
else: print("ÜBERSPRUNGEN Übergangstest (Git-Stand 99b9046 nicht gefunden)")
srv.shutdown(); shutil.rmtree(root, ignore_errors=True)
print("\nALLES GUT" if ok else "\nES GIBT FEHLER"); sys.exit(0 if ok else 1)
