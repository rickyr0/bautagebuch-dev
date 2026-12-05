"""Runde 7: Wischen (zurück, Einstellungen), Gummiband, Herunterziehen = Update suchen.
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_wischen.py"""
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
def mk(b, reduce=False):
    ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, reduced_motion="reduce" if reduce else "no-preference"); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.errs = errs; pg.cdp = ctx.new_cdp_session(pg); return pg
def touch(pg, kind, x, y):
    pg.cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if kind == "touchEnd" else [{"x": x, "y": y}]})
def drag(pg, x0, y0, x1, y1, release=True, steps=8):
    touch(pg, "touchStart", x0, y0)
    for i in range(1, steps + 1): touch(pg, "touchMove", x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps); pg.wait_for_timeout(16)
    if release: touch(pg, "touchEnd", x1, y1)
def text(pg): return pg.inner_text("#app")
def setup(pg):
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Wisch"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
    pg.get_by_text("Wisch").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.wait_for_timeout(300)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = mk(b); setup(pg)
    # 1) Halb wischen und loslassen -> bleibt, federt zurück
    drag(pg, 40, 400, 140, 410, release=False); pg.wait_for_timeout(50)
    st = pg.evaluate("[document.getElementById('app').classList.contains('sw'), getComputedStyle(document.getElementById('app')).getPropertyValue('--sx'), document.querySelectorAll('.swl.prev').length]")
    check("Wischen nach rechts: Seite folgt dem Finger (sw, --sx ~100, Vorschau da)", st[0] and abs(float(st[1].replace("px", "")) - 100) < 15 and st[2] == 1, st)
    check("Vorschau zeigt die Startseite darunter", "Baustellen" in pg.inner_text(".swl.prev"))
    touch(pg, "touchEnd", 140, 410); pg.wait_for_timeout(500)
    check("Zu kurz gewischt: bleibt auf der Seite, alles aufgeräumt", "Berichte (0)" in text(pg) and pg.evaluate("document.querySelectorAll('.swl,.swpage').length") == 0 and not pg.evaluate("document.getElementById('app').classList.contains('sw')"))
    # 2) Weit wischen -> zurück zur Startseite
    drag(pg, 40, 400, 330, 410); pg.wait_for_timeout(600)
    check("Weit nach rechts gewischt: zurück auf der Startseite", "Baustellen" in text(pg) and "Berichte (0)" not in text(pg), text(pg)[:60])
    check("danach aufgeräumt", pg.evaluate("document.querySelectorAll('.swl,.swpage').length") == 0 and pg.evaluate("document.querySelectorAll('#app>div>*').length>0") and pg.evaluate("getComputedStyle(document.querySelector('#app>div>header')).transform") == "none")
    # 3) Startseite: nach links -> Einstellungen
    drag(pg, 330, 650, 250, 660, release=False); pg.wait_for_timeout(50)
    check("Nach links: Einstellungen werden hereingezogen", pg.evaluate("document.querySelectorAll('.swl.next').length") == 1 and "Einstellungen" in pg.inner_text(".swl.next").upper().title() or "EINSTELLUNGEN" in pg.inner_text(".swl.next").upper())
    touch(pg, "touchEnd", 250, 660); pg.wait_for_timeout(500)
    check("Zu kurz: Startseite bleibt", "Baustellen" in text(pg) and pg.evaluate("document.querySelectorAll('.swl').length") == 0)
    drag(pg, 350, 650, 40, 660); pg.wait_for_timeout(600)
    check("Weit nach links: Einstellungen offen", "Datenschutz" in text(pg) or "App-Sperre" in text(pg), text(pg)[:60])
    drag(pg, 40, 400, 330, 410); pg.wait_for_timeout(600)
    check("Einstellungen: nach rechts wischen -> Startseite", "Baustellen" in text(pg))
    # 4) Herunterziehen: Update suchen
    drag(pg, 200, 300, 200, 520, release=False); pg.wait_for_timeout(60)
    y = float(pg.evaluate("getComputedStyle(document.getElementById('app')).getPropertyValue('--sy')").replace('px', '') or 0)
    check("Herunterziehen: Inhalt gibt gummiartig nach (0 < y < Zugweg)", 40 < y < 220, y)
    check("Hinweis 'Loslassen, um nach Updates zu suchen' erscheint", "Loslassen" in pg.inner_text(".ptr"), pg.inner_text(".ptr"))
    touch(pg, "touchEnd", 200, 520); pg.wait_for_timeout(300)
    check("Beim Loslassen: 'Suche Update …' sichtbar", "Suche nach Updates" in (pg.inner_text(".ptr") if pg.locator(".ptr").count() else ""))
    pg.wait_for_selector(".toast", timeout=5000); pg.wait_for_timeout(100)
    check("Kein neues Update: Meldung 'neueste Version'", "neueste Version" in pg.inner_text(".toast"), pg.inner_text(".toast"))
    pg.wait_for_timeout(900)
    check("Danach federt alles zurück, aufgeräumt", pg.evaluate("document.querySelectorAll('.ptr').length") == 0 and not pg.evaluate("document.getElementById('app').classList.contains('sw')"))
    # Kurz ziehen: nichts
    drag(pg, 200, 300, 200, 340); pg.wait_for_timeout(500)
    check("Zu kurz gezogen: keine Update-Suche", pg.locator(".ptr").count() == 0)
    # Netzfehler
    pg.route("**/version.json*", lambda r: r.abort()); pg.wait_for_timeout(6000)
    drag(pg, 200, 300, 200, 560); pg.wait_for_selector(".toast.warn, .toast:has-text('nicht möglich')", timeout=6000)
    check("Ohne Netz: rote Meldung 'Update-Suche nicht möglich'", "nicht möglich" in pg.inner_text(".toast"), pg.inner_text(".toast"))
    pg.unroute("**/version.json*"); pg.wait_for_timeout(1200)
    # 5) Neue Version: Hinweis mit Knopf
    pg.route("**/version.json*", lambda r: r.fulfill(status=200, content_type="application/json", body='{"version":"9.9.9"}')); pg.wait_for_timeout(2500)
    drag(pg, 200, 300, 200, 560); pg.wait_for_selector(".news", timeout=6000); pg.wait_for_timeout(1200)
    check("Neue Version: Update-Hinweis mit Knopf", "9.9.9" in pg.inner_text(".news") and pg.get_by_role("button", name="Jetzt aktualisieren").count() == 1)
    drag(pg, 200, 300, 200, 560); pg.wait_for_timeout(2500)
    check("Zweites Herunterziehen erzeugt keinen zweiten Hinweis", pg.locator(".news .nitem:has-text('Neue Version')").count() == 1)
    pg.unroute("**/version.json*")
    # 6) Gummiband auf Unterseite (Baustelle): oben ziehen
    pg.evaluate("S.update = null")
    pg.get_by_text("Wisch").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.wait_for_timeout(300)
    drag(pg, 200, 300, 200, 480, release=False); pg.wait_for_timeout(60)
    y = float(pg.evaluate("getComputedStyle(document.getElementById('app')).getPropertyValue('--sy')").replace('px', '') or 0)
    check("Unterseite: Gummiband oben (y>0), Kopfzeile bleibt stehen", y > 30 and pg.evaluate("getComputedStyle(document.querySelector('#app header.top')).transform") == "none", y)
    touch(pg, "touchEnd", 200, 480); pg.wait_for_timeout(600)
    check("Gummiband: danach alles wieder an Ort und Stelle", not pg.evaluate("document.getElementById('app').classList.contains('sw')") and pg.evaluate("getComputedStyle(document.querySelector('#app>div>*:nth-child(3)')).transform") == "none")
    # --- 0.8.1 ---
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen"); pg.wait_for_timeout(500)
    drag(pg, 40, 650, 330, 660); pg.wait_for_timeout(500)
    check("Startseite: Wischen nach rechts tut nichts (Zahnrad ist kein Zurück)", "Baustellen" in text(pg) and pg.locator(".swl").count() == 0 and pg.evaluate("document.querySelectorAll('.swl,.swpage').length") == 0)
    check("Nativer Überzug ist aus (overscroll-behavior)", pg.evaluate("getComputedStyle(document.documentElement).overscrollBehaviorY") == "none")
    drag(pg, 200, 700, 200, 400, release=False); pg.wait_for_timeout(60)
    check("Startseite: Nach oben ziehen zeigt keinen Update-Text", pg.locator(".ptr").count() == 0)
    touch(pg, "touchEnd", 200, 400); pg.wait_for_timeout(500)
    # Öffnen mit Animation
    pg.get_by_text("Wisch").first.click(); pg.wait_for_timeout(40)
    n = pg.evaluate("document.getElementById('app').getAnimations().length + [...document.querySelectorAll('#app>div>*')].filter(e=>e.getAnimations().length>0).length")
    check("Baustelle öffnen: Seite bewegt sich herein (Animation läuft)", n > 0, n)
    pg.wait_for_selector("text=Berichte (0)"); pg.wait_for_timeout(400)
    check("Danach keine Animation mehr offen, nichts verschoben", pg.evaluate("document.getElementById('app').getAnimations().length + [...document.querySelectorAll('#app>div>*')].filter(e=>e.getAnimations().length>0).length") == 0)
    # Bericht: Datum nur bis heute
    pg.get_by_text("Anderes Datum").first.click() if pg.get_by_text("Anderes Datum").count() else None
    pg.wait_for_timeout(300)
    if pg.locator("#nd").count():
        mx = pg.evaluate("document.getElementById('nd').max"); import datetime
        check("Datumsfeld: maximal heute", mx == datetime.date.today().isoformat(), mx)
        fut = (datetime.date.today() + datetime.timedelta(days=3)).isoformat()
        pg.fill("#nd", fut); pg.locator(".modal:not(.closing)").get_by_role("button", name="Öffnen").click(); pg.wait_for_timeout(300)
        check("Zukunftstag: keine Öffnung, Hinweis erscheint", pg.locator("#nd").count() == 1 and "früheren Tag" in pg.inner_text(".toast"), pg.inner_text(".toast") if pg.locator(".toast").count() else "kein Hinweis")
        pg.locator(".modal:not(.closing)").get_by_role("button", name="Abbrechen").click(); pg.wait_for_timeout(300)
    else: check("Datumsfeld gefunden", False, "kein #nd")
    # Unterseite: Kopfzeile bleibt bei Zug nach unten und oben
    pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(900)
    drag(pg, 200, 600, 200, 800, release=False); pg.wait_for_timeout(60)
    check("Bericht: Kopfzeile bleibt oben stehen beim Ziehen", pg.evaluate("getComputedStyle(document.querySelector('#app header.top')).transform") == "none" and pg.evaluate("document.querySelector('#app header.top').getBoundingClientRect().top") <= 1)
    touch(pg, "touchEnd", 200, 800); pg.wait_for_timeout(500)
    check("keine JavaScript-Fehler (normal)", not pg.errs, pg.errs)
    # 7) Bewegung reduzieren
    pr = mk(b, reduce=True); setup(pr)
    drag(pr, 40, 400, 330, 410); pr.wait_for_timeout(400)
    check("[reduziert] Wischen nach rechts: sofort zurück, ohne Bewegung", "Baustellen" in text(pr) and pr.evaluate("document.querySelectorAll('.swl,.swpage').length") == 0 and not pr.evaluate("document.getElementById('app').classList.contains('sw')"))
    drag(pr, 350, 650, 40, 660); pr.wait_for_timeout(400)
    check("[reduziert] Wischen nach links: Einstellungen", "Datenschutz" in text(pr) or "App-Sperre" in text(pr))
    check("[reduziert] keine JavaScript-Fehler", not pr.errs, pr.errs)
    b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
