"""Berichts-Abschnitte klappen weich auf und zu. Vorher tests/serve.sh. Aufruf: python3 -I tests/test_aufklappen.py"""
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
def run(b, reduce):
    tag = "[reduziert] " if reduce else ""
    ctx = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce" if reduce else "no-preference"); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Klapp"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(1000)
    pg.get_by_text("Klapp").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.wait_for_timeout(500); pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(1200)
    d = pg.locator("details.sec", has_text="Personal").first; s = d.locator("summary")
    check(tag + "Personal ist zu", d.evaluate("e => e.open") is False)
    s.click(); pg.wait_for_timeout(120)
    hh = d.locator(".body").evaluate("e => e.getBoundingClientRect().height"); n = d.locator(".body").evaluate("e => e.getAnimations().length")
    if reduce: check(tag + "Aufklappen ohne Animation", n == 0 and d.evaluate("e => e.open"), n)
    else: check("Aufklappen: Höhe läuft mit (Animation, Höhe nicht 0)", n == 1 and hh > 5 and d.evaluate("e => e.open"), (n, hh))
    pg.wait_for_timeout(450)
    full = d.locator(".body").evaluate("e => e.getBoundingClientRect().height")
    check(tag + "Danach voll offen, ohne Reste (kein overflow:hidden, keine Animation)", full > 40 and d.locator(".body").evaluate("e => e.style.overflow === '' && e.getAnimations().length === 0"), full)
    check(tag + "Zustand gemerkt (S.open)", pg.evaluate("S.open.personal") is True)
    s.click(); pg.wait_for_timeout(120)
    if not reduce: check("Zuklappen: noch kurz sichtbar, läuft", d.evaluate("e => e.open") and d.locator(".body").evaluate("e => e.getAnimations().length") == 1)
    pg.wait_for_timeout(450)
    check(tag + "Danach zu", d.evaluate("e => e.open") is False and pg.evaluate("S.open.personal") is False)
    # Auge klappt nicht auf/zu
    eye = pg.locator("details.sec", has_text="Geräte").first.locator("button.eye"); before = pg.locator("details.sec", has_text="Geräte").first.evaluate("e => e.open")
    eye.click(); pg.wait_for_timeout(500)
    check(tag + "Auge-Tippen klappt nicht auf/zu", pg.locator("details.sec", has_text="Geräte").first.evaluate("e => e.open") == before)
    # Doppeltipp schnell
    s.click(); s.click(); pg.wait_for_timeout(700)
    check(tag + "Schnelles Doppeltippen: Zustand bleibt in sich stimmig", d.evaluate("e => e.open") == pg.evaluate("S.open.personal"))
    check(tag + "keine JavaScript-Fehler", not errs, errs); ctx.close()
with sync_playwright() as p:
    b = p.chromium.launch(); run(b, False); run(b, True); b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
