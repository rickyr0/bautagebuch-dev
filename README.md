# Bautagebuch DEV

Entwickler-Version des Bautagebuchs. Hier werden neue Design- und Animationsregeln ausprobiert, bevor sie in die Live-App übernommen werden.

- Dev-App: https://rickyr0.github.io/bautagebuch-dev/
- Live-App (nicht anfassen): https://rickyr0.github.io/bautagebuch/
- Die Dev-Version hat einen **eigenen Datenspeicher** (`bautagebuch-dev`), einen eigenen Cache, einen eigenen Namen (Bautagebuch DEV), ein blaues Symbol und ein blaues Band „DEV-VERSION“ oben. Live-Daten und Dev-Daten berühren sich nicht.
- Testdaten: In der Live-App unter Einstellungen „Sicherung erstellen“, die ZIP-Datei dann in der Dev-App unter Einstellungen „Sicherung einlesen“. Das kopiert nur, die Live-Daten bleiben unverändert.

## Der Umschalter
In `app.js` ganz oben: `const DEV = true;` (Live: `false`). Dort stehen auch Datenbank-Name, Versionsnummer, Dateiname der Sicherung.
In `sw.js` ganz oben: `const DEV = true;` (Live: `false`).

## Was beim Übernehmen auf Live anders ist (Checkliste)
1. `app.js`: `DEV = false`, Versionsnummer in `CFG` (Live-Zweig) erhöhen.
2. `sw.js`: `DEV = false` (und Dateien `APP_FILES`/`CFG.cachePrefix` in app.js für Live prüfen).
3. `index.html`: `<title>`, `apple-mobile-web-app-title` und `theme-color` wieder auf die Live-Werte (stehen als Kommentar daneben).
4. Nicht übernehmen: `manifest.webmanifest`, die drei Symbole (`*.png`), `version.json`, dieses README, Ordner `tests/`. Die Live-Versionen dieser Dateien bleiben.
5. `version.json` (Live) auf die neue Versionsnummer setzen.

## Updates nur auf Knopfdruck (ab 0.5.0)
Die App läuft immer auf dem Datei-Stand, auf den sie "gepinnt" ist (Cache `bautagebuch-dev-<Version>` plus Eintrag in `bautagebuch-dev-meta`). `sw.js` liefert nur diesen Stand aus und ändert sich künftig nicht mehr. Eine neue Version erscheint nur als Hinweis. Erst "Jetzt aktualisieren" lädt alle Dateien frisch (am 10-Minuten-Zwischenspeicher von GitHub Pages vorbei) und stellt um. Scheitert das Laden, bleibt der alte Stand. Dateiliste: `APP_FILES` in `app.js`. Neue Datei im Projekt? Dann dort eintragen.
Beim Übernehmen auf Live muss auch `sw.js` ersetzt werden (Live bekommt damit dieselbe Technik und löscht dann nur noch eigene Caches).

## Versionsnummern
Dev zählt eigenständig (0.1.0, 0.2.0, …). Pro Version hochzählen: `version` in `CFG` (app.js) und `version.json`. Die Cache-Zahl in `sw.js` gibt es nicht mehr. „Basis Live“ nennt den Live-Stand, auf dem die Dev-Version aufbaut.

## Tests
`tests/serve.sh <Live-Ordner> <Dev-Ordner>` startet einen lokalen Server, der beide Apps wie auf GitHub Pages ausliefert. `python3 -I tests/test_isolation.py` prüft dann, dass Live und Dev sich nicht stören.

## Wischen und Gummiband (ab 0.8.0)
- Nach rechts wischen = zurück: die Seite folgt dem Finger, darunter erscheint die vorherige Seite.
- Auf der Startseite nach links wischen = Einstellungen werden hereingezogen.
- Auf der Startseite herunterziehen = nach Update suchen (eine Abfrage von version.json, keine Daten werden gesendet).
- Gummiband: am oberen/unteren Rand gibt die Seite nach und federt zurück. Auch im Foto-Zoom am Bildrand.
- Bei „Bewegung reduzieren“ gibt es keine Bewegung, nur die Schnellwisch-Entscheidung.
- Code: Abschnitt „Wischen mit dem Finger“ in app.js, CSS „Runde 7“ in index.html.
- Tests: tests/test_wischen.py, tests/test_foto_gummi.py, tests/test_sperre.py

## Masken (ab 0.9.0)
- Frisch aufgenommene Fotos wischen von links nach rechts auf (nur einmal, danach nicht mehr).
- Das große Foto wächst als Kreis aus der Stelle, an die du getippt hast, und schrumpft beim Schließen wieder dorthin.
- Bei „Bewegung reduzieren“ erscheint alles sofort. Test: tests/test_foto_gummi.py

## Adresse antippen und Foto-Maske (ab 0.9.1)
- Auf der Baustellen-Seite ist die Adresse antippbar und öffnet eine Auswahl: Apple Karten (iPhone) bzw. Karten-App (Android), Google Maps, Adresse kopieren. Erst bei der Wahl wird die Adresse übergeben. Welche Apps installiert sind, kann eine Web-App nicht sehen.
- Das große Foto wächst aus dem Vorschaubild und schrumpft beim Schließen dorthin zurück. Langes Drücken auf Fotos öffnet kein iPhone-Menü mehr.
- Tests: tests/test_adresse.py, tests/test_foto_gummi.py

- (0.9.2) Das große Foto fliegt nahtlos aus dem Vorschaubild und zurück: Bild wird verschoben, skaliert und auf den Ausschnitt des Vorschaubilds beschnitten, ohne Ruck am Ende.

## Element erweitern (ab 0.10.0)
- Tippst du in einer Liste auf eine Baustelle oder einen Bericht, wächst die neue Seite aus genau diesem Eintrag (0,38 s); das alte Bild blendet darunter aus. Zurück bleibt das Hereingleiten von links.
- Dialoge, die aus einem Listeneintrag oder aus der Adresse kommen, wachsen aus dem angetippten Element. Andere Dialoge behalten die normale Einblendung (häufige Aktionen bleiben bewusst ohne extra Effekt).
- Bei „Bewegung reduzieren“ passiert nichts davon. Test: tests/test_erweitern.py

## Abschnitte klappen weich (ab 0.10.1)
- Die Abschnitte im Bericht klappen in 0,28 s auf und zu (Höhe läuft mit). Zum Entfernen: im Code „Abschnitt klappt weich auf und zu“ (Funktion sec in viewReport) löschen. Test: tests/test_aufklappen.py

## Suche (ab 0.11.0)
- Ab 2 Zeichen zeigt die Startseite nur noch Suchergebnisse (Baustellen sind ausgeblendet). Suche leeren bringt die Baustellen zurück. In einer Baustelle gilt dasselbe für die Berichtsliste.
- Durchsucht werden nur echte Inhalte (Tätigkeiten, Personal, Geräte, Material, Zähler, Messprotokoll, Anmerkungen, Anordnungen, Mängel, Foto-Notizen), keine internen Feldnamen. Das Datum geht als 2026-12-05, 05.12.2026 und 05/12/2026.
- Jedes Ergebnis zeigt im grauen Feld die Fundstelle mit markiertem Stichwort. Von der Startseite geht der Pfeil im Bericht zurück zur Startseite, die Suche bleibt stehen.
- Über den Zurück-Pfeil schrumpft die Seite in die Karte, aus der sie gewachsen ist. Wischen bleibt wie es war.
- Beim Öffnen eines Berichts sind nur Karten mit Inhalt aufgeklappt. Tests: `tests/test_suche.py`.

## Suche, Teil 2 (0.11.1)
- Kombi-Suche: „Prüfer+Müller“ sucht „Müller“ nur in Feldern/Karten, deren Name mit „Prüfer“ passt (z. B. Messprotokoll · Prüfer, Personal · Name, Mängel · Verantwortlich). „Prüfer+“ ohne Namen zeigt alle Berichte mit einem eingetragenen Prüfer.
- Suchfelder haben ein ×, das die Suche leert.
- Auswahlfenster (z. B. Tätigkeiten): bleibt oben und gleich groß, folgt dem sichtbaren Bereich (visualViewport) und scrollt, während die Tastatur offen ist.

## Runde 9: Hick, weniger Auswahlen auf einmal (0.12.0)
- Bericht: 4 Reiter statt 12 Karten untereinander. Tag (Wetter, Personal, Geräte) · Arbeit (Leistungen, Material, Zähler, Messprotokoll) · Notizen (Anmerkungen, Anordnungen, Mängel) · Abschluss (Fotos, Unterschriften).
- Untere Leiste im Bericht: PDF, Abschließen und ⋯. „Bericht löschen“ steht nur noch hinter ⋯.
- Einstellungen: 4 Menüpunkte (Profil, Listen, Sicherheit, Daten). Jeder öffnet eine Unterseite, der Zurück-Pfeil führt ins Menü.
- Startseite: eine Karte „Neuigkeiten“ für Update-Hinweis, fehlende Sicherung und „Neu in Version …“ (mit „Verstanden“). Der alte Update-Hinweis unten am Bildschirm ist weg. Die Texte für „Neu in Version“ stehen in `CHANGES` in app.js.
- Tests: `tests/test_hick.py`.

## Pläne (0.13.0)
- Reiter „Pläne“ in der Baustelle. Bilder (Foto, Scan) und PDF ablegen, Name und Art (Grundriss, Installationsplan, Stromlaufplan, Sonstiges) festlegen.
- Bildpläne: ansehen, mit zwei Fingern zoomen, mit einem Finger verschieben. Modi Bewegen, Zeichnen (4 Farben) und Text, dazu Rückgängig. Die Einzeichnungen liegen als eigene Schicht auf dem Plan, das Original bleibt unverändert.
- Teilen: Original oder „Mit Einzeichnungen“ als JPEG (fürs Büro). PDF-Pläne lassen sich öffnen und teilen, aber nicht in der App beschriften.
- Die Sicherung (ZIP) enthält einen Ordner „Plaene“ mit Originalen und, wenn vorhanden, der markierten Fassung. Beim Einlesen kommen Pläne samt Einzeichnungen zurück.
- Tests: `tests/test_plaene.py`.

## Pläne: Text verschieben und Radierer (0.13.1)
- Text in einem Plan lässt sich im Modus Bewegen oder Text antippen und verschieben. Trifft der Finger keinen Text, bewegt sich wie bisher der Plan.
- Neuer Modus „Radierer“: ziehen über Striche oder Texte löscht sie ganz (nicht nur ein Stück).
- „Zurück“ macht jetzt Zeichnen, Text einfügen, Verschieben und Radieren schrittweise rückgängig (bis 50 Schritte, solange der Plan offen ist).
- Die Knöpfe unten sind etwas schmaler, damit fünf auf ein Handy passen.

## Pläne: Werkzeug-Menü und Text ändern (0.13.2)
- Unten im Plan sitzt ein ☰-Knopf mit dem aktuellen Modus. Antippen öffnet ein senkrechtes Menü nach oben: Bewegen, Zeichnen, Text, Radierer, Zurück. Tippen neben das Menü schließt es.
- Vorhandenen Text antippen (ohne Ziehen) öffnet „Text ändern“. Ziehen verschiebt ihn weiter.
- Umschalten baut nichts mehr neu auf und die Knöpfe haben `touch-action: manipulation` (kein Warten auf Doppeltipp-Zoom).

## Datenschutz Runde A (0.14.0)
- Einstellungen haben jetzt 5 Punkte. Neu: „Datenschutz und Rechtliches“ mit den technischen Hinweisen (Knopf), Datenschutzerklärung, Anbieterangaben (Impressum), Nutzungs- und Haftungshinweisen sowie „Lizenzen und Quellen“ (DWD-Quellenangabe, Bright Sky, Karten, eigener Code). Der Eintrag „Datenschutz und Hilfe“ unter „Daten“ ist hierher umgezogen.
- Alle Texte stehen an einer Stelle in `app.js`, im Block `RECHT` (markiert mit „TEXTE Datenschutz und Rechtliches“). Platzhalter beginnen mit `[PLATZHALTER` und erscheinen als Hinweis-Kasten. Zum Einfügen nur den Text austauschen. Alles ist offline lesbar.
- Karten-Dialog: Hinweis, dass die Adresse bei Apple Karten, Karten-App und Google Maps an Apple bzw. Google geht. „Adresse kopieren“ sendet nichts.
- Wetter: Einschalt-Dialog und Rückfrage nennen api.brightsky.dev ausdrücklich als Dienst eines Dritten, an den gerundeter Standort, Datum und technisch die IP gehen.
- Entscheidung: keine LICENSE-Datei vorerst. Nutzungstext: kostenlos nutzbar, Quellcode nicht zur Weitergabe.
- Tests: `tests/test_recht.py`.

## To-Do Datenschutz (Stand 0.15.1)
Die vollständige, gepflegte To-Do-Liste steht im Claude-Projekt „Bautagebuch“ (Dokument `claude/todo-liste.md`). Kurz:
- Januar: Projekt-E-Mail anlegen, Chef fragen (Anbieter, Kundendaten), Rechte und Lizenz klären, Wetterdienst neu bewerten, GitHub-Seite prüfen, Verschlüsselung neu bewerten, Texte von Fachperson prüfen lassen, Platzhalter in eckigen Klammern füllen.
- Später: PIN-Hash liegt im Klartext, PIN-Fehlversuch-Zähler nur im Arbeitsspeicher, PDF-Pläne behalten ihre Metadaten.
- Entschieden: Verschlüsselung der lokalen Daten (Runde C/D) vorerst nicht. Wetter bleibt bei Bright Sky.

## Rechtstexte und Zurück (0.14.1)
- Pläne: „Zurück“ ist wieder ein eigener Knopf, rechts neben dem ☰. Das Menü hat 4 Einträge (Bewegen, Zeichnen, Text, Radierer).
- Die Texte aus dem Projektdokument „rechtstexte-entwurf“ (Abschnitte 1 bis 4, nur „IN DIE APP“) stehen im Block `RECHT` in app.js. Die Platzhalter sind in `PLATZHALTER` gesammelt: `NAME`, `MAIL`, `DATUM`, `ANBIETER`. Zum Eintragen nur diese vier Zeilen ändern.
- Bekannte Abweichung zum Code: Im Nutzungshinweis steht der Wiederherstellungscode im Zusammenhang mit der Sicherung. Der Code entsperrt aber nur die App-Sperre (vergessene PIN), nicht die Sicherungs-ZIP. Text wurde unverändert übernommen, Klärung steht aus.

## Datenschutz Runde B (0.15.0)
- Sicherungs-Passwort: mindestens 14 Zeichen (vorher 10). Gilt nur beim Erstellen, ältere Sicherungen lassen sich weiter einlesen. Der Dialog warnt, dass die Namen von Baustellen, Berichten und Bildern in der ZIP auch ohne Passwort lesbar sind.
- „Alle Daten löschen“: Die letzte Rückfrage zeigt „Letzte Sicherung: vor … Tagen“, „heute“ oder „Noch nie gesichert!“.
- GPS/EXIF: Es gab schon keinen Weg, wie Standortdaten aus Fotos in die Datenbank kommen (Neuzeichnen), deshalb kein Schalter. Neuer Test mit einem Foto mit GPS, Hersteller und Exif: nach dem Speichern ist nichts davon übrig, bei Berichtsfotos und Bildplänen.
- Bekannte Lücke (bleibt auf der To-Do-Liste): PDF-Pläne werden unverändert gespeichert, Autor und Programm im PDF bleiben erhalten. Der Test hält das fest.
- Tests: `tests/test_datenschutz_b.py`.

## Fortschrittsbalken im Sicherungs-Passwort (0.15.1)
- Beim Eintippen des Sicherungs-Passworts zeigt ein Balken „x von 14 Zeichen“ und wird bei 14 grün („das reicht“). Weiter geht es weiterhin nur mit mindestens 14 Zeichen. Eingebaut in `promptText` (Option `meter`).
- Nutzungshinweis berichtigt: Eine Sicherung braucht nur das Passwort, der Wiederherstellungscode betrifft nur die App-Sperre. (Die Bemerkung zur Abweichung in 0.14.1 ist damit erledigt.)

## Technische Hinweise weg, Wetter-Rundung (0.15.2)
- Die Seite „Technische Hinweise“ (alter Datenschutz-Text) ist entfernt. Die Datenschutzerklärung unter „Datenschutz und Rechtliches“ deckt alles ab. Der Test prüft, dass es weder den Knopf noch die Funktion noch den alten Satz „Ohne deine Zustimmung …“ gibt.
- Wetter: Der Standort geht jetzt auf eine Nachkommastelle gerundet an Bright Sky (etwa 10 km statt 1 km). Texte in den Einstellungen und in der Rückfrage sagen „etwa 10 km“. Der Test prüft die abgesendete Adresse.

## Rechtstexte abgeglichen (0.15.3)
- Drei Texte aus dem Projektdokument `rechtstexte-entwurf` (Stand 05.12.2026) übernommen: Wetter-Absatz in der Datenschutzerklärung („etwa 10 km“, „Gegend einer Baustelle“), Punkt „Daten anderer Personen und Firmendaten“ im Nutzungshinweis, Wetterdaten-Quelle („Datenbasis: Deutscher Wetterdienst, eigene Bearbeitung“). Der Rest der Abschnitte 1 bis 4 stimmt mit dem Dokument überein.
- Test: `tests/test_recht.py` prüft die neuen Texte.

## DWD-Quellenvermerk beim Wetter (0.16.0)
- Nach „Wetter online abrufen“ merkt sich der Bericht in `weather.dwd`, welche Felder (Wetterart, Temperatur, Wind) vom Dienst kommen. Solange diese Werte unverändert dastehen, zeigt die App unter den Wetterwerten einen kleinen grauen Vermerk: „Wetterdaten – Datenbasis: Deutscher Wetterdienst, eigene Bearbeitung (zusammengefasst und gerundet)“. Derselbe Vermerk steht im PDF und im Druck direkt unter der Wetterzeile.
- Ändert man einen dieser Werte von Hand, verschwindet der Vermerk sofort (Vergleich mit den gemerkten Werten, keine Extra-Pflege nötig). Alte Berichte und Handeingaben haben keinen Vermerk. Ist der Wetter-Block im Bericht ausgeblendet, fehlt der Vermerk auch.
- Nicht enthalten: Excel-Exporte (Spalte „Wetter“) tragen keinen Vermerk. Das wurde nicht angefragt.
- Test: `tests/test_dwd.py`.

## Negative Temperaturen und Quelle in Excel (0.16.1)
- Wetter, Temperatur: Die iPhone-Zahlentastatur hat kein Minuszeichen, deshalb ging „-3“ von Hand nicht. Die Felder sind jetzt Textfelder mit Zahlen-Tastatur und einem großen ±-Knopf (48 px) daneben. Der Knopf setzt oder entfernt das Minus. Erlaubt sind nur Ziffern, Komma, Punkt und ein Minus am Anfang. Ein einzelnes Minus ohne Zahl wird beim Verlassen des Feldes gelöscht.
- Excel (Blatt „Berichte“) und die Tabelle (CSV) haben eine neue letzte Spalte „Wetterdaten-Quelle“. Sie enthält „Datenbasis: Deutscher Wetterdienst, eigene Bearbeitung (zusammengefasst und gerundet)“ nur für Berichte, deren Wetterwerte vom Online-Abruf stammen und nicht von Hand geändert wurden.
- Test: `tests/test_dwd.py` (erweitert), `tests/test_fitts.py` fängt zu kleine Knöpfe.

## Neuigkeiten einmal erzwingen (0.16.3)
Hat ein Gerät schon Daten, aber noch keine „gesehene Version“ gespeichert (Update von 1.9.1), zeigt die Karte „Neuigkeiten“ beim ersten Start die Liste „Neu in Version“. Frisch installierte Geräte ohne Daten sehen keine Karte. Test: `tests/test_neuigkeiten.py`.

## Neue Hauptfarbe (0.16.2)
- Dunkles Rot `#922113` statt Orange: Knöpfe, Rahmen, Auswahl, PDF-Kopflinie, Druckansicht, Theme-Farbe der Live-Konfiguration. Im dunklen Modus ein hellerer Ton derselben Farbe (`#ef7b6e`), weil das dunkle Rot auf dunklem Grund zu schwach wäre (Kontrast 2,0 : 1 statt 6,4 : 1). Weiß auf dem Rot hat 8,6 : 1.
- Unverändert: Warnrot, Hinweis-Gelb/Bernstein (`#e08a00`, für „Hinweis“-Symbole) und das Dev-Blau. Die Symbole der App (Icons als Bilddateien) wurden nicht angefasst.
