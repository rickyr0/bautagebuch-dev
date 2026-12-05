"""Suche (nur echte Inhalte, Datumsformate, Fundstelle), Suchansicht, leere Karten zu, Auswahlliste scrollbar, Zurück-Pfeil schrumpft. Vorher tests/serve.sh. Aufruf: python3 -I tests/test_suche.py"""
from playwright.sync_api import sync_playwright
DEV = "http://localhost:8765/bautagebuch-dev/"; ok = True
def check(n, c, i=""):
    global ok; ok &= bool(c); print("OK    " if c else "FEHLER", n, "" if c else i)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 390, "height": 844}); pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEV); pg.wait_for_selector("text=Baustellen")
    pg.get_by_text("+ Neue Baustelle").click(); pg.fill("#pf-name", "Suchbau"); pg.locator(".modal:not(.closing)").get_by_role("button", name="Speichern").click(); pg.wait_for_timeout(900)
    pg.get_by_text("Suchbau").first.click(); pg.wait_for_selector("text=Berichte (0)"); pg.wait_for_timeout(400)
    pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(1100)
    # Karten: neuer Bericht = alle leer = alle zu
    check("Leerer Bericht: alle Karten zu", pg.evaluate("[...document.querySelectorAll('details.sec')].every(d => !d.open)"))
    check("Reiter: nur 'Tag' sichtbar mit 3 Karten", pg.evaluate("[...document.querySelectorAll('details.sec')].filter(d => !d.hidden).length") == 3 and pg.locator("[role=tab]").count() == 4)
    # Daten setzen und neu betreten
    pg.evaluate("""() => { const r = S.reports[0]; r.leistungen = [{id:'a1', text:'Messungen nach DIN VDE 0105-100 durchgeführt'},{id:'a2', text:'DIN'},{id:'a3', text:'Kabel nach DIN verlegt'}]; r.besonderes = 'Stromausfall um 10 Uhr'; r.date = '2026-12-04'; saveR(r); }""")
    pg.evaluate("go('project')"); pg.wait_for_timeout(700)
    pg.evaluate("go('report', nav.pid, S.reports[0].id)"); pg.wait_for_timeout(900)
    pg.get_by_role("tab", name="Arbeit").click(); pg.wait_for_timeout(200)
    st = pg.evaluate("Object.fromEntries([...document.querySelectorAll('details.sec')].map(d => [d.querySelector('summary').textContent.slice(0,12), d.open]))")
    check("Karten mit Inhalt offen (Leistungen, Anmerkungen)", any(v for k, v in st.items() if k.startswith("Ausgeführte")) and any(v for k, v in st.items() if k.startswith("Anmerkung")), st)
    check("Leere Karten zu (Personal, Geräte, Material)", not any(v for k, v in st.items() if k.startswith(("Personal", "Geräte", "Material"))), st)
    # leere Karte öffnen, verlassen, wieder rein -> zu
    pg.get_by_role("tab", name="Tag").click(); pg.wait_for_timeout(200); pg.locator("details.sec", has_text="Personal").first.locator("summary").click(); pg.wait_for_timeout(500)
    pg.evaluate("go('project')"); pg.wait_for_timeout(600); pg.evaluate("go('report', nav.pid, S.reports[0].id)"); pg.wait_for_timeout(800)
    check("Leer geöffnete Karte nach Verlassen wieder zu", pg.locator("details.sec", has_text="Personal").first.evaluate("e => !e.open"))
    # Auswahlliste: scrollbar, zeigt alle Treffer
    pg.get_by_role("tab", name="Arbeit").click(); pg.wait_for_timeout(300)
    pg.locator("input.pickbtn").first.click(); pg.wait_for_timeout(500)
    pg.locator(".modal input[type=search]").fill("DIN"); pg.wait_for_timeout(300)
    n = pg.locator(".picklist .list-item").count(); sc = pg.locator(".picklist").evaluate("e => [e.scrollHeight, e.clientHeight, getComputedStyle(e).overflowY]")
    check("Auswahlliste: Treffer + Neu-Eintrag vorhanden", n >= 2, n)
    pg.locator(".modal input[type=search]").fill("e"); pg.wait_for_timeout(300)
    sc = pg.locator(".picklist").evaluate("e => [e.scrollHeight, e.clientHeight, getComputedStyle(e).overflowY]")
    check("Auswahlliste scrollt bei vielen Treffern", sc[0] > sc[1] and sc[2] == "auto", sc)
    # Fenster bleibt oben und gleich groß (mit simulierter Tastatur: kleiner sichtbarer Bereich ist per Stil nachgebildet)
    pg.locator(".modal input[type=search]").fill(""); pg.wait_for_timeout(250)
    r1 = pg.locator(".modal .box").bounding_box(); pg.locator(".modal input[type=search]").fill("zzzz"); pg.wait_for_timeout(250); r2 = pg.locator(".modal .box").bounding_box()
    check("Auswahlfenster: gleiche Größe und Position vor/nach Suche", r1 == r2 and r1["y"] < 40, (r1, r2))
    check("Auswahlfenster: oben ausgerichtet (Klasse top)", pg.locator(".modal.top").count() == 1)
    xb = pg.locator(".modal .sx"); check("X im Auswahlfenster sichtbar bei Text", xb.is_visible())
    xb.click(); pg.wait_for_timeout(250); check("X leert das Feld und blendet sich aus", pg.locator(".modal input[type=search]").input_value() == "" and xb.is_hidden())
    pg.locator(".modal").get_by_role("button", name="Abbrechen").click(); pg.wait_for_timeout(500)
    check("Tätigkeiten einheitlich (alle enden auf Partizip/Verb, kein 'durchgeführt nach')", pg.evaluate("DEFAULT_TAETIGKEITEN.every(t => !/durchgeführt nach/.test(t))") and "Messungen nach DIN VDE 0105-100 durchgeführt" in pg.evaluate("DEFAULT_TAETIGKEITEN"))
    pg.evaluate("go('project')"); pg.wait_for_timeout(700)
    # Baustelle: Suche
    q = pg.locator("input[type=search]").first
    q.fill("din"); pg.wait_for_timeout(300)
    check("Baustelle: Berichtsliste ausgeblendet, nur Ergebnis", pg.locator(".list-item").count() == 1 and pg.get_by_text("Suchergebnisse (1)").count() == 1)
    sn = pg.locator(".list-item .snip").inner_text(); check("Fundstelle zeigt Abschnitt und Stichwort", sn.startswith("Tätigkeiten:") and "weitere" in sn and pg.locator(".snip-m").first.inner_text().lower() == "din", sn)
    for term in ["04.12.2026", "04/12/2026", "2026-12-04", "stromausfall"]:
        q.fill(term); pg.wait_for_timeout(200); check("Suche findet '" + term + "'", pg.locator(".list-item").count() == 1, pg.locator(".list-item").count())
    for term in ["leistungen", "a1", "std", "personal"]:
        q.fill(term); pg.wait_for_timeout(200); check("Interne Namen nicht suchbar: '" + term + "'", pg.locator(".list-item").count() == 0, term)
    pg.evaluate("S.reports[0].pruef = { geraet: 'HT', netz: 'TN-S', pruefer: 'Müller', rows: [] }; S.reports[0].personal = [{id:'q1', name:'Müller Hans', std:'8'}]; saveR(S.reports[0]); render(false)"); pg.wait_for_timeout(500)
    q = pg.locator("input[type=search]").first
    q.fill("müller"); pg.wait_for_timeout(250); sn = pg.locator(".snip").inner_text(); check("Ohne Filter: findet Müller überall (mehrere Fundstellen)", "weitere" in sn, sn)
    q.fill("prüfer+müller"); pg.wait_for_timeout(250); sn = pg.locator(".snip").inner_text(); check("Prüfer+Müller: nur Messprotokoll · Prüfer", "Messprotokoll · Prüfer" in sn and "weitere" not in sn, sn)
    q.fill("personal+müller"); pg.wait_for_timeout(250); sn = pg.locator(".snip").inner_text(); check("Personal+Müller: nur Personal", sn.startswith("Personal") and "weitere" not in sn, sn)
    q.fill("messprotokoll+hans"); pg.wait_for_timeout(250); check("Messprotokoll+Hans: keine Treffer (Hans steht nur im Personal)", pg.locator(".list-item").count() == 0)
    q.fill("prüfer+"); pg.wait_for_timeout(250); check("Prüfer+ ohne Name: zeigt Berichte, in denen ein Prüfer steht", pg.locator(".list-item").count() == 1)
    q.fill("din"); pg.wait_for_timeout(250)
    xs = pg.locator(".sbox .sx").first; check("X im Suchfeld sichtbar", xs.is_visible()); xs.click(); pg.wait_for_timeout(250)
    check("X leert Suche, Berichtsliste kommt zurück", q.input_value() == "" and pg.get_by_text("Suchergebnisse").count() == 0 and xs.is_hidden())
    q.fill("din"); pg.wait_for_timeout(250)
    # Bericht öffnen und per Pfeil zurück: Suche bleibt, Schrumpf-Animation läuft
    q.fill("din"); pg.wait_for_timeout(250); pg.locator(".list-item").first.click(); pg.wait_for_timeout(900)
    pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(60)
    check("Zurück-Pfeil: Schrumpf-Overlay läuft", pg.locator(".swl.shrink").count() == 1)
    pg.wait_for_timeout(700)
    check("Overlay danach weg, Suche noch sichtbar", pg.locator(".swl.shrink").count() == 0 and pg.locator("input[type=search]").first.input_value() == "din" and pg.locator(".snip").count() == 1)
    q = pg.locator("input[type=search]").first; q.fill(""); pg.wait_for_timeout(250)
    check("Suche leer: Berichte wieder da", pg.locator(".list-item").count() == 1 and pg.get_by_text("Suchergebnisse").count() == 0)
    # Startseite
    pg.evaluate("go('home')"); pg.wait_for_timeout(700)
    g = pg.locator("input[type=search]").first
    g.fill("d"); pg.wait_for_timeout(200); check("Startseite: 1 Zeichen = Baustellen bleiben", pg.get_by_text("Baustellen").count() >= 1 and pg.locator(".list-item", has_text="Suchbau").count() == 1)
    g.fill("din"); pg.wait_for_timeout(250)
    check("Startseite: Suche blendet Baustellen aus", pg.get_by_role("button", name="+ Neue Baustelle").is_hidden() and pg.get_by_text("Suchergebnisse (1)").count() == 1)
    g.fill("suchbau"); pg.wait_for_timeout(250); check("Startseite: Baustellenname wird gefunden", pg.locator(".snip-l", has_text="Baustelle:").count() == 1)
    g.fill("din"); pg.wait_for_timeout(250); pg.locator(".list-item").first.click(); pg.wait_for_timeout(900)
    pg.get_by_role("button", name="Zurück").click(); pg.wait_for_timeout(1000)
    check("Zurück zur Startseite: Suche steht noch", pg.locator("input[type=search]").first.input_value() == "din" and pg.locator(".list-item .snip").count() == 1)
    pg.locator("input[type=search]").first.fill(""); pg.wait_for_timeout(250)
    check("Suche leeren: Baustellen kommen zurück", pg.get_by_role("button", name="+ Neue Baustelle").is_visible())
    check("keine JavaScript-Fehler", not errs, errs)
    ctx.close(); b.close()
print("ALLE OK" if ok else "FEHLER VORHANDEN"); raise SystemExit(0 if ok else 1)
