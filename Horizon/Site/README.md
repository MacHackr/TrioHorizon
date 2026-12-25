# Trio Horizon · Website und Datenlabor

## Lokal ansehen

Vom Stamm des Repositorys aus starten und im Browser [die Startseite](http://127.0.0.1:4193/) oder [das Datenlabor](http://127.0.0.1:4193/labor.html) öffnen. Mit Strg+C beenden.

```bash
python3 -m http.server 4193 --bind 127.0.0.1 --directory docs
```

Ein guter Einstieg ist der Wechsel zwischen „Fehler beim Basalaufruf“ und „Fehler beim Bolusaufruf“. Danach im Datenlabor Fall 48 und die Ansicht „Erweitert und mit Logzeile“ vergleichen. Die eingebetteten Daten sind synthetisch. Die Seiten speichern keine Eingaben. Nur ausdrücklich gewählte weiterführende Links verlassen die Website.

### Einen Vergleich nachvollziehen

Sechs Beispiele der Startseite haben eine direkte Entsprechung in den 48 H1-Fällen. Der Link neben dem Belegtext führt genau zum genannten Fall. Die Nummern im hellen Feld des Berichts wechseln zwischen den Verläufen, die mit den jeweils gewählten Informationen vereinbar sind. Oben steht die im Labor vorgegebene Lösung. Die erste Tabellenzeile zeigt, was sich unabhängig davon aus diesen Informationen ableiten lässt.

„Direktlink zu Fall …“ bezieht sich auf den gewählten H1-Fall und dessen Informationsstand. Zum Beispiel öffnet `labor.html?fall=46&sicht=erweitert#fall` den Vergleich mit Fall 48. Als `sicht` gibt es `status`, `erweitert` und `protokoll`. Ohne gültige Fallnummer von 1 bis 48 startet die Standardansicht. Die acht Fälle mit Zeitverlauf lassen sich auch mit `#zeitbezug` öffnen. Diese Links enthalten ausschließlich vordefinierte Fallnummern und Ansichten. Andere Eingaben werden nicht in die Adresse übernommen. Ohne JavaScript bleibt der statische Beispielfall 48 sichtbar.

## GitHub Pages vorbereiten

Die komplette [Startseite](../../docs/index.html) und das [Datenlabor](../../docs/labor.html) verwenden relative Pfade. `docs/.nojekyll` erlaubt statische Auslieferung ohne Generator. Das Repository benötigt keinen zusätzlichen Workflow. Die Veröffentlichung ist eine separate Entscheidung. Vor einer Freigabe die Sichtbarkeit prüfen, auch bei einem privaten Repository kann eine Pages-Seite öffentlich werden.

Für eine spätere Freigabe **ausschließlich in MacHackr/TrioHorizon** unter *Settings → Pages → Build and deployment* die Quelle *Deploy from a branch*, Branch `custom/development` und Ordner `/docs` wählen. Dann die von GitHub gemeldete Projektadresse, `labor.html#faelle` und den lokalen JSON-Download prüfen. Bei privater Codebasis können externe Besucher die weiterführenden GitHub-Links eventuell nicht öffnen. Die eingebetteten Beispiele und Diagramme funktionieren unabhängig davon.

## Prüfen

Die beiden Vorspanne in [README.md](../../README.md) und [NOTICE.md](../../NOTICE.md) kennzeichnen den geänderten Stand. Beim Prüfen der Verweise wird außerdem der unveränderte Rest dieser beiden Dateien byteweise gegen das Release kontrolliert.

Mit `python3 Horizon/verify.py --quick --links` lassen sich die statischen Verweise offline prüfen. [links.py](links.py) kontrolliert lokale Ziele in beiden HTML-Seiten, Stylesheets und den Projektdokumenten, einschließlich der verwendeten Sprungmarken und HTML-Beschriftungsbezüge. Bei den Codezitaten werden Pfade und Zeilenbereiche aus den Git-Objekten geprüft. Für die Treiber müssen LoopKit, OmnipodKit, MinimedKit, DanaKit, MedtrumKit und TandemKit lokal initialisiert sein. Die Prüfung kontrolliert die Verweise auf die Versionsstände der Submodule im Release. Andere externe Seiten und wissenschaftliche Quellen werden dabei nicht abgerufen. Die inhaltliche Zuordnung einer Textaussage zu einer Codezeile bleibt eine manuelle Prüfung.

Die Browserprüfung verwendet Python mit Playwright und startet vorübergehend einen Server auf der lokalen Schnittstelle unter dem Projektpfad `/TrioHorizon/`. Sie bricht unerwartete Netzanforderungen ab. Die optionalen Testwerkzeuge sind keine Laufzeitabhängigkeiten. In einer eigenen Python-Umgebung mit den jeweiligen Systembibliotheken installieren, sofern noch nicht verfügbar.

```bash
python3 -m pip install playwright==1.62.0
python3 -m playwright install chromium firefox webkit
npm install --prefix build/horizon/a11y --no-save --ignore-scripts --no-audit --no-fund axe-core@4.10.3
export AXE_PATH="$PWD/build/horizon/a11y/node_modules/axe-core/axe.min.js"
python3 Horizon/Site/test_pages.py
HORIZON_BROWSER=firefox python3 Horizon/Site/test_pages.py
HORIZON_BROWSER=webkit python3 Horizon/Site/test_pages.py
```

Standard ist Chromium aus dem Suchpfad oder der Playwright-Installation. `CHROMIUM`, `FIREFOX` bzw. `WEBKIT` können eine passende Programmdatei angeben. Ohne `AXE_PATH` werden die zwei axe-Prüfungen explizit übersprungen. Der [Gesamtlauf](../Lab/README.md) mit `--web` erkennt den obigen lokalen Pfad automatisch.

Die Prüffälle umfassen Tastaturnavigation, alle 48 Fälle in drei Ansichten, die zehn Lehrbeispiele, Darstellung mit und ohne JavaScript sowie beide Seiten bei 17 Breiten und zusätzlich 54 Kombinationen aus Seite, Breite und vergrößerter Grundschrift. Dabei wird die CSS-Grundgröße verändert. Das entspricht keinem Test mit echter Bildschirmlupe, VoiceOver oder verschiedenen Betriebssystem-Einstellungen. Playwright-WebKit ist kein Test auf einem iPhone. Automatische Prüfungen belegen keine Barrierefreiheit oder Verständlichkeit.

## Datenstand

Die Website liegt unter [docs](../../docs/). Sie benötigt zur Laufzeit weder Swift noch Python oder einen Serverdienst. Das lokale Skript [export.py](export.py) verwendet Python 3, Swift 6 und die versionierten Ergebnisse. Ausschließlich synthetische Eingaben. Die Datei enthält weder Sitzungsdaten einer App noch Angaben zu Insulinmengen.

```bash
python3 Horizon/Site/export.py
```

Der Befehl erzeugt den Inhalt im Speicher und vergleicht ihn mit `docs/assets/data.js`. Nach einer bewussten inhaltlichen Aktualisierung kann die Ausgabe mit `--write` erneuert werden. Erst Ursache und Auswirkung geänderter Endpunkte prüfen.

[Exhibit.swift](Exhibit.swift) beschreibt zehn **Lehrbeispiele**. Der Swift-Code des Prototyps bildet die Meldungen und deutschen Texte. Der Export vergleicht sieben fertige Beispiele mit H1 und H2. Hinzu kommen ein offener Aufruf, ein gezielter Verlust und ein unverbundener Hinweis nach einer regulären Rückkehr. Schritte und ihre Abstände dienen der Erklärung und sind keine aufgezeichneten App-Zeiten.

Für die Vergleichsgrafik werden die Antworten des H1-Gesamtrasters auch beim Filtern beibehalten. Die Logvariante beantwortet in H3a alle Fragen korrekt. Das Exportskript fordert diese Eigenschaft, bevor Teilgruppen mit vollständiger Logzuordnung angezeigt werden dürfen. Der verbundene Vergleich aus H5 umfasst 56 Läufe ohne Vorlauf. Die übrigen 14 mit Vorlauf bleiben für die Kontrolle der Ausführung erhalten.

Für das [Datenlabor](../../docs/labor.html) führt der Export zusätzlich die 48 Primärfälle am unveränderten Release-Ausschnitt aus. Er gruppiert sie anhand der tatsächlich beobachteten Merkmale für A, B und B mit Basal-Infozeile. Gleiche Gruppennummern sind nur innerhalb einer Auswertungsart vergleichbar. Die Antworten werden aus den Gruppen erneut berechnet und gegen H1 und H3a geprüft. Der lokale JSON-Download enthält die Aufrufpaare in der Reihenfolge Basal und Bolus. `null` bedeutet keine eindeutige Antwort, `uncertainDelivery` eine ausdrücklich ungewisse Rückmeldung.

## Gestaltung und Lizenzen

Die eigens für Trio Horizon generierte Landschaft ist eine symbolische Illustration. Sie stellt keine reale Person, Messung oder Fallgeschichte dar. [WebP-Datei](../../docs/assets/horizon.webp) in 1536 × 1024 Pixeln, ohne weitere Bilddienste. Die [Bildmarke](../../docs/assets/mark.svg) und die Diagramme sind für dieses Projekt gezeichnet.

Beide Schriftfamilien werden lokal von der Website ausgeliefert. Die WOFF2-Dateien stammen aus dem lateinischen Zeichensatz von Google Fonts. Bei den Lizenzdateien wurden Zeilenenden und Leerzeichen am Zeilenende normalisiert.

- [DM Sans](https://fonts.gstatic.com/s/dmsans/v17/rP2Yp2ywxg089UriI5-g4vlH9VoD8Cmcqbu0-K4.woff2), variable Gewichte 400–800. [SIL Open Font License 1.1](../../docs/assets/fonts/dm-sans-OFL.txt).
- [Newsreader Italic](https://fonts.gstatic.com/s/newsreader/v26/cY9kfjOCX1hbuyalUrK439vogqC9yFZCYg7oRWaIP4obnf7fTXglsMwaT9ZHFjQ.woff2), optische Größe 60, Gewicht 500. [SIL Open Font License 1.1](../../docs/assets/fonts/newsreader-OFL.txt).

Für Trio gelten [Lizenz](../../LICENSE.txt) und [Urheberhinweise](../../NOTICE.md).

## Zusätzliche Experimente

Die Wartepunkte im Beispiel „Antwort steht aus“ werden gegen die beiden zurückgehaltenen Rückgaben in [H6](../Results/H6.md) geprüft. Der Direktlink `index.html?fall=pending#demo` lädt dieses Beispiel. Der Endstatus der Referenz wird dabei nicht geschätzt. Das Beispiel „Lücke im Verlauf“ entfernt eine Antwort und lässt danach einen ausdrücklichen, nicht verlässlich zuordenbaren Hinweis eintreffen.

Im Datenlabor lädt `labor.html#rueckstau` die drei Abholrhythmen der Mischfolge aus [H7](../Results/H7.md). „Früher“ bezeichnet hier den vorherigen **Horizon**-Monitor. Die Zahl der Übergaben mit offenem Aufruf ist keine Zahl realer Bildschirmbilder. Unter `labor.html#alarme` stehen alle 20 gezielt variierten Eingaben aus [H8](../Results/H8.md). Die Auswahl liest die tatsächlich angeforderte Kategorie und die unmittelbare Aufrufantwort getrennt aus dem Export. Die Seite erzeugt keine Benachrichtigung.

Unter `labor.html#protokoll` zeigt [H9](../Results/H9.md) was von den bisherigen Meldungen auch bei Störungen ableitbar bleibt. Die 384 Auswahlen entstehen aus zwei Testfeldern, zwei Informationsständen, sechs Störannahmen und den 16 Teilmengen der vorhandenen Meldungsarten. Der Export berechnet alle Zähler und Gegenbeispiele aus den gemessenen Gruppen und Meldungsfolgen neu. Die Browsertests vergleichen die angezeigten Zähler für jede Auswahl mit der Ergebnisdatei. H5-Fallnummern zählen nur die 56 Läufe ohne vorherigen Datensatz in der Reihenfolge von [H9.json](../Results/H9.json). Die übrigen 14 Fälle werden nicht in dieser Ansicht gezeigt.

Unter `labor.html#auslassung` stellt [H10](../Results/H10.md) den früheren und den nachgebesserten **Horizon**-Beobachter gegenüber. Die vier Varianten basieren auf dem ungestörten Fall 24, den Einträgen mit fehlerhaften Zuordnungen in den beiden Berichten und dem vollständigen Verzicht auf Antworten in der einfachen Störserie. Die Ergebnisbegriffe sind für die Gegenüberstellung vereinheitlicht. Ein fälschlich ausgeschlossener Aufruf bleibt in der Auswertung ein Fehler, auch wenn die aktuelle Oberfläche vorsichtiger formuliert.

[H11](../Results/H11.md) unter `labor.html#belege` zeigt alle mit der gewählten Beobachtung vereinbaren Antwortpaare. Sechs unabhängige Haken und drei Abschlussarten ergeben 192 Muster. Davon sind 64 im engeren Modell widersprüchlich. Der Export prüft beide Swift-Regeln erneut gegen die vollständige Python-Aufzählung und gegen die Messdatei. Die Browserprüfung kontrolliert die dargestellten Antwortpaare und die zusammengefassten Aussagen für beide Annahmen bei allen 192 Mustern.

[H12](../Results/H12.md) unter `labor.html#fehlerort` vergleicht den Prototyp mit und ohne Beleg aus dem Rückruf. Für beide Serien stehen je sechs Auswahlen zur Verfügung. Nur die beiden als „Aufruf verdeckt“ bezeichneten Felder sind direkte Vorher-Nachher-Vergleiche mit denselben Auslassungen. Andere Zeilen enthalten andere Varianten und Nenner. Die Darstellung zählt Antworten nach der beobachteten Datensatzauswahl. Jede der zwölf Aufteilungen in richtige, offene und falsche Antworten wird einschließlich der Balkenbreiten und Teilfehler gegen die JSON-Daten geprüft.

[H13](../Results/H13.md) unter `labor.html#weitergabe` vergleicht die beiden Aufträge bei 160 gezielt gebildeten Paaren. Ausgangspunkt sind 299 Sekunden. Mit der Pfeiltaste nach rechts wird daraus 300. Die Zeitwerte sind einzelne Messpunkte. Sie bezeichnen den Abstand zweier Alarmanforderungen, keine Warteempfehlung oder Zeit seit einer Insulinabgabe. Die acht auswählbaren Zeitwerte, zwei Aufrufreihenfolgen, zwei Kennungsbedingungen und fünf Eingriffe werden aus dem Messbericht gelesen und im Browser gegen alle 160 Einträge kontrolliert. Das Labor prüft keine Wahrnehmung.

[H14](../Results/H14.md) unter `labor.html#zweige` vergleicht 90 und 452 Läufe mit jeweils zwei Aufruffragen mit dem Stand von H12. Die Balken zeigen ausschließlich die gleiche Teilmenge mit verdeckten Aufrufen in beiden Fassungen. Die gesonderte Gegenprobe mit verfälschter Angabe zum Überspringen hat andere Nenner. [H15](../Results/H15.md) unter `labor.html#abschluss` beschreibt den Verlust des ersten Abschlussbeitrags. Der spätere Bericht trifft in diesem Versuch immer ein.

[H16](../Results/H16.md) unter `labor.html#hinweis` kombiniert zwei getrennte Vergleiche. Oben bleibt die Situation aus dem H1-Fall 48 gleich. Die beiden Kontrollkästchen wählen aus, welche der letzten zwei Meldungen ankommen. Der Export führt die vier Lehrfolgen durch denselben Swift-Empfänger wie im Prototyp. Die Seite gibt seine Texte wieder. Unten zeigt die Seite die zugehörigen Zahlen aus dem **Zusatzversuch** mit 48 H1- oder 70 H5-Grundfällen, davon acht bzw. 21 mit ausdrücklicher Ungewissheit. Diese Zahlen sind von der Wiederholung der gestörten H15-Reihe mit 384 Hinweisen zu unterscheiden. Die Browserprüfung vergleicht beide Serien und die vier Empfangssituationen mit den Messdaten. Keine der Darstellungen bestätigt oder widerlegt eine Insulinabgabe.

[H17](../Results/H17.md) ist direkt unter `index.html#ringtext` zugänglich. Die Paare vergleichen die beiden Beschriftungen pro Sprache mit und ohne Berechnung im offenen Modus. Der Export kontrolliert, dass sich bei den beiden Farben in Trio 1.1.0 der Text nicht ändert, der Text des grünen Rings gleich bleibt und sich beim roten nur der markierte Zusatz unterscheidet. Die Seite kennzeichnet die Sprache der Originaltexte und nennt die Farben ausdrücklich. Die Symbole sind schematisch gezeichnet. Der Browser vergleicht alle 24 Auswahlen mit dem Swift-Versuch. `labor.html#ringvergleich` erklärt die Zählweise der mehrdeutigen Gruppen. Es gibt keine Tonwiedergabe oder VoiceOver-Simulation.

[H18](../Results/H18.md) unter `labor.html#zeitbezug` zeigt den Ringtext, die Ringfarbe und den Titel des Statusblatts zu acht Verläufen mit künstlicher Uhr. Die Pfeiltasten am Regler ändern die Zeit um eine Sekunde. Die Schaltflächen führen direkt zum vorherigen oder nächsten Wechsel. Der Export prüft die lückenlose Abdeckung der Sekunden 0 bis 660 und die Zuordnung zu H1. Im Browser werden alle **5.288 Zeitpunkte** mit den deutschen Swift-Ergebnissen verglichen. Das ist keine Messung der tatsächlichen Sichtbarkeit. In der [Demo](../../docs/index.html#demo) zeigt „Was zeigt der Ring?“ die passenden Texte am Messpunkt 60 für sechs Beispiele. Die statische Fassung ohne JavaScript enthält das erste Beispiel mit denselben Hinweisen und Zuordnungen.

[H19](../Results/H19.md) unter `labor.html#fehlerzeit` zeigt einen Kommunikationsfehler aus drei möglichen Quellen. Die Zeitwahl umfasst zwölf Kombinationen zweier künstlicher Sendepunkte mit sechs vorgegebenen Abständen. Beide Überschriften und die jeweilige Detailzeile stammen aus der Swift-Prüfung. Das Skript kontrolliert die Zahlen zur Auswirkung auf die übrigen Fälle. Der Browser vergleicht alle 36 Einstellungen mit den beiden Ergebnisdateien. Die Demonstration gibt keine Benachrichtigung aus und lässt keine echten Fehlerdaten eingeben.
