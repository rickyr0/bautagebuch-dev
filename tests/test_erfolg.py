"""Runde 3: Erfolgs-Haken + Puls, Meldungen ersetzen sich, einfache Meldungen ohne Animation.
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_erfolg.py"""
import sys, time
from playwright.sync_api import sync_playwright, expect
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
def run(reduce):
    tag = "[reduziert] " if reduce else ""
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce" if reduce else "no-preference").new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e))); pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
        # Baustelle speichern -> Erfolgsmeldung mit Haken
        pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Test"); t0 = time.time()
        pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_selector(".toast.ok"); dt = (time.time() - t0) * 1000
        check(tag + f"Erfolgsmeldung sofort ({dt:.0f} ms)", dt < 400)
        check(tag + "Text 'Baustelle angelegt'", "Baustelle angelegt" in pg.locator(".toast.ok").inner_text())
        pg.wait_for_timeout(600)
        st = pg.evaluate("(()=>{const t=document.querySelector('.toast.ok'),k=t.querySelector('.tick');return {off:getComputedStyle(k).strokeDashoffset,an:getComputedStyle(t).animationName,tr:getComputedStyle(t).transform,op:getComputedStyle(t).opacity}})()")
        check(tag + "Haken ist fertig gezeichnet", float(st["off"].replace("px", "")) == 0, st)
        if reduce: check(tag + "ohne Puls-Animation", st["an"] == "none", st)
        else: check("Puls-Animation läuft/lief (pulseToast)", st["an"] == "pulseToast", st)
        check(tag + "Meldung nach dem Puls normal groß und sichtbar", st["op"] == "1" and "matrix(1, 0, 0, 1, " in st["tr"], st)
        pg.wait_for_timeout(3000); check(tag + "Meldung verschwindet nach ca. 3 s", pg.locator(".toast").count() == 0)
        # Ersetzen statt Stapeln
        pg.evaluate("toast('Erste'); toast('Zweite'); toast('Dritte', true)")
        n = pg.evaluate("[...document.querySelectorAll('.toast')].map(e=>e.textContent)")
        check(tag + "Neue Meldung ersetzt die alte sofort (nur eine übrig)", n == ["Dritte"], n)
        # Fremde Toasts (Update-Hinweis) bleiben
        pg.evaluate("document.body.append(Object.assign(document.createElement('div'),{className:'toast',id:'upd',textContent:'Neue Version'})); toast('x')")
        check(tag + "Update-Hinweis wird nicht weggeräumt", pg.locator("#upd").count() == 1); pg.evaluate("document.querySelector('#upd').remove()")
        # Einfache Meldung: ohne Animation
        pg.evaluate("toast('einfach')"); an = pg.evaluate("getComputedStyle(document.querySelector('.toast')).animationName")
        check(tag + "Einfache Meldung ohne Animation (häufige Aktion)", an == "none" and pg.locator(".toast .ckicon").count() == 0, an)
        # Auge zweimal schnell: nur eine Meldung
        pg.get_by_text("Test").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(700)
        eye = pg.locator("button.eye").first; eye.click(); eye.click(); pg.wait_for_timeout(100)
        check(tag + "Auge zweimal getippt: nur eine Meldung", pg.locator(".toast").count() == 1, pg.locator(".toast").count())
        check(tag + "Es gilt die neueste Meldung (wieder angezeigt)", "wieder angezeigt" in pg.locator(".toast").inner_text())
        # Bericht abschließen
        pg.evaluate("(r=>{r.signBL='%s';saveR(r);render()})(S.reports[0])" % PNG); pg.wait_for_timeout(300)
        pg.get_by_role("button", name="Abschließen", exact=True).click(); pg.locator(".modal:not(.closing)").get_by_role("button", name="Abschließen", exact=True).click()
        pg.wait_for_selector(".toast.ok"); check(tag + "Bericht abschließen: Erfolgsmeldung", "Bericht abgeschlossen" in pg.locator(".toast.ok").inner_text())
        # Fehlermeldungen sind Warnungen (rotes Kreuz)
        pg.evaluate("toast('PDF fehlgeschlagen: Test', 'warn')"); check(tag + "Warnung: rotes Kreuz, Rolle 'alert'", pg.locator(".toast.warn .ckicon.bad").count() == 1 and pg.locator(".toast[role=alert]").count() == 1)
        import re, os
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app.js"), encoding="utf-8").read()
        plain = re.findall(r'toast\("[^"]*(?:fehlgeschlagen|nicht möglich|nicht verfügbar|Falsche|beschädigt)[^;]*?\);', src)
        check(tag + f"Alle {len(plain)} Fehlermeldungen im Code sind Warnungen", len(plain) >= 10 and all('"warn"' in x for x in plain), [x for x in plain if '"warn"' not in x])
        check(tag + "Keine JavaScript-Fehler", not errs, errs)
        pg.evaluate("indexedDB.deleteDatabase('bautagebuch-dev')"); b.close()
run(False); run(True)
print("\nALLES GUT" if ok else "\nES GIBT FEHLER"); sys.exit(0 if ok else 1)
