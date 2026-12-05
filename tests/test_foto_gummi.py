"""Runde 7: Foto-Zoom: am Rand gibt das Bild gummiartig nach und federt zurück.
Vorher tests/serve.sh. Aufruf: python3 -I tests/test_foto_gummi.py (braucht Pillow)"""
from PIL import Image; Image.new("RGB", (1600, 1200), (200, 120, 40)).save("/tmp/p.jpg")
import re
exec(open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "test_wischen.py")).read().split("with sync_playwright")[0])
with sync_playwright() as p:
    b=p.chromium.launch(); pg=mk(b); setup(pg)
    pg.get_by_role("button", name="+ Bericht für heute").click(); pg.wait_for_timeout(800)
    pg.get_by_role("tab", name="Abschluss").click(); pg.wait_for_timeout(200); pg.locator("summary:has-text('Fotos')").click(); pg.wait_for_timeout(200)
    pg.locator("input[type=file]").first.set_input_files("/tmp/p.jpg"); pg.wait_for_timeout(2500)
    check("Neues Foto: erscheint durch Wisch-Maske (reveal)", pg.locator(".photos .photo img.reveal").count() == 1, pg.locator(".photos .photo img.reveal").count())
    pg.locator(".photo img").first.click(); pg.wait_for_selector(".fs.photo"); check("Foto öffnen: Animation läuft am Bild", pg.evaluate("document.querySelector('.fs.photo img').getAnimations().length") > 0); pg.wait_for_timeout(500)
    box=pg.locator(".fs.photo .stage").bounding_box(); cx=box["x"]+box["width"]/2; cy=box["y"]+box["height"]/2
    pg.mouse.click(cx,cy); pg.mouse.click(cx,cy); pg.wait_for_timeout(500)
    tr=lambda: pg.evaluate("document.querySelector('.fs.photo img').style.transform")
    print("zoomed", tr())
    pg.mouse.move(cx-100,cy); pg.mouse.down()
    for i in range(1,31): pg.mouse.move(cx-100+i*10,cy)
    pg.wait_for_timeout(50); dr = tr(); print("drag", dr)
    pg.mouse.up(); pg.wait_for_timeout(100); print("mid", tr()); pg.wait_for_timeout(500)
    af = tr(); fx = lambda t: float(re.search(r"translate3d\(([-\d.]+)px", t).group(1)); check("Foto am Rand: gibt nach (Überhang 0 < x < 25)", 0 < fx(dr) < 25, dr); check("Foto federt danach exakt an den Rand zurück", fx(af) == 0, af); pg.locator(".fs.photo .acts button").click(); pg.wait_for_timeout(80); pg.evaluate("(()=>{const a=document.querySelector('.fs.photo img').getAnimations()[0]; a.pause(); a.currentTime=340; window.__a=a; return 0})()")
    vis = pg.evaluate("""(()=>{const im=document.querySelector('.fs.photo img'), r=im.getBoundingClientRect(), iw=im.clientWidth, s=r.width/iw, kf=im.getAnimations()[0].effect.getKeyframes()[1].clipPath, m=kf.split('round')[0].match(/[\\d.]+(?=px)/g).map(Number), n=m.length>=4?m:(m.length==2?[m[0],m[1],m[0],m[1]]:[m[0],m[0],m[0],m[0]]), th=document.querySelector('.photo img').getBoundingClientRect();
      return {v:[r.left+n[3]*s, r.top+n[0]*s, r.width-2*n[3]*s, r.height-2*n[0]*s], th:[th.left,th.top,th.width,th.height]}})()""")
    check("Foto schließen: Endzustand deckt sich exakt mit dem Vorschaubild (kein Ruck)", all(abs(a-b) < 2 for a, b in zip(vis["v"], vis["th"])), vis); pg.evaluate("window.__a.play()")
    pg.wait_for_timeout(500); check("Foto schließen: Ansicht ist weg", pg.locator(".fs.photo").count() == 0); check("keine JavaScript-Fehler", not pg.errs, pg.errs); print("ALLE OK" if ok else "FEHLER VORHANDEN")
