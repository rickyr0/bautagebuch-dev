"""Misst, ob alle bedienbaren Elemente groß genug sind (Handschuhe: mindestens 48 px).
Vorher: tests/serve.sh <Live-Ordner> <Dev-Ordner>. Aufruf: python3 -I tests/test_fitts.py"""
import sys
from playwright.sync_api import sync_playwright, expect
DEV = "http://localhost:8765/bautagebuch-dev/"; MIN = 47.5
ok = True
MEASURE = """() => [...document.querySelectorAll('button, select, input:not([type=hidden]):not([type=file]):not([type=checkbox]):not([type=radio]), label:has(input[type=radio]), summary, [role=button]')]
  .filter(e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && !e.closest('[aria-hidden=true]') && !e.closest('.devband'); })
  .map(e => { const r = e.getBoundingClientRect(); return {t: (e.getAttribute('aria-label') || e.textContent || e.tagName).trim().slice(0, 30), tag: e.tagName, w: Math.round(r.width), h: Math.round(r.height)}; })"""
def check_view(pg, name):
    global ok
    small = [m for m in pg.evaluate(MEASURE) if m["h"] < MIN or m["w"] < MIN]
    print(("OK    " if not small else "FEHLER"), name, "" if not small else small); ok &= not small
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    check_view(pg, "Startseite")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Testbaustelle"); pg.wait_for_timeout(450); check_view(pg, "Dialog Neue Baustelle")
    pg.get_by_role("button", name="Speichern").click(); expect(pg.get_by_text("Testbaustelle").first).to_be_visible(); pg.wait_for_timeout(800)
    pg.get_by_text("Testbaustelle").first.click(); pg.wait_for_selector("text=Berichte (0)"); check_view(pg, "Baustelle (Tabs)")
    pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(800)
    for t in ["+ Person", "+ Gerät"]:
        try: pg.get_by_role("button", name=t, exact=True).first.click(timeout=2000)
        except Exception: pass
    for sec in pg.locator("details.sec:not([open]) > summary").all():
        try: sec.click(timeout=1500)
        except Exception: pass
    pg.wait_for_timeout(300); check_view(pg, "Bericht (alle Abschnitte offen)")
    pg.go_back() if False else None
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen"); pg.get_by_role("button", name="Einstellungen").click(); pg.wait_for_timeout(300)
    for sec in pg.locator("details:not([open]) > summary").all():
        try: sec.click(timeout=1500)
        except Exception: pass
    check_view(pg, "Einstellungen (alles offen)")
    rb = pg.evaluate("[...document.querySelectorAll('.back')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height)]})")
    print("OK    " if all(w==h for w,h in rb) else "FEHLER", "Runde Knöpfe sind wirklich rund (Breite = Höhe)", rb); ok &= all(w==h for w,h in rb)
    print("OK    " if not errs else "FEHLER", "Keine JavaScript-Fehler", errs or ""); ok &= not errs
    pg.evaluate("indexedDB.deleteDatabase('bautagebuch-dev')"); b.close()
print("\nALLES GUT" if ok else "\nES GIBT FEHLER"); sys.exit(0 if ok else 1)
