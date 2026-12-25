# Entwicklungsprotokoll für TrioHorizon

Dieses Protokoll begleitet die experimentelle Variante auf `custom/development`. Neue Einträge werden chronologisch angehängt. Die [Arbeitsregeln](AGENTS.md) gelten für alle weiteren Zwischenstände.

## 2026-12-23 · Ausgangsbasis festgelegt

Ziel ist eine eigenständige Entwicklung mit einer unveränderlichen Vergleichsbasis. Der offizielle [Release v1.1.0 „Frosty“](https://github.com/nightscout/Trio/releases/tag/v1.1.0) wurde über den Git-Tag geprüft.

```bash
git ls-remote https://github.com/nightscout/Trio.git refs/tags/v1.1.0
git rev-parse baseline/v1.1.0
```

Beide Referenzen ergeben `3491b2b12894cabc5701f9b036be00e25c685485`. Bei der Einrichtung zeigte auch `MacHackr/TrioHorizon` auf `main` auf diesen Stand. Alle 17 Submodule entsprachen den im Release festgelegten Commits.

| Branch | Zweck |
| --- | --- |
| `baseline/v1.1.0` | Unveränderter Release einschließlich der originalen Submodulverweise |
| `custom/development` | Von der Referenz abgezweigt für Projektregeln, Protokoll und experimentelle Entwicklung |

Der erste Zwischenstand fügt nur diese beiden Markdown-Dateien hinzu. Der Vergleich mit `git diff --stat baseline/v1.1.0...HEAD` zeigt künftig die Änderungen der Variante. Das einzige eingerichtete Remote ist `origin` für `MacHackr/TrioHorizon`.

### Referenztests unter Linux

Vor der ersten Änderung liefen beide Swift-Pakete mit Swift 6.2.3 auf Debian 13 (x86_64). Alle 28 Tests von `GlucoseSmoothing` bestanden. In `AlgorithmPackage` bestanden 233 von 234 Tests. Der Vergleich mit den gespeicherten Referenzwerten schlug in vier Szenarien fehl. Kein Test wurde übersprungen.

## 2026-12-23 · Vergleichslauf reproduzierbar dokumentiert

Ergänzung zu `6fbaef3d3`. Die folgenden Befehle laufen im vorbereiteten Cloud-Checkout. Der Helfer `trio-swift` kommt aus dem Installationsskript der Cloud-Umgebung. Für `AlgorithmPackage` stellt er die unter Linux fehlenden CoreGraphics-Importe für `CGRect` und `CGFloat` über Foundation bereit und verwendet `NSLocalizedString` für die benötigte String-Initialisierung. Der Adapter liegt außerhalb des Repositorys.

```bash
cd /workspace/TrioHorizon
export PATH="/workspace/.trio/bin:/workspace/.trio/swift-6.2.3/usr/bin:$PATH"
swift --version
PRINT_STEP_RAMP=1 trio-swift test GlucoseSmoothing
TZ=Europe/Berlin TRIO_RUN_PERF=1 trio-swift test AlgorithmPackage
```

Die Zeitzone aktiviert den Referenzvergleich. Ohne sie kann Swift diesen Test überspringen. Die übrigen Variablen aktivieren die Tabellenausgabe und die Laufzeitmessungen. Die beiden Befehle lieferten auf der unveränderten Basis die Exitcodes 0 und 1.

### Abweichungen in `pipeline output matches golden`

10 von 14 Szenarien stimmten vollständig überein. In den übrigen vier unterschieden sich jeweils nur `rate` und die zugehörige Zahl im Begründungstext `reason` des Ergebnisses `determination`.

| Synthetisches Testszenario | Referenzwert (U/h) | Testergebnis (U/h) |
| --- | ---: | ---: |
| `autosens-resistance` | 0,63 | 0,625 |
| `dynamic-isf-sigmoid` | 0,03 | 0,025 |
| `override-active` | 0,77 | 0,75 |
| `post-meal-cob-active` | 0,33 | 0,325 |

Die Werte entsprechen der Abrundung auf die im Test hinterlegte Pumpenratentabelle. Commit `b1361cea7` ergänzte diese Rundung in [DosingEngine.swift](Trio/Sources/APS/OpenAPSSwift/DetermineBasal/DosingEngine.swift) nach der Aktualisierung der Referenzdaten in `547abe44b`. Die Abweichungen bestanden bereits vor den eigenen Änderungen. Algorithmus und Referenzdaten blieben unverändert.

Die Testausgaben `actual-determination.json` wurden nach dem Vergleich aus dem Checkout in den Cloud-Arbeitsbereich verschoben. Vor neuen Läufen vorhandene Ausgaben unter `TrioTests/OpenAPSSwiftTests/Parity/goldens/` sichern. Die Option `TRIO_RECORD_GOLDENS` darf beim Vergleich nicht gesetzt sein.

**Offen** bleibt die Prüfung auf macOS mit Xcode. Dort den Referenzvergleich mit derselben Zeitzone wiederholen und die Abweichungen fachlich bewerten. Der iOS-Build und die Simulator-Tests wurden unter Linux nicht ausgeführt.

## 2026-12-25 · Trio Horizon · Recherche zu Belastung, Vertrauen und Nachvollziehbarkeit

Ziel ist eine Entwicklung mit prüfbarem Nutzen im Alltag. [Evidenznotiz](Horizon/Research/EVIDENCE.md) und [Suchprotokoll](Horizon/Research/SEARCH.md) unterscheiden publizierte Ergebnisse, technische Hypothesen und spätere Untersuchungen mit Menschen. 17 DOI- und PMC-Verweise wurden gegen abgerufene Metadaten geprüft. Die Suche ist eine gezielte Auswahl. Weder eine klinische Prüfung noch ein eigener Nutzertest wurde durchgeführt. Nächster Schritt ist der Abgleich der Nutzerfragen mit den tatsächlichen Informationswegen in der Version 1.1.0.

## 2026-12-25 · Priorisierung und Analyse der Version 1.1.0

[Quellenpfade und Gegenbeispiele](Horizon/Research/BASELINE.md) zeigen, wie Abschluss, Berechnung und Rückrufe auseinanderfallen können. Nach [Abwägung von sechs Richtungen](Horizon/Research/DECISIONS.md) wird ein begrenztes, nur lesendes Loop-Protokoll untersucht. Quellverweise wurden gegen den Git-Stand der Basis geprüft. Die Gegenbeispiele sind zunächst theoretisch. Nächster Schritt ist der vorab festgelegte technische Vergleich einschließlich negativer Kontrollen.

## 2026-12-25 · Versuchsplan H1 vor Implementierung

[Prüffragen, Vergleichsverfahren und Abbruchkriterien](Horizon/Research/PROTOCOL.md) für zwei Treiberaufrufe und getrennte Störfälle festgelegt. Die Basisauswertung bekommt bewusst zusätzliche Informationen als starke Vergleichsbedingung. Die Matrix zählt unterscheidbare Verläufe. Die Prüfung umfasst keine Personen und keine reale Pumpe. Es liegen noch keine H1-Messergebnisse vor.

## 2026-12-25 · Planformen des unveränderten Swift-Algorithmus

Mit [frosty.py](Horizon/Lab/frosty.py) die Swift-Quellen des Release-Commits unabhängig vom Arbeitsstand kompiliert. 14 synthetische Szenarien reproduziert, beide Planmerkmale in allen 14 Referenzdateien bestätigt. Acht enthalten beide Merkmale, fünf nur Basal, eines keines. Ein reiner Bolusplan fehlt im Set. Der Fall mit alten Glukosedaten ist kein Beleg für einen erfolgreichen Loop. Die vollständige Golden-Abweichung in vier Fällen bleibt offen.

## 2026-12-25 · Unterscheidbarkeit am Modell der Release-Grenze

[Swift-Labor](Horizon/Lab/README.md) mit Ausschnitten aus dem unveränderten Release und kontrollierten Doubles für Pumpe und Speicher. Alle sechs Charakterisierungstests bestanden. Im festen Raster waren aus den modellierten Statusdaten 64 von 96 Einzelfragen eindeutig, mit zusätzlichen internen Feldern 80 von 96. Zwei verschiedene Fehlerorte blieben selbst mit Plan und Erfolgskennzeichen ununterscheidbar. Das sind Informationsgrenzen innerhalb der 48 Fälle. Sie messen kein Nutzerverhalten. Als Nächstes folgt der unabhängige Beobachter.

## 2026-12-25 · Ereignisprotokoll für eine Sitzung

Der [Swift-Kern](Trio/Sources/Horizon/Core) trennt Basal- und Bolus-Rückmeldungen, kann mehrere Beobachtungen einer Sitzung einordnen und behält höchstens zwölf Läufe. Erst ein gültiges Ende erlaubt die Feststellung „kein Aufruf“. Die tatsächliche Abgabe ist im Datenmodell nicht darstellbar. Bei der Verknüpfung gelangen nur Vergleichsergebnisse in den Verlauf. 15 Swift-Tests bestanden mit vollständiger Nebenläufigkeitsprüfung und Warnungen als Fehler, darunter Lücken, Abbruch, Überlauf der Historie und 128 konkurrierende Aufzeichnungskontexte. Noch keine App-Integration.

## 2026-12-25 · H1 · Beobachtung am echten Ausführungspfad

Die nur per TRIO_HORIZON aktivierten Beobachtungspunkte umschließen reguläre Ausführungen. [H1](Horizon/Results/H1.md) ergab in zwei Läufen 96 von 96 korrekt zugeordneten Aufruffragen gegenüber 80 mit den erweiterten Bestandsdaten. Die 102 Fälle pro Variante zeigten keine Abweichung an den verglichenen Ausführungsgrenzen. Beide Schalterstellungen wurden zusätzlich syntaktisch geparst. Keine iOS- oder klinische Prüfung. Die spätere Markierung eines anderen Datensatzes blieb in zwei gezielten Gegenbeispielen unerkannt. Diese Grenze wird gesondert untersucht.

## 2026-12-25 · Folgeversuche zu H1 festgelegt

Die beiden erst beim Markieren abweichenden Fälle und die enge Verteilung des H1-Vorteils motivieren [H2 und H3](Horizon/Research/FOLLOW_UP.md). Endpunkte, Störungen und Gegenproben vor der nächsten Implementierung beschrieben. Die Ergebnisse von H1 sind bereits bekannt. Folgeversuche daher explorativ. Nur Dokumentation, gegen das H1-Protokoll und die Fallliste geprüft.

## 2026-12-25 · H2 · Nachträgliche Zuordnung über die Freigabe hinaus

Getrennte Beobachtung des Markierens in `APSManager`, temporärer ID-Vergleich im Swift-Kern, Double und [H2-Bericht](Horizon/Results/H2.md). Zwei Wiederholungen mit je 114 Fällen pro Programm. Kein beobachteter Ausführungsunterschied. Beide bekannten späten Zeilenwechsel und beide kopierten UUIDs durch Objektvergleich erkannt. Der UUID-Vergleich allein übersieht die Kopien. H1 unverändert reproduziert. Sechs Release-Charakterisierungen, 20 strikte Swift-Tests und beide Syntaxprüfungen bestanden. Eine zunächst zu komplexe Swift-Testexpression bekam eine explizite Typangabe. Echte Core-Data-Zugriffe und Timing auf iOS bleiben offen.

## 2026-12-25 · H3a · Eine einfachere Alternative erreicht Gleichstand

[Vergleich mit einem Fehlerbit und bestehendem Info-Aufruf](Horizon/Results/H3a.md) in insgesamt 129 Laborläufen je Programm zweimal reproduziert. B mit jeder der beiden Ergänzungen erreicht ebenfalls 96 von 96. Der nachträgliche Logvergleich korrigiert eine zu weite Lesart der ersten Charakterisierung. 8 falsche Antworten bei 16 Fragen unter gezieltem Verlust des Logsignals in einer naiven Tabelle. Nach einem identischen Erfolg ein Statusbild trotz fünf verschiedener Anfänge. Alle vier früheren Fehler blieben bis zur elften Fortsetzung im Journal und wurden bei der zwölften verdrängt. Acht Paare mit verborgenen Labels bleiben ununterscheidbar. Sechs Charakterisierungen sowie H1 und H2 erneut bestanden. Kein Nachweis menschlichen Nutzens.

## 2026-12-25 · H3b · Systematische Störungen am Eingang des Journals

[20 Swift-Pfade und ihre 7.672 Teilfolgen](Horizon/Results/H3b.md). 7.501 erkennbare Lücken führten zur Enthaltung. 3.420 Überlagerungen bei der späten Meldung blieben korrekt zugeordnet. Sechs inhaltlich veränderte, weiter gültig nummerierte Fehlermeldungen wurden sämtlich akzeptiert. Diese negative Kontrolle begrenzt die Aussagekraft des Protokolls. Optimiert in Swift-5-Sprache zweimal und unoptimiert in Swift-6-Sprache einmal identische Zählwerte. Die Pfade sind vorgegeben, keine endlose oder reale Gerätekommunikation.

## 2026-12-25 · Zweisprachige Kurzfassung und aufklappbare Wiederholungen

Neuer [Überblick](Trio/Sources/Horizon/Core/HorizonOverview.swift) und [Textgenerierung](Trio/Sources/Horizon/Core/HorizonText.swift) für Simulator und Webbeispiele. 26 strikte Swift-Tests bestanden, darunter 256 geordnete Musterpaare, Uhrsprung und erste Verdrängung. Die Fallreihen H3a und H3b bleiben unverändert. Deutsch und englische Rückfallsprache, Gruppierung standardmäßig aus. Technische Eigenschaften der Texte geprüft. Menschliche Lesbarkeit und native Ansicht noch offen.

## 2026-12-25 · Simulatoransicht im Loop-Status

Der eingeklappte [SwiftUI-Abschnitt](Trio/Sources/Horizon/HorizonLoopPanel.swift) liegt nach der bestehenden Fehleranzeige. Er erhält einen Journalauszug ohne Verweis auf Manager oder Geräte. Originalansicht bei ausgeschaltetem Schalter bytegenau rekonstruiert und H1 mit 102 Fällen erneut bestanden. Syntax für arm64-iOS-Simulator in beiden Modi geprüft. Neue Dateien ohne Schalter unter Linux typgeprüft. [Apple-SDK-Prüfung](Horizon/IOS.md) mit Code 77 übersprungen. Der neue native Größen- und Sprachtest, App-Build, VoiceOver, iOS-Scheduling und die Gerätebuild-Sperre im Apple-Compiler sind nicht ausgeführt.

## 2026-12-25 · Treiberanalyse · Lücke zwischen Rückruf und späterem Gerätezustand

In fünf fixierten Implementierungen [konkrete Meldewege geprüft](Horizon/Research/DRIVERS.md). Unterschiedliche innere Zustände können denselben Kommunikationsfehler liefern. Ein späterer Delegate-Fehler und ein Statusflag können getrennt von der ursprünglichen Rückkehr auftreten. Debugzeilen sind eine zusätzliche vorhandene Informationsquelle. H4 vor der Umsetzung als getrennte Beobachtung geplant. Statische Quellcodelektüre und Prüfung der Submodul-Commits, keine Hardwaretests.

## 2026-12-25 · H4 · Separate Meldungen ohne erfundene Loop-Zuordnung

Neuer Sitzungsbereich für den letzten ausdrücklich ungewissen Treiberfehler und Gerätestatus, allgemeine Aufruffehler sprachlich präzisiert. [H4](Horizon/Results/H4.md) zweimal mit 86 Folgen und 175 Eingaben je Fassung. Keine Veränderung bestehender Journalzeilen oder verglichener Aufrufe. Erster Lauf zeigte unterschiedliche Testmodulnamen bei verschachteltem Fehler. Ursache im Versuchsaufbau behoben, Vergleich bleibt vollständig. 29 Swift-Tests, sechs Charakterisierungen sowie H1, H2 und H3a erneut bestanden. Syntaxprüfung der vier instrumentierten App-Dateien mit Schalter bestanden. Keine reale Pumpe oder Prüfung von Gerätezuständen außerhalb der modellierten Grenze.

## 2026-12-25 · H5 · Verbundener Replay mit unveränderter Swift-Pipeline

[14 Release-Szenarien](Horizon/Results/H5.md) über die echte Laufzeitberechnung, Validierung und die Swift-Ausführungsausschnitte bis zum Treiberdouble verbunden. Zweimal 70 Eingaben und 100 geprüfte Aufrufe je Fassung ohne Abweichung an den modellierten Grenzen. Im Teilvergleich 112 von 112 für Horizon und die erweiterte Auswertung mit vollständig zugeordneter Infozeile. Der Fall alter Glukosedaten legt anders als der vereinfachte H1-Abbruch keine neue Zeile an. Mit Vorgeschichte markiert das Modell die frühere Zeile um. H1 und die 14 Planformen zusätzlich reproduziert. Reale Geräte und klinische Wirkung ungetestet.

## 2026-12-25 · Reproduzierbare Daten für die Abschlusswebsite

[Zehn synthetische Abläufe](Horizon/Site/README.md) mit denselben Swift-Typen und deutschen Texten wie im Simulator erzeugt. Sieben Endzustände gegen H1 und H2 einschließlich der Zuordnung geprüft. Drei weitere Lehrbeispiele für fehlende Antwort, Lücke und separates Signal. Die lokale Webdatei enthält alle 48 primären Fälle sowie Vergleichszähler ohne Dosierungswerte. Zweimal identischer Export unter Swift 6, JavaScript-Syntaxprüfung bestanden. Gestaltung und Interaktion folgen.

## 2026-12-25 · Lokale Gestaltungsmittel für GitHub Pages

Neue Horizont-Illustration als WebP, eigene SVG-Marke, zwei lokal eingebettete WOFF2-Schriften mit Lizenztexten und [Quellennachweis](Horizon/Site/README.md). Dateiformate und Lizenzen geprüft. Leere `.nojekyll` für die statische Ausgabe unter `docs`. Keine Veröffentlichung oder externe Laufzeitabfrage.

## 2026-12-25 · Interaktive Projektseite und erste Browserprüfung

[Startseite](docs/index.html) mit zehn schrittweise erkundbaren Beispielen, Gegenüberstellung von Status und Aufrufen, vier Vergleichsfiltern, verstellbarem Sitzungsrückblick, Literatur und Entwicklungspfad. Sechs Chromium-Prüfungen auf einem lokalen Server unter dem Unterpfad `/TrioHorizon/` bestanden, darunter alle Schritte gegen den Swift-Export, Navigation, fehlendes JavaScript und 17 Breiten von 320 bis 1.920 Pixeln. axe-core 4.10.3 ohne gemeldete Verstöße in den geprüften Zuständen. Visuelle Kontrolle bei 390, 820, 1.280 und 1.400 Pixeln. Die lokale Datei war im Cloud-Browser gesperrt, die Tests nutzen deshalb HTTP auf der Loopback-Adresse. Verlinktes Datenlabor und Studienentwurf werden in den nächsten Schritten ergänzt. Keine Freigabe auf GitHub Pages.

## 2026-12-25 · Datenlabor · Gleiche Beobachtungen selbst untersuchen

[Zweite Seite](docs/labor.html) mit 48 wählbaren Fällen und drei Informationsständen, Darstellung der jeweils passenden Fälle und Prüfung gegen den Testtreiber. Der Export ermittelt die Gruppen durch erneutes Ausführen der Release-Ausschnitte. Bei Fall 48 verkleinert sich die Gruppe von vier über zwei auf einen Fall. Ein Test entdeckte eine doppelte HTML-ID beim JSON-Download. Behoben und für beide Seiten eine Prüfung aller IDs ergänzt. Neun Browsertests bestanden, darunter alle 144 Kombinationen, Pfeiltasten, JSON-Inhalt, 17 Breiten, axe-core und Menü. Gemessene Einschränkungen und nicht durchgeführte Prüfungen erläutert.

## 2026-12-25 · Studienentwurf zu Verständnis und Fehlinterpretationen

[Formative Untersuchung](Horizon/Research/HUMAN_FACTORS.md) mit bestehender Ansicht, gleich informierter Kurzform und Horizon entworfen. Zwölf synthetische Aufgaben aus H1, Lösungsschlüssel und 144 mögliche Anordnungen. `python3 Horizon/Study/design.py` reproduziert alle Zuordnungen einschließlich Position und direkter Vorgänger. Methodische Quellen für Crossover- und Machbarkeitsstudien ergänzend geprüft. Die 144 Anordnungen sind keine Fallzahlplanung. Keine Rekrutierung, Zuteilung, Datenerhebung oder ethische Freigabe. Die tatsächliche Prüfung des Verständnisses ist offen.

## 2026-12-25 · Wartepunkte und Rückstau vorab spezifiziert

Im bisherigen Double kehrt der Treiber unmittelbar zurück. Der [Folgeplan H6 und H7](Horizon/Research/INTERRUPTIONS.md) trennt einen absichtlich verzögerten Rückruf, den Abbruch eines Swift-Tasks und ein Ausbleiben der Aktualisierung der Ansicht. Die bisherige Implementierung begrenzt den sichtbaren Speicher, aber plant je Meldung eine Übergabe. Quellcodeprüfung der Continuation-Brücken, des Beobachters und des Labors. Noch keine Messung dieser neuen Bedingungen.

## 2026-12-25 · H6 · Wartende Aufrufe und kooperativer Task-Abbruch

[Vergleich mit Haltepunkten](Horizon/Results/H6.md) in den Speicher- und Treiberdoubles. Die 52 Durchläufe pro Build ergaben 68 Wartepunkte am Treiber, alle als begonnen mit offener Antwort erkannt. 22 Paare hatten vor und während des ersten Aufrufs gleiche Bestandsdaten einschließlich der bisherigen Logmarke. In sechs der 16 Varianten mit Abbruchflag am Basalaufruf folgte ein weiterer Aufruf, in allen drei Fassungen gleich. Kein Nachweis eines Abbruchwegs in der tatsächlichen App oder einer physischen Abgabe. Beim ersten Rücklesen verglich Python Tupel mit JSON-Listen. Typ im Export angeglichen, unveränderte H6-Datei zweimal reproduziert, H1 erneut bestanden.

## 2026-12-25 · H7 · Übergaben an die Ansicht zusammengefasst

Die [Messung an der Warteschlange](Horizon/Results/H7.md) vergleicht den Monitor aus `fbd44a2c6` mit einem begrenzten Sitzungsspeicher. In zwölf Vergleichen waren die Bestände nach jeder Abholung identisch. Bei vollständigem Anhalten der Mischfolge warteten zuvor 6.848 Übergaben und danach eine. Kurze Zwischenstände können entfallen. Die Reduktion erfolgt nun unter kurzer Sperre auf der aufrufenden Seite. Kosten und Verhalten im echten iOS-Scheduler offen. 32 Swift-Tests mit strikter Nebenläufigkeitsprüfung bestanden. H7 zweimal, H1, H2, H3a, H3b, H4, H5 und H6 erneut bestanden.

## 2026-12-25 · H7 · Kosten der Übergabe getrennt gemessen

Ergänzende [Zeitmessung](Horizon/Results/H7.md#explorative-zeitmessung-des-transports) mit einem kontrollierten Empfänger unter Linux. Bei Abholung nach jedem Lauf war die Zeit auf der Erzeugerseite in 20/20 Paaren größer, nach jeweils 128 Läufen in 20/20 Paaren geringer. Rohwerte und getrennte Befehle für Nachrechnung und neue Messungen hinterlegt. `timing.py --measure`, `timing.py` und erneuter Abgleich von H7 bestanden. Keine Latenzaussage über ein iPhone oder die Behandlung.

## 2026-12-25 · Hinweise bei widersprüchlicher Spur

[Entscheidung 08](Horizon/Research/DECISIONS.md#08--qualität-der-spur-von-der-zuordnung-trennen) trennt einen unbestätigten Hinweis von einem verlässlich erfassten Aufrufergebnis. Die ältere Historie nennt auch allgemeine Aufruffehler und Lücken. Die Web-Demo zeigt eine ausgelassene und eine später eingehende Meldung. 35 Swift-Tests einschließlich 2.048 Teilfolgen der Kontextprüfung, H3b, H7, Swift-Simulator-Syntax und alle neun Browserprüfungen einschließlich axe-core bestanden. Native Darstellung und menschliche Interpretation bleiben ungeprüft.

## 2026-12-25 · H8 · Den Alarmpfad genauer vergleichen

Die frühe Ausführungsprüfung erfasste nur den Aufruf von `processError`. Der [Prüfplan](Horizon/Research/INTERRUPTIONS.md#h8--bis-zur-anforderung-eines-alarms) erweitert diese Grenze bis zur Anforderung am Alarmmanager. Quelltext von Klassifikation, Wartebedingung, Alarmaufbau und nachgelagerten Filtern überprüft. Die Durchführung steht aus. Keine Veränderung der Alarme.

## 2026-12-25 · H8 · Anforderung von Alarmen bis zur Managergrenze

[Prüfergebnis](Horizon/Results/H8.md) für originale Klassifikation, Fehlerempfänger, Wiederholungsschwelle und Inhalt. In 449 Eingaben je Fassung 227 identische Anfragen, 123 zurückgehalten, 99 erfolgreiche Durchläufe. Bei acht verschachtelten Gegenproben forderte Trio eine Warnung wegen ungewisser Abgabe an und Horizon meldete den äußeren allgemeinen Fehler mit offener Abgabe. Zwei Durchläufe des H8-Vergleichs, H6 und sechs Charakterisierungen bestanden. Keine echte Alarmzustellung, keine Aussage zur Wahrnehmung oder Häufigkeit.

## 2026-12-25 · Alarmgrenze und weitere interaktive Prüfungen

Hinweis bei allgemeinem Aufruffehler im Simulatorentwurf und der Webdemo. [Datenlabor](docs/labor.html) um die Warte-, Rückstau- und Alarmversuche ergänzt. Die Oberfläche bezieht die drei Abholrhythmen und 20 Fehlervarianten direkt aus den Ergebnissen. Beide Wartepunkte der Demonstration mit H6 verglichen. 36 Swift-Tests und elf Chromium-Tests einschließlich axe-core und der H8-Auswahl bestanden. Die neue Darstellung auf schmalem und breitem Bildschirm kontrolliert. Keine Aussage über VoiceOver, Verständlichkeit oder Entlastung.

## 2026-12-25 · Release-Abgrenzung und Vergleich der Originalpakete

[Quellen- und Schalterprüfung](Horizon/Lab/guards.py) mit unnormalisierten Bytes, zwei negativen Kontrolltests, sechs isolierten Compilerfällen und Syntaxprüfung. Alles einschließlich H1 bestanden. Im aktuellen Checkout die beiden ursprünglichen Paketbefehle mit allen Testoptionen erneut ausgeführt. GlucoseSmoothing 28/28. AlgorithmPackage 233/234 mit vier Abweichungen desselben parametrisierten Tests. Bei allen vier JSON-Vergleichen nur die bekannten Felder `rate` und `reason` mit identischem Zahlenwechsel wie am 23. Dezember. Neu erzeugte Diagnoseausgaben nach `build/horizon/` verschoben. Keine Referenzwerte geändert. Apple-SDK und Vollbuild weiterhin offen.

## 2026-12-25 · Gemeinsamer Prüfbefehl und isolierte Originaltests

[Prüfbefehl](Horizon/verify.py) mit Kurzmodus, optimierten Swift-Tests, optionaler Browserprüfung und isoliertem Export der Originaltests. Der erste Kurzlauf zeigte ein Rennen im Browsertest beim Seitenwechsel. Auf Zieladresse und Ladeereignis synchronisiert. `python3 Horizon/verify.py --release --web` anschließend mit 18 bestandenen Schritten, darunter H1 bis H8 und elf Browserprüfungen, Apple-SDK übersprungen. [Originaltests im lokalen Release-Export](Horizon/Lab/legacy.py) separat ausgeführt. Exitcodes 0 und 1 mit denselben vier Felddifferenzen bei 28 und 234 Tests. Keine erzeugten Ausgaben in den Referenzverzeichnissen.

## 2026-12-25 · Website mit großer Schrift und drei Browsern geprüft

Bei vergrößerter Grundschrift konnten Navigation und lange deutsche Texte über den rechten Rand laufen. Das Menü richtet sich jetzt nach der verfügbaren Breite und Schriftgröße. Die aktive Auswahl kann umbrechen, das eigentliche Auswahlfeld bleibt nativ. Die Pfeiltasten im Datenlabor folgen der tatsächlichen Spaltenzahl. Die [Webanleitung](Horizon/Site/README.md) beschreibt lokalen Start, Prüfwerkzeuge und den vorbereiteten Pages-Pfad. Keine Veröffentlichung.

Die erweiterte Prüfung entdeckte in WebKit zusätzlich einen Überlauf des impliziten Auswahltexts in zwei schmalen Laboransichten. Jetzt bleibt dieser Text innerhalb des Felds. Die Sicherheitsrichtlinie der Seite blieb aktiv. Ein unzulässiger dynamischer Ausdruck im WebKit-Test wurde durch eine Selektorabfrage ersetzt. Bei abgeschaltetem JavaScript wartet der Test unter Firefox nicht mehr auf ein blockiertes Schrift-Promise.

Je 13 von 13 Prüfungen in Chromium 156, Firefox 153 und Playwright-WebKit 26.5 unter Linux bestanden, einschließlich axe-core 4.10.3, 54 Kombinationen mit 20, 24 oder 32 px Grundschrift, schmaler Tastatursteuerung und Vergleich des statischen Falls mit dem interaktiven. Keine Aussage zu echtem iOS, VoiceOver oder Verständlichkeit.

## 2026-12-25 · H9 vorab beschrieben

Die erste Logalternative aus H3a war auf eine Infozeile beschränkt. Die Release-Quellen enthalten zwei weitere Debug-Pfade mit explizitem Fehlerort und eine zweite Erfolgszeile. [H9](Horizon/Research/LOG_EVIDENCE.md) legt die Prüfung aller 16 Auswahlen, sechs Annahmen zu Verfügbarkeit und Zuordnung sowie eine unabhängige Abstandskontrolle vor der Ausführung fest. Quellcode und Logger-Voreinstellungen gelesen, noch keine neuen Messwerte. Keine echten Protokolle.

## 2026-12-25 · Die vier Meldungsarten des Releases getrennt beobachtet

Das Logger-Double in [Boundary.swift.in](Horizon/Lab/Boundary.swift.in) hält zusätzlich die geordnete Art der beiden möglichen Erfolgs- und Fehlermeldungen fest. Die Inhalte der Zeilen werden verworfen. Unveränderte App-Quellen. Der bisherige Vergleich der übrigen Beobachtungen prüft die neuen Unterschiede explizit.

Alle sieben Charakterisierungstests bestanden. In den 102 H1-Eingaben stimmt die Reihenfolge der Marker mit den Rückmeldungen des unabhängigen Treiberdoubles überein. H3a und H6 reproduziert. Die Robustheitsanalyse folgt separat.

## 2026-12-25 · H9 · Die vorhandenen Diagnosemeldungen sind eine starke Alternative

[Auswertung mit Gegenbeispiel](Horizon/Results/H9.md) für alle 16 Teilmengen und sechs Störannahmen. Je 48 + 70 Ausführungen pro Programm stimmen einschließlich der beobachteten Logger-Aufrufe überein. Mit den erweiterten Feldern von B genügen drei Meldungsarten im Raster selbst bei einer Auslassung oder einer Einfügung für 96 von 96 bzw. 112 von 112 eindeutige Fragen. Dürfen beide Störungen zusammen vorkommen, sinkt die in allen Varianten belegbare Zahl auf 80 bzw. 48. Fälle 21 und 23 zeigen den Grund. Die einfachen Logdaten verdienen mehr Gewicht als nach dem Ein-Zeilen-Versuch.

Sechs Kontrolltests bestanden, direkte Enumeration und getrennte Abstandskontrolle stimmen überein. Messung nach Ergänzung der konkreten Entscheidungsregel wiederholt und [H9.json](Horizon/Results/H9.json) reproduziert. Aufnahme in den vollständigen Prüflauf. Keine Auswertung realer Logs und keine Aussage zu deren Zuverlässigkeit, zum Therapieverlauf oder zu menschlichem Verständnis.

## 2026-12-25 · Datenlabor · Welche Informationen sind verzichtbar?

[H9 interaktiv](docs/labor.html#protokoll) kombiniert die beiden Fallgruppen, zwei Informationsstände, sechs mögliche Störungen und vier einzeln wählbare Meldungsarten. Wo die Antwort mehrdeutig ist, zeigt das Labor zwei tatsächlich verschiedene Verläufe und eine für beide mögliche Empfangsfolge. Keine Eingabe persönlicher Daten. Der [Export](Horizon/Site/export.py) prüft 384 Konfigurationen und die H1-Gruppen gegen den erneut ausgeführten Release-Ausschnitt.

14 Browsertests je Engine bestanden. Nach der sprachlichen Überarbeitung wurden Großschrift, Laborzugänglichkeit und alle 384 H9-Auswahlen erneut in Chromium, Firefox und WebKit geprüft. Lokale Sichtprüfung auf schmalem und breitem Bildschirm. Keine Studie zur Verständlichkeit.

## 2026-12-25 · Doppelte Ortszeit im Verlauf unterscheidbar

Der bisherige Formatierer zeigte am 25.10.2026 um 00:30 und 01:30 UTC in Berlin zweimal 02:30 an. [HorizonTimestamp](Trio/Sources/Horizon/Core/HorizonText.swift) zeigt jetzt für Start und getrennt empfangene Meldungen den GMT-Abstand der Anzeigezeitzone. Der Verlauf folgt weiter der Laufnummer. Ein regulärer Wechsel der Sommerzeit ist kein rückwärts laufender Zeitstempel.

Schnellprüfung erfolgreich, 37 Kernprüfungen. Gleiche lokale Uhrzeiten in Berlin, New York und auf Lord Howe Island für Deutsch und Englisch reproduziert, einschließlich einer Verschiebung um 30 Minuten. Die neuen Datumsangaben sind bei jedem dieser Paare verschieden. Das tatsächliche Layout unter iOS ist noch zu prüfen.

## 2026-12-25 · Getrennte Beispiele für den Darstellungsvergleich

[Swift-Beispiele](Horizon/Simulator/Samples.swift) für die zwölf vorbereiteten Aufgaben mit fester Zeit und acht gesonderte Situationen. Die kurze Darstellung ist nur für die abgeschlossenen Einzelaufgaben vorgesehen. Das [Prüfprogramm](Horizon/Simulator/check.py) vergleicht Ergebnisse und Zuordnung mit dem Treiberdouble aus H1, H2 und den CSV-Schlüsseln. Mit `--show 48` ist etwa die deutsche Textfassung des Falls auch ohne Apple-SDK lesbar.

Alle 20 Beispiele bestanden die Prüfungen im eigenständigen Swift-Programm. Schnellprüfung mit optimierten Pakettests erfolgreich, Xcode übersprungen. Die Simulatordarstellung und die unabhängige Prüfung der Informationsgleichheit bleiben offen. Keine Rekrutierung und keine Teilnehmendendaten.

## 2026-12-25 · Isolierter SwiftUI-Betrachter für die Simulatorprüfung

Der [Betrachter](Horizon/Simulator/Viewer.swift) stellt für die zwölf H1-Aufgaben die kompakte Ansicht und das echte Horizon-Panel mit demselben Kern gegenüber. Acht Zusatzbeispiele sind nur mit Kontext abrufbar. Ein eigenständiges [Buildskript](Horizon/Simulator/build.sh) benötigt weder die Trio-App noch deren Projekteinstellungen und installiert nichts. [Schritte und Grenzen](Horizon/IOS.md).

Prüflauf unter Linux bestanden. Kontrolliert wurden das Plist-Manifest, die acht verwendeten Swift-Quelldateien, die Syntax für zwei Simulatorarchitekturen, sechs isolierte Fälle des Kompilierungsschutzes und die 20 Beispiele. Verifiziert wurden auch die deutschen Textausgaben der Fälle 15, 44 und 48. Der SDK-Schritt meldet Exitcode 77. Apple-Typprüfung, Paketbau, Simulatorstart, Layout und VoiceOver bleiben offen.

## 2026-12-25 · H10 vorab festgelegt

[Prüfplan](Horizon/Research/BEFORE_NUMBERING.md) für den Ausfall direkt an einer Beobachtungsstelle vor der Vergabe von Ereignisnummern. Aus der bisherigen Grammatik ergibt sich der Verdacht, dass ein fehlendes Paar eine Aussage „kein Aufruf“ erzeugen kann. Der Stand `a721139ee` ist für den Vorhervergleich fixiert. Noch keine neuen Messergebnisse. Keine Störung des Treibers oder der Original-App vorgesehen.

## 2026-12-25 · H10 · Ausfall vor der Nummerierung bestätigt

Der am Commit `a721139ee` festgehaltene Beobachter gab in [der gezielten Störung](Horizon/Results/H10-before.json) bei 18 von 82 H1-Varianten und 90 von 408 H5-Varianten mindestens eine falsche Antwort. In 20 bzw. 106 einzelnen Antworten hieß es fälschlich „kein Aufruf“. In zwei bzw. acht Fällen wurde eine ausdrücklich ungewisse Antwort dem falschen Aufruf zugeordnet. Die ungestörten Kontrollen waren 48/48 und 70/70 vollständig richtig. Die gemessenen Ausführungsmerkmale stimmten mit der unveränderten Referenz überein.

Die [Auslassungen](Horizon/Lab/omissions.py) betreffen nur die vier Stellen zur Beobachtung in temporär kompilierten Kopien. Dies ist ein konkreter Mangel des frühen Forschungsentwurfs unter dieser angenommenen Störung. Keine Aussage über die Häufigkeit und kein beobachteter Fehler des offiziellen Trio. Eine Gegenprüfung am aufrufenden Zweig ist erforderlich.

## 2026-12-25 · H10 · Ausgeführte Zweige mit den Aufrufmeldungen abgleichen

In der Simulatorfassung vergleicht der Beobachter die betretenen Verzweigungen mit den beobachteten Aufrufanfängen. Auch eine erfolgreiche Ausführung ohne Aufruf braucht eine explizite Rückmeldung. Keine erneute Auswertung der Dosierbedingungen. Beim Fehlen von Angaben werden die Antworten zurückgenommen. Ein ausdrücklicher Hinweis auf Ungewissheit bleibt unzugeordnet erhalten.

[H10](Horizon/Results/H10.md) reproduzierte den früheren Befund und zeigte in den 82 bzw. 408 Varianten mit Auslassungen keine falschen Antworten mehr. Dafür bleiben alle 164 bzw. 816 Antworten offen, auch die zuvor 12 bzw. 58 richtigen. Alle ungestörten Korrektheitsprüfungen in diesen beiden Gruppen blieben erhalten. Bei alleiniger Unterbrechung der Gegenprüfung blieben 24 bzw. 68 Läufe ohne Zuordnung. **Grenze** bei gleichzeitig manipulierten Meldungen beider Beobachtungsebenen. In 12 von 28 bzw. 58 von 100 Varianten wurde weiterhin ein Aufruf fälschlich ausgeschlossen.

39 Kernprüfungen und Schnelllauf erfolgreich. Beim vollständigen Lauf stoppte H4 in der Erzeugung des synthetischen Ausgangszustands. Das dort manuell erzeugte Bolusbeispiel enthielt noch keine Zweigmeldung. Eingabe ergänzt, H4 danach gegen unveränderte Ergebnisse bestanden. H1 bis H3b sowie H5 bis H9 bestanden. Apple-SDK weiterhin nicht verfügbar.

## 2026-12-25 · Aussagegrenze in Simulator und Datenlabor präzisiert

Die Befunde aus H10 führen zum Wortlaut „Kein Aufruf erfasst“ und „No call recorded“. Die strenge Bewertung gegen das Treiberdouble bleibt unverändert. [Fall 24 im Datenlabor](docs/labor.html#auslassung) stellt vier Beobachtungssituationen einschließlich der früheren Fehlzuordnung und des gemeinsamen Ausfalls gegenüber. Herkunft und Vereinheitlichung der Begriffe sind in der [Webanleitung](Horizon/Site/README.md) dokumentiert.

Die zweite H10-Ausführung stimmte mit den Ergebnisdateien überein. Während der Textüberarbeitung hatte der parallele Datenvergleich die noch alte Webdatei beanstandet. Nach erneuter Erzeugung bestand die Schnellprüfung mit optimierten Tests. Die erste Browserprüfung suchte das H9-Beispiel zu allgemein und erfasste zusätzlich die Vergleichsüberschriften von H10. Selektor auf das H9-Beispiel begrenzt. Danach je 15 von 15 Prüfungen in Chromium, Firefox und WebKit bestanden.

## 2026-12-25 · Quellen bis zum unveränderten Code nachprüfen

Die [Analyse der Referenz](Horizon/Research/BASELINE.md) führt zu den Dateien und Zeilen des eingefrorenen Releases. [Neue lokale Prüfung](Horizon/Site/links.py) für Webseiten, Projekttexte und Zitate einschließlich der sechs benutzten Submodule über `python3 Horizon/verify.py --quick --links`. Im ersten Entwurf wurde der Schrägstrich im Namen der Referenz als Pfadtrenner interpretiert. Der Zweig ist nun dem festen Commit zugeordnet. 408 lokale und 62 versionsgebundene Verweise geprüft. Fünf manuell eingespeiste Gegenbeispiele wurden korrekt abgewiesen. Keine externen Literaturseiten dafür abgerufen. Inhalt und Reichweite der Belege bleiben gesondert zu beurteilen.

Der vollständige optimierte Lauf mit Webtests nach der letzten Textänderung endete mit 22 erfolgreichen Gruppen. Die Schnellprüfung einschließlich Verweisen bestand mit sieben Gruppen. Xcode war in beiden Läufen nicht verfügbar.

## 2026-12-25 · H11 · Grenze der Zuordnung vorab festgelegt

[Versuchsplan](Horizon/Research/PARTIAL.md) für alle Kombinationen fehlender Aufruf- und Zweigmeldungen. Nur bei gleicher Antwort aller noch möglichen Verläufe soll eine Aussage zulässig sein. Eine zweite Auswertung lockert die Annahme, dass jeder Fehler nach dem Lesen vom Treiber kommt. Keine Änderung am App-Code oder bisherigen Messwerten. Vor dem Versuch die sechs erreichbaren Beobachtungsstellen und den Fehlerpfad im Quellcode abgeglichen.

## 2026-12-25 · H11 · Eindeutigkeit bei fehlenden Beobachtungen

[Messung und Gegenbeispiele](Horizon/Results/H11.md) nach Plan `ee69cd723`. Je Kontroll- und Forschungsbuild 362 Varianten aus H1 und 1.722 aus H5. Die beiden Swift-Regeln stimmen für alle 128 bzw. 192 Beobachtungen mit der vollständigen Aufzählung in Python überein. Tabellenwerte separat gegen die Messdatei geprüft. Die Grenze des Wartezeitlimits im Labor wächst für große verbundene Felder mit der Fallzahl.

Der erweiterte gemeinsame Verlust verdeckt in 90 bzw. 452 Varianten mindestens einen ganzen Aufruf. Bei zwei bzw. acht Varianten schreibt H10 eine Ungewissheit dem falschen Schritt zu. Der weitere Ansatz W vermeidet im Modell falsche Aussagen, enthält sich aber auch bei 36 von 48 bzw. 78 von 136 eigentlich vollständig beobachteten Antworten. Das engere Modell E versagt bei zusätzlichen Fehlerquellen. Beide bleiben Laborvarianten. Nächste Frage ist ein positiver Beleg direkt am Fehlerrückruf.

Die separat aus dem unveränderten Release exportierten Tests meldeten erneut 28 bestandene Glättungstests und vier Probleme in einem parametrisierten Test unter 234 Tests des Algorithmuspakets. Gleiche Szenarien und Felder wie zu Beginn, Exitcode 1 unverändert.

## 2026-12-25 · H12 · Beleg im Fehlerrückruf vorab planen

H11 im zweiten vollständigen Durchlauf mit der überarbeiteten Benennung des Zählers unverändert reproduziert. [Plan für H12](Horizon/Research/FAILURE_SITE.md) erfasst nur den Typ des Aufrufs beim Fehlerrückruf. Vor der Implementierung festgelegt, dass auch ein Ausfall dieses Belegs und eine inhaltlich falsche Meldung zu prüfen sind. Kritische Grenze bleibt eine falsche Fehlerzuordnung unter reinen Auslassungen.

## 2026-12-25 · H12 · Eine Fehlerzuordnung verlangt einen direkten Beleg

[Prüfergebnis](Horizon/Results/H12.md) nach Plan `f83e21a0c`. Der Simulator speichert die Art des Aufrufs am vorhandenen Fehlerrückruf kurzzeitig im laufenden Beobachter. Die neue Regel enthält sich ohne passenden Einzelbeleg. Keine falsche Fehlerzuordnung unter den geprüften Auslassungen. In 14 von 90 und 74 von 452 Läufen mit mindestens einem unbemerkten Aufruf verbleiben falsche Ausschlüsse. Ein zusätzlich vertauschter Beleg führt zu vier bzw. 16 falschen Fehlerorten. Keine Übertragung auf reale Ausfallraten.

H11 am vorherigen Stand `4e437bb8e` separat reproduziert. 714 und 2.954 aktive H12-Durchläufe gegen die jeweiligen unveränderten Kontrollfälle geprüft. Berichtstabelle gegen JSON abgeglichen. Die Schnellprüfung mit 42 Kerntests sowie H1, H6, H8 und H10 bestanden. Kein Xcode. Auswirkungen der zusätzlichen Arbeit am Fehlerrückruf sind auf Apple-Plattformen offen.

## 2026-12-25 · Datenlabor · Welche Erklärung trägt noch?

Zwei neue interaktive Ansichten für [vereinbare Abläufe](docs/labor.html#belege) und den [Nachweis des Fehlerorts](docs/labor.html#fehlerort). 384 Kombinationen aus Beobachtung und Fehlerannahme sowie zwölf Darstellungen der H12-Vergleiche mit richtigen, offenen und falschen Antworten. Der Export lädt die Messwerte aus dem Projekt und prüft die möglichen Antwortpaare mit Swift und Python.

Je 17 erfolgreiche Browserprüfungen in Chromium 156, Firefox 153 und WebKit 26.5 einschließlich beider axe-core-Prüfungen. Zusätzliche Sichtprüfung der erweiterten Bedienung auf 320, 390 und 1.360 Pixeln. Keine Tests mit Menschen, VoiceOver oder realen Geräten. Keine Veröffentlichung.

## 2026-12-25 · Sicherheitsgrenzen für weitere Forschung

Der [Risikobericht](Horizon/Research/SAFETY.md) ordnet die Softwarebefunde aus H1 bis H12 möglichen Fehlinterpretationen zu. Grenzen der Erfassung, bestehende Datenflüsse, kurze Speicherung der Kennungen, verbleibende Zeit- und Fehlerrisiken sowie Kriterien für einen Stopp sind getrennt dokumentiert. Gegen den Quellcode von Recorder, Journal, getrennten Meldungen und Ansicht sowie die Ergebnisse geprüft. Die lokale Verweisprüfung bestand. Eine formelle Risikobeurteilung, klinische Bewertung und Untersuchungen mit Menschen stehen aus.

## 2026-12-25 · Einstieg und Übergabe im Entwicklungsbranch

Der [Überblick](Horizon/README.md) verbindet Demo, Vergleichsgruppen, Grenzen, Studienplan und zwölf Versuchsreihen mit den Befehlen zum Wiederholen. In [README](README.md) und [NOTICE](NOTICE.md) kennzeichnen Vorspanne die eigenständige Änderung und Lizenz. Die ursprünglichen Texte bleiben bytegleich erhalten. Die [Arbeitsregeln](AGENTS.md) enthalten den unmittelbaren Push nach jedem Zwischenstand und den Einstieg in die Prüfungen.

Die acht Ergebnisangaben der Vergleichstabelle wurden gegen H1, H3a und H5 kontrolliert. Die Prüfung mit `--links` vergleicht die beiden Originaltexte nun dauerhaft mit dem Release und prüft die Verweise der Vorspanne. 537 lokale und 66 feste Git-Verweise erfolgreich geprüft. Kein Eingriff in die Lizenzdatei, die Referenz oder den Veröffentlichungsstatus.

## 2026-12-25 · Verständlichkeitsprüfung · feste Kopplung an Vorgeschichte aufgelöst

Im bisherigen Aufgabenschlüssel trat jede ausdrücklich ungewisse Antwort mit einem vorigen Erfolg auf, jeder allgemeine Aufruffehler ohne. In der Modellierung der Referenz unterscheidet sich bei allen sechs Fehleraufgaben der Statusring mit der Vorgeschichte. [Überarbeitung](Horizon/Study/README.md) mit zwölf Paaren aus 24 H1-Fällen. Die 144 Reihenfolgen sind mit jeweils gegenteiliger Vorgeschichte angelegt. Pro möglicher Person bleiben es zwölf Aufgaben. Eine vollständige Sechsergruppe enthält jede Kombination aus konkretem Fall und Darstellung einmal.

Alle 3.456 Aufgabenpositionen der CSV-Datei separat gegen die Fälle und die geplante Verteilung geprüft. Der portable Swift-Betrachter stimmt für jedes Paar mit H1 und H2 überein. Beispiel 24 und 48 liefern bis auf die Nummer denselben Text. Die Schnellprüfung mit Links und Webtests bestand in acht Gruppen. Xcode fehlt. Kein tatsächlicher Referenzbildschirm, keine Zuteilung und keine Studie mit Menschen. Der vollständige optimierte Lauf unmittelbar vor der Überarbeitung der Materialien bestand mit 25 Gruppen und der gleichen Xcode-Einschränkung.

## 2026-12-25 · Nachsuche zu Wahrnehmung, Beobachtungsverlust und Studienaufbau

[Evidenznotiz](Horizon/Research/EVIDENCE.md) und [Suchprotokoll](Horizon/Research/SEARCH.md) um die gezielte Nachsuche nach H12 ergänzt. Berichte zu Pumpenereignissen haben keinen zuverlässigen Nutzungsnenner. Die behördliche Mitteilung zur Wahrnehmung von Smartphone-Warnungen zeigt eine zusätzliche Grenze der Messung am App-Aufruf. Die Einordnung der Verlustmodelle und der balancierten Versuchsplanung erfolgt nachträglich. Volltexte und Abstracts getrennt gekennzeichnet. Die lokale Verweisprüfung bestand.

Aus einem reinen Git-Export der benötigten Projektdateien funktionierten der frisch kompilierte Swift-Kern mit 42 Tests, die Prüfung der Paare und alle 17 Chromium-Prüfungen. Alle 14 Webdateien waren im Export enthalten und unverändert. Kein gesonderter Arbeitsbranch und kein zusätzlicher Worktree.

## 2026-12-25 · H13 · Prüfgrenze vor dem Benachrichtigungsdienst

Nach H8 ist die Weitergabe einer Alarmanforderung offen. Der [Prüfplan](Horizon/Research/NOTIFICATIONS.md) trennt die Startprüfung des Loops von der Weitergabe einer Meldung. Zwei unterschiedliche fehlgeschlagene Aufrufe können dieselbe Kennung liefern. Gegenproben zu Zeitgrenzen, Quittierung, Rückzug, Fehler der Systemplanung, Konfiguration und Instanzwechsel festgelegt. Bisher nur Quelltextanalyse, keine Ausführung von H13. Keine Änderungen an der App.

## 2026-12-25 · H13 · Aufruf, Alarmanforderung und Weitergabe getrennt geprüft

[H13](Horizon/Results/H13.md) führt die tatsächlich erzeugten APS-Anforderungen bis an stille Benachrichtigungsdoubles. 807 Läufe und 24 getrennte Prüfungen des LoopGuard pro Programm. Je 585 Eintritte im Alarmmanager, 541 Aufrufe zur Benachrichtigungsplanung. In 36 von 160 gezielt konstruierten Paaren blieb die zweite Planung aus. 24 dieser 36 enthalten einen positiven Zeitabstand. Bei gleicher Kennung lag die Grenze auch nach Quittierung oder simulierter Fehlerrückmeldung bei 300 Sekunden. Die Steuerung der App blieb unverändert. Kein Test tatsächlicher Zustellung oder Wahrnehmung.

Die Messung bestand gegen die unabhängigen Fallkontrollen, die H8-Kontrollen und im Vergleich aller drei Programme. Pilot, Ergebnisexport und Wiederholung ohne Schreiboption stimmten überein. Alle 160 Paare und Summen nach Bedingung gesondert geprüft. Der vollständige Prüflauf enthält H13. Verweisprüfung mit 574 lokalen und 78 fixierten Git-Verweisen erfolgreich. [Entscheidungen](Horizon/Research/DECISIONS.md) und [Risikoübersicht](Horizon/Research/SAFETY.md) ergänzt. Als Nächstes sollen die Erklärung der Ansicht und die interaktive Darstellung der Zeitgrenze folgen.

## 2026-12-25 · Hinweis zur Warnung am ungewissen Rückruf

Die [gemeinsame Anzeige](Trio/Sources/Horizon/Core/HorizonText.swift) benennt jetzt bei ausdrücklich ungewisser Rückmeldung die Grenze der Alarmwahrnehmung. Die Einordnung der Rückmeldung bleibt gleich, ebenso die schon vorhandene Warnung bei einem allgemeinen Fehler. Die kompakte und ausführliche Versuchsansicht verwenden den gleichen Text. Der [Interviewplan](Horizon/Research/HUMAN_FACTORS.md) trennt eine Zusatzfrage zu Alarmen von den vorab bestimmten Endpunkten. Website-Daten aus dem Swift-Kern neu erzeugt.

Zusätzlicher Swift-Test für beide Aufrufe, passende und unpassende Kennungen in Deutsch und Englisch. Acht Gruppen der Schnellprüfung mit Web- und Verweisprüfung bestanden, darunter 43 Swift- und 17 Chromium-Tests. Xcode fehlt. Kein Nachweis der Verständlichkeit.

## 2026-12-25 · Datenlabor · die Zeit zwischen zwei Alarmanforderungen

Unter [H13](docs/labor.html#weitergabe) zeigt die Website die 160 Messpaare. Acht einzeln wählbare Zeitabstände, beide Reihenfolgen, gleiche oder andere kritische Kennung und fünf Bedingungen. Der Hinweis auf die ausstehende Zustellprüfung bleibt auch ohne JavaScript erhalten. Den Forschungsabschnitt um Natale und den FDA-Hinweis ergänzt. Der Datenexport ist gegen die Summen und die Zahl der einzelnen Paare gesichert.

Alle 18 Tests einschließlich der automatisierten axe-Prüfungen in Chromium 156, Firefox 153 und Playwright-WebKit 26.5 bestanden. Die neue Browserprüfung vergleicht jedes Paar mit der JSON-Datei, prüft den Tastaturwechsel bei 299 Sekunden und die Fehlerrückmeldung. Manuelle Bildprüfung bei 1.368 und 390 Pixeln. Die acht Zeiten stehen mobil in zwei Viererreihen, bei sehr großer Schrift in Zweierreihen. 589 lokale und 78 fixierte Git-Verweise geprüft. Kein Test mit Assistenztechnik oder echten Personen.

## 2026-12-25 · H14 · Negativen Befund vorab prüfbar machen

Der [Versuchsplan](Horizon/Research/NEGATIVE_EVIDENCE.md) präzisiert die Grenze des H12-Gegenbeispiels. Aufruf und Überspringen sollen jeweils eine eigene Meldung liefern. Ein isolierter Swift-Versuch, nur einen `else`-Teil mit einem Schalter einzufügen, scheiterte am Parser. Eine erneute Auswertung der Dosierbedingungen und eine Aufweichung des Vergleichs ohne Schalter bleiben ausgeschlossen. Für den alternativen Abschnitt wird ein zusätzlicher exakter Vergleich zur Bedingung. Die bisherigen Fehlerberichte bleiben erhalten. Verweise erfolgreich geprüft. Die neue Messung ist noch offen.

## 2026-12-25 · Historische Kontrollen für H10 bis H12 eingefroren

Die erste Zweigkontrolle und die zusätzliche Kontrolle im Fehlerrückruf werden wie die früheren Varianten aus den archivierten Git-Objekten aufgebaut. Die Arbeitsfassung lässt sich dadurch verbessern, ohne die Kontrollversuche umzudeuten. Die [Laboranleitung](Horizon/Lab/README.md) nennt die jeweiligen Commits. Die Python-Aufrufe für H10, H11 und H12 bestanden erneut, einschließlich H5 mit der echten Szenarioberechnung. Sämtliche Ergebnisdateien blieben unverändert. Die unvollständigen H14-Labordateien gehören zum nächsten Schritt.

## 2026-12-25 · H14 · Übersprungene Zweige positiv belegen

[Prüfergebnis](Horizon/Results/H14.md) und [Entscheidung](Horizon/Research/DECISIONS.md). Dreizustandsbeleg direkt aus den beiden Entscheidungen. Eine fehlende Meldung ersetzt keine ausdrückliche Angabe „übersprungen“. Beide Quelltextfassungen im Ausführungsabschnitt werden gegen den Release geprüft. Vier Kontrolltests einschließlich sechs absichtlich abweichender Quelltexte bestanden. Die neue Schutzprüfung gehört zu `--quick`. Ein Prüfaufruf in Xcode ist damit nicht verbunden.

H1 und H5 mit 1.396 und 5.550 Varianten ausgeführt. Die Testzahlen aus den Aufrufantworten getrennt nachgerechnet. 1.144 und 4.764 Verlustfälle an den untersuchten Stellen, alle Antworten offen, kein falscher Ausschluss. In den H12-Teilmengen mit völlig verdecktem Aufruf gingen damit auch 12 bzw. 58 richtige Antworten verloren. Ein absichtlich falscher Beleg zum Überspringen täuschte den Beobachter in 12 von 28 bzw. 58 von 100 Varianten. Die Vertauschungsfehler aus H12 bleiben reproduzierbar.

44 Swift-Tests, drei Prüfungen der Versuchsabdeckung und die acht Gruppen mit Schnell-, Browser- und Verweisprüfung bestanden. H1, H4, H5, H6, H8 und H13 nach der Umstellung unverändert reproduziert. Xcode nicht vorhanden. Keine Aussage über die Ausfallwahrscheinlichkeit. Die Abschlussverarbeitung und die Beobachtung der Datensatzauswahl sind in dieser Auslassungsreihe als intakt vorausgesetzt.

## 2026-12-25 · H15 · Voraussetzungen für den Abschluss prüfen

[Prüfplan](Horizon/Research/TERMINAL.md) vor Ausführung. H14 unterstellt eine intakte Beobachtung der Datensatzauswahl und eine intakte Übergabe des Abschlusses. Die Abfolge aus Rücknahme und anschließendem gewöhnlichem Abschluss sowie der frühe Verlust des Auswahlvermerks sind zwei mögliche Gegenbeispiele. Kopplung der Rücknahme an den Ausgang und Vorsicht bei Fehlern des Pumpentyps als Alternativen formuliert. Die Prüfung umfasst auch vollständig verlorene ungewisse Hinweise. Die Verweise wurden kontrolliert. Keine Messung vor diesem Eintrag.

## 2026-12-25 · H15 · Erste Abschlussmeldung als eigenständige Schwachstelle

[Messung vor der Änderung](Horizon/Results/H15-before.json) mit dem [H15-Labor](Horizon/Lab/terminal.py) und dem Beobachter aus `10377ccf2`. Wiederholbar mit `python3 Horizon/Lab/terminal.py --before-only`. Der erste Versuch endete vor dem Lauf, weil eine Quelltextmarke auch in der Speicherung vorkam. Die Störstelle auf den Lesekontext in `setValues` eingegrenzt. 7.032 H1- und 206 H5-Varianten an den Ausführungsgrenzen gleich zur Referenz. Die Summen und die Anzahl expliziter Ungewissheiten wurden zusätzlich aus der Datei geprüft.

Bei Entzug des ersten Abschlussbeitrags und intakter Auswahl 288 falsche Antworten in 208 von 1.168 konstruierten H1-Läufen. Darunter 32 falsch zugeordnete ungewisse Rückmeldungen. Beim Entzug der Auswahl bei intaktem Abschluss zusätzlich 32 falsche Antworten in 24 von 1.168 Läufen. Das sind keine Fehlerzahlen aus realen Nutzungen. Zwei Störserien mit der echten Szenarioberechnung bestätigten die Möglichkeit. Die eigentliche Abhilfe und der Vergleich sind noch offen.

## 2026-12-25 · H15 · Zuverlässigkeit und Abschluss gemeinsam übermitteln

Der [einteilige Abschluss](Horizon/Results/H15.md) enthält das Ergebnis der Prüfung. Ohne beobachtete Auswahl ist ein Fehler vom Pumpentyp ein Grund zur Enthaltung. Die Klassifikation ändert die Weitergabe des Fehlers nicht. Beide historischen Fehlermuster reproduziert, anschließend mit der Änderung keine falsche Aufrufantwort in 7.032 bzw. 206 Varianten. **Verlust an Information** beim Entfernen des einzigen Abschlusses. In der H1-Gruppe mit Entzug des ersten Abschlussbeitrags gingen nun alle 384 Hinweise auf Ungewissheit verloren, zuvor 10. Das muss getrennt von der Vermeidung falscher Zuordnungen bewertet werden.

46 optimierte Swift-Tests und alle acht Gruppen der Schnellprüfung mit Web und Verweisen bestanden. H1, H4, H5, H6, H7, H8 und H13 unverändert für die überprüften Aufrufe und Nebenwirkungen. Xcode fehlt. Eine zusätzliche Gegenprobe über die ohnehin vorhandene Nachbearbeitung ist sinnvoll. Es fehlt noch die zusammenhängende Darstellung der letzten Störversuche auf der Website.

## 2026-12-25 · H16 · Fehlenden Hinweis über die bestehende Nachbearbeitung absichern

[Prüfplan](Horizon/Research/REDUNDANCY.md) nach dem Rückschritt bei der Erhaltung von Hinweisen in H15. Ein Wahrheitswert darf einen fehlenden Hinweis als unbestätigt erhalten. Keine nachträgliche Zuordnung zu einem Aufruf. Einzelner und doppelter Verlust, widersprüchliche Angaben sowie zwei übereinstimmend falsche Angaben sind getrennt zu messen. Noch keine H16-Ausführung.

## 2026-12-25 · Gegenproben vor dem zweiten Hinweis erhalten

Die Prüfungen von H3b und H15 verwenden für den letzten Stand ohne wiederholten Hinweis die Fassung `dec69115a`. Die frühere Empfängerprüfung und alle 7.032 bzw. 206 H15-Fälle pro Beobachter waren damit erneut erfolgreich und ergaben unveränderte Messdateien. Die H16-Version mit geänderter Nachbearbeitung wird separat geprüft. Der historische Vergleich bleibt dadurch auch bei geänderter Form der Ereignisse ausführbar.

## 2026-12-25 · H16 · Bestehenden Bericht um einen Wahrheitswert ergänzen

[Messung](Horizon/Results/H16.md) und [technische Entscheidung](Horizon/Research/DECISIONS.md). Ein zusätzlicher Wahrheitswert in der vorhandenen Nachbearbeitung erhält bei fehlendem Abschluss einen unbestätigten Hinweis. Keine nachträgliche Aufrufzuordnung. In der H15-Gruppe mit Entzug des ersten Abschlussbeitrags gingen 0 statt 384 ungewisse Hinweise verloren. Keine andere Aufrufantwort in den 7.032 und 206 Wiederholungen. Bei 48 bzw. 70 zusätzlichen Grundfällen mit jeweils vier Bedingungen blieben Programmablauf und Zahl der Ereignisse gleich. Fehlten beide Beiträge, gingen alle 8 bzw. 21 Hinweise verloren.

Sechs einzeln vertauschte Fehlerangaben wurden erst mit Eintreffen des zweiten Beitrags erkannt. Bei drei ursprünglich allgemeinen Fehlern blieb jeweils ein unbegründeter unbestätigter Hinweis. Sechs gemeinsame Verfälschungen blieben unerkannt. H3b-Kontrollen erneut geprüft. 48 optimierte Swift-Tests, 18 Chromium-Tests, Demo- und Betrachterabgleich, die weiteren Gruppen der Schnellprüfung und lokale Verweise erfolgreich. Keine Apple-SDK-Prüfung. Die vollständige Wiederholung aller Laborversuche läuft. Die Darstellung der letzten drei Versuche folgt.

## 2026-12-25 · Daten für das Labor zu H14 bis H16

Der [Export](Horizon/Site/export.py) erzeugt für H1-Fall 48 mit dem Swift-Empfänger vier Endstände aus derselben Ausgangssituation. Entzogen werden Abschluss, Nachbearbeitung, beide oder keine der beiden Meldungen. Wortlaut, Aufrufzustände und Grenzen stammen aus dem Prototyp. Die Messdaten zu den übrigen H1- und H5-Läufen werden getrennt geführt. Die Auslassungen aus H14 sind von falschen Inhalten getrennt.

Die Prüfung des Exports nach dem Schreiben war zweimal erfolgreich. Sie verlangt unter anderem den unveränderten Endstand bei vollständigem Empfang, die korrekten Antwortpaare und die geprüften H15-/H16-Kategorien für alle vier Bedingungen. Die sichtbare Gegenüberstellung folgt im nächsten Schritt.

## 2026-12-25 · Website · Überspringen, Lücken und der unbestätigte Hinweis

Das [Datenlabor](docs/labor.html) zeigt die historische Fassung H12 und H14 mit identischen Auslassungen nebeneinander. Abweichende Inhalte bleiben eine eigene Gegenprobe. Nach der Erklärung des H15-Gegenbeispiels lassen sich in H16 die beiden Meldungen für Fall 48 einzeln entfernen. Die Zahlen des Zusatzversuchs über 48 und 70 Grundfälle sind von der vorherigen Wiederholung mit 384 Hinweisen getrennt. Risiken und Verlauf auf der Startseite, Verweise auf ältere Experimente und die Anleitung sind aktualisiert.

Alle 20 [Browserprüfungen](Horizon/Site/test_pages.py) einschließlich automatischer axe-Prüfungen bestanden je in Chromium 156, WebKit 26.5 und Firefox 153. Geprüft sind auch die vier neuen Balken, beide Versuchsreihen und die acht Kombinationen für Empfang und Zahlenvergleich. Sichtprüfung in breitem und schmalem Fenster, JavaScript-Syntax und Verweisprüfung erfolgreich. Das ersetzt keine Untersuchung mit Menschen. GitHub Pages wurde nicht aktiviert.

## 2026-12-25 · H17 · Prüfplan zum Text des Rings

Die [Untersuchung](Horizon/Research/ACCESSIBLE_STATUS.md) fragt, ob derselbe für die Sprachausgabe bestimmte Text trotz unterschiedlicher Ringfarbe entstehen kann. Die Analyse des Quelltexts hat dazu eine prüfbare Vermutung ergeben. Drei gezielte Paare, jeweils in Ruhe und während der Berechnung, ein vollständiges Kontrollraster und zwei einfachere Alternativen sind vor der Messung festgelegt. Die lokalen Verweise und fünf zusätzlichen Release-Zitate sind geprüft. VoiceOver und die übrige Oberfläche sind nicht Teil dieser technischen Messung.

Zusätzlich aus einem frischen Archiv von `ec007352a` ohne Zugriff auf das umgebende Git-Repository geprüft. Alle 14 Website-Dateien einschließlich `.nojekyll` stimmten überein. 48 optimierte Swift-Tests und 20 Chromium-Tests erfolgreich, die 288 Anordnungen der zwölf Aufgabenpaare ließen sich bestätigen.

## 2026-12-25 · H17 · Ausgangsmessung zur Ringbeschriftung

Das [Prüfprogramm](Horizon/Lab/indicator.py) erzeugt aus den Swift-Funktionen des Releases und der Entwicklung mit und ohne Schalter drei getrennte Programme. [Messwerte vor einer Änderung](Horizon/Results/H17-before.json). Zweimal je 10.240 Fälle pro Sprache und Programm, übereinstimmende Ergebnisse und drei bestandene Kontrollen der Auswertung. Bei allen sechs gezielten Paaren je Sprache wechselte der Ring von Grün auf Rot, während der Beschriftungstext gleich blieb. Die 1.280 Fälle im offenen Modus ohne manuelle temporäre Basalrate ließen sich in 32 Fällen anhand der Beschriftung eindeutig einer Farbe zuordnen. Mit beiden exakten Zeitangaben waren es 384. Mit dem bereits vorhandenen Gerätekennzeichen alle 1.280. Das Labor prüft die Zeichenfolge mit dem Release-Katalog und einer festen Uhr. Ausgesprochene Wörter oder die Nutzbarkeit wurden nicht getestet.

Der zusätzliche Vergleich aller bisherigen Gruppen bis H16 mit optimierten Swift-Tests, Browser und Verweisen ist mit 30 bestandenen Gruppen beendet. Nur die Apple-SDK-Prüfung wurde übersprungen. Der separate Prüflauf der unveränderten Pakete hat weiterhin die dokumentierten vier Szenarioabweichungen.

## 2026-12-25 · H17 · Gerätekennzeichen in den zugänglichen Ringtext aufnehmen

[Ergebnisse und Grenzen](Horizon/Results/H17.md). Das Gerätekennzeichen ergänzt bei aktiver Forschungsfassung die deutsche und englische Beschriftung des offenen Rings. Kein zusätzlicher Zugriff, keine neue Benachrichtigung, keine Farbänderung. In beiden Sprachen trennten die Texte alle sechs zuvor gleichen Paare. Nur 832 von 10.240 Beschriftungen pro Sprache erhielten den vorgesehenen Zusatz. Alle 1.280 im Prüfplan ausgewählten Ringzustände waren anhand des Texts eindeutig einer Farbe zuzuordnen. Das ist keine Messung von Verständnis oder Zugang im Alltag.

Die erneute H17-Ausführung, vier Auswertungskontrollen, 50 optimierte Swift-Tests einschließlich Sprachvarianten, 102 H1-Vergleiche je Programm, die Schnellprüfung und Verweise waren erfolgreich. Fünf geänderte App-Dateien lassen sich ohne Schalter bytegenau auf die Referenz zurückführen. Apple-SDK und VoiceOver fehlen. Die Prüfung am Mac und die getrennte Prüfung mit Personen sind dokumentiert. Ein vollständiger Wiederholungslauf einschließlich H17 ist gestartet. Das Webbeispiel folgt.

## 2026-12-25 · Website · Einen Farbwechsel im Text vergleichen

Unter [Barrierefreiheit](docs/index.html#ringtext) lassen sich alle sechs H17-Paare auf Deutsch und Englisch zwischen dem Release und Horizon umschalten. Die Beschriftung jeder Kombination stammt aus der Messdatei. Farben sind ausgeschrieben, der zusätzliche Text ist markiert und die Sprache der zitierten Sätze angegeben. Das [Datenlabor](docs/labor.html#ringvergleich) beschreibt die Alternativen und die Grenzen der Gruppenzählung.

Erneuter Export, Verweisprüfung und jeweils 21 Tests in Chromium 156, WebKit 26.5 und Firefox 153 bestanden, einschließlich aller 24 H17-Auswahlen und automatischer axe-Prüfungen. Zusätzliche Sichtkontrolle bei 375, 1.200 und 1.440 Pixeln Breite. Keine Sprachausgabe simuliert. Die statischen Dateien sind für Pages vorbereitet.

## 2026-12-25 · H18 · Zeitbezug vorab festlegen

Der [Vergleich](Horizon/Research/STATUS_TIME.md) verbindet die 48 Hauptfälle mit den tatsächlichen Funktionen für Ringtext und Titel des Statusblatts. Zu untersuchen sind die Zeit seit dem vorigen Erfolg, die Zeit der im Blatt angezeigten Berechnung und der neuere Start. Die geplanten Abfragen umfassen einen festen Zeitpunkt und acht Zeitverläufe mit und ohne vorige Zeile. Verweise erfolgreich geprüft. Die übrigen Elemente des Bildschirms und tatsächliche Wahrnehmung bleiben gesonderte Fragen.

## 2026-12-25 · H18 · Zeitpunkt und Text der Referenz

[Zeitvergleich](Horizon/Results/H18.md). In acht von acht Fällen mit vorherigem Erfolg und einem neueren Aufruffehler enthielt die Ringbeschriftung nach 60 Sekunden noch „Loop läuft normal“. Ohne vorherigen Erfolg galt dies für keinen von acht. Am Messpunkt im Labor war der Fehler jeweils separat erfasst. Eine Aussage über die gesamte Ansicht, die Benachrichtigung einer Person oder die tatsächliche Abgabe wäre unzulässig.

Die drei Programmausschnitte und die Zeitreihenprüfung lieferten zweimal identische Daten. 5.336 Abfragen pro Fassung und Sprache, dabei blieb für die beiden Fehlerorte in allen 661 Abfragen der Ringtext und Titel gleich. Der H17-Versuch mit erweiterter Laborumgebung war unverändert, vier zusätzliche Auswertungstests und die Verweisprüfung bestanden. Im nächsten Schritt soll die Anzeige die Startzeit nahe beim Ergebnis kennzeichnen. Der bisherige vollständige Lauf enthält H17, H18 wurde separat ausgeführt.

## 2026-12-25 · H18 · Den beobachteten Start ausdrücklich benennen

Die [Zeitanzeige](Trio/Sources/Horizon/Core/HorizonText.swift) bezeichnet eine vorliegende Startzeit unmittelbar als solche. Kein erfundener Zeitpunkt bei fehlender Zeitangabe. Der Hinweis auf frühere Läufe bei Ring und Statustitel steht nun vor den Aufrufantworten. Die kurze und die ausführliche Simulatoransicht enthalten dieselbe Orientierung. Die ursprünglichen Ring- und Titelregeln des geschlossenen Modus bleiben unangetastet.

51 optimierte Swift-Tests, Prüfung aller fünf deaktivierten Originaldateien, Syntax, die 12 gepaarten Aufgaben und 8 Zusatzbeispiele, erneuter H18-Vergleich und Verweise erfolgreich. Deutsche Textausgabe für Fall 48 geprüft. Der native Layouttest ist weiterhin offen. Die Webansicht erhält die gemessenen Zeitverläufe gesondert.

## 2026-12-25 · H18 · Zeitverläufe auf der Website

Die [Demo](docs/index.html#demo) nutzt die gemessenen deutschen Ringtexte und Titel für sechs passende Beispiele. Das [Datenlabor](docs/labor.html#zeitbezug) trennt den Zeitpunkt des letzten Erfolgs, die angezeigte Berechnung und die Rückmeldungen des neueren Versuchs. Die Zeit lässt sich sekundengenau oder direkt zum nächsten Wechsel bewegen. Fehlende frühere Erfolge sind ein eigener Vergleich. Die Fassung ohne JavaScript enthielt bisher eine verkürzte Zuordnung und keinen Hinweis zum unbekannten Warnungsempfang. Beide Texte sind jetzt mit der interaktiven Fassung abgeglichen.

Die 22 Websiteprüfungen einschließlich axe, vergrößerter Schrift und neuer Kontrolle aller acht Reihen zu 661 Zeitpunkten bestanden in Chromium 156, WebKit 26.5 und Firefox 153. Geprüft wurden auch die Darstellung mit und ohne JavaScript, die sechs H18-Zuordnungen und der Sekundensprung 60 → 61 → 90 → 91. Desktop- und Mobilansicht zusätzlich visuell kontrolliert. Export, JS-Syntax und Verweisprüfung erfolgreich. Die Untersuchung berechnet Ansichten bei fester Uhr und misst keine reale Anzeigedauer.

## 2026-12-25 · H19 · Fehleranzeige und Herkunft getrennt untersuchen

Die Quellprüfung nach H18 zeigt zwei weitere Eingänge für den im Statusblatt angezeigten Fehler, darunter eine eigenständige Meldung des Treibers. Der [Versuchsplan](Horizon/Research/ERROR_TIME.md) legt Eingänge, Zeitgrenzen, Gegenargument über den Detailtext und die Entscheidungskriterien fest. Alle neuen Quellenverweise geprüft. Die Überschrift wurde noch nicht verändert. Der durchgängige Linux-Prüflauf bis H18 läuft unabhängig davon.

## 2026-12-25 · H19 · Gemeinsame Überschrift trotz verschiedener Herkunft

[Prüfprogramm](Horizon/Lab/error_time.py) und [Messung vor der Änderung](Horizon/Results/H19-before.json) zweimal mit identischen Ergebnissen ausgeführt. Pro Fassung und Sprache 180 Fehler und zwei Kontrollen. Alle 120 synthetischen Eingänge außerhalb eines fehlgeschlagenen Loops erzeugen dieselbe Überschrift über einen Loopfehler. Bei allen 60 Wertepaaren aus Treibermeldung und manuellem Fehler ist auch der Detailtext identisch. Dagegen unterscheiden sich die automatischen Fehler in allen 60 Paaren von jeder der beiden anderen Quellen am Detailtext. Keine allgemeine Zuordnungsregel daraus ableiten.

Bei 120 der 180 gezielt gewählten Abstände stand eine andere Minute als beim Senden, darunter 15 der 30 Fälle mit einer Sekunde Abstand. Dem Fehler wird die Zeit der Auswertung im Status zugewiesen. Das Labor prüft die Senderstellen und die Umwandlung mit Testtransport, ohne Auslösen der zugrunde liegenden Aktionen oder einer Alarmierung. Als Nächstes eine Überschrift prüfen, die den Fehler benennt und die Zeit auf die Statusübernahme bezieht.

## 2026-12-25 · H19 · Fehlerzeit dem Statusmodell zuordnen

[Ergebnis und Verlust an Eindeutigkeit](Horizon/Results/H19.md). Auf Deutsch und Englisch bezieht die Überschrift im aktiven Forschungsmodus den Zeitpunkt auf die Erfassung des Fehlers im Status. Bei allen 180 Fällen je Sprache bleiben die Detailmeldung und die Uhrzeit gleich. Eine unbelegte Zuordnung zum Loop entfällt bei 120 externen Fällen. Bei 60 tatsächlichen Loopfehlern geht mit derselben Änderung auch eine zutreffende Benennung verloren. Die Erkennbarkeit muss gesondert geprüft werden. Keine Zuordnung zum Aufrufprotokoll, keine Änderung an Alarmerzeugung, Fehlerweiterleitung oder Steuerung.

Die aktualisierte Reihe H19 ergab dreimal dieselben Werte einschließlich der [vorher ermittelten Daten](Horizon/Results/H19-before.json). Vier Gegenprüfungen, 53 optimierte Swift-Tests, Quellvergleich der fünf deaktivierten Dateien, Syntax und Verweisprüfung bestanden. [Prüfplan für Apple-Plattformen](Horizon/IOS.md) und [Verständlichkeitsprüfung](Horizon/Research/HUMAN_FACTORS.md) ergänzt. Ein neuer Gesamtlauf enthält H19. SwiftUI und Combine unter iOS bleiben ungeprüft.

## 2026-12-25 · H19 · Fehlermeldungen im Datenlabor vergleichen

Unter [H19 auf der Website](docs/labor.html#fehlerzeit) lassen sich die zwei Zeilen für einen Kommunikationsfehler aus drei Quellen vergleichen. Zwei künstliche Sendepunkte und sechs Abstände ergeben 36 Einstellungen. Besonders sichtbar wird der Minutenwechsel bei 09:00:59 Uhr und einer Sekunde Abstand. Die Darstellung nennt ausdrücklich auch den Verlust an Information bei tatsächlichen Loopfehlern.

Die 23 Webprüfungen einschließlich der Text- und Zeitkontrolle aller 36 Einstellungen, Schriftvergrößerung und axe bestanden in Chromium 156, WebKit 26.5 und Firefox 153. Zusätzlich große und schmale Ansicht visuell kontrolliert. Export erneut mit der eingecheckten Datenquelle verglichen, JS-Syntax und Verweise geprüft. Die Website ist weiter vollständig lokal und unveröffentlicht.

## 2026-12-25 · Gleiche Ausgangsdaten direkt miteinander vergleichen

Die [Website](Horizon/Site/README.md) verbindet die sechs passenden Demo-Endpunkte mit den konkreten H1-Fällen. Im Bericht lassen sich alle mit demselben Informationsstand vereinbaren Fälle direkt wechseln. Der Fokus bleibt auf dem gewählten Knopf. Direktlinks enthalten ausschließlich vorgegebene Fallnummer und Ansicht. Beispiel für die Mehrdeutigkeit beim ersten oder zweiten Aufruf ist `labor.html?fall=46&sicht=erweitert#fall`.

Beim ersten automatischen Öffnen des Links lasen Chromium und WebKit vor der Initialisierung noch Fall 48 aus. Beim Aufruf mit Fallangabe bleibt die fallbezogene Anzeige nun bis zur Verarbeitung der lokalen Daten ausgeblendet. Den Übergang für beide Seiten mit bewusst angehaltener Datendatei geprüft. Bei fehlender Datendatei wird das gekennzeichnete Standardbeispiel wieder angezeigt. Alle 25 Browserprüfungen einschließlich des gezielten Ladetests, der 144 Kombinationen von Fall und Ansicht, der Tastaturbedienung sowie axe bestanden in Chromium, Firefox und WebKit. Umbruch an schmalen und großen Bildschirmen visuell geprüft. JS-Syntax und die Verweisprüfung bestanden.

## 2026-12-25 · Gesamtprüfung, Referenzfehler und Nachrechnung

Der [Prüfbericht](Horizon/Results/VERIFICATION.md) ordnet die Gesamtläufe dem geprüften Quellstand zu. Gesamtprüfung mit `--release --web --links` und Kurzlauf mit zusätzlichem `--quick` bestanden mit 36 bzw. acht Gruppen, darunter 53 Swift-Tests und die Website mit axe. Nur die Apple-SDK-Prüfung war jeweils mangels Xcode nicht ausführbar. Die originale Paketprüfung aus dem isolierten Release-Archiv gab erneut Exitcode 1 zurück. Dieselben vier Vergleichsabweichungen im Algorithmuspaket, kein zweiter fehlschlagender Test. Keine Änderung der Sollwerte.

Zusätzlich aus einem frischen, auf `dfd2274c1` fixierten Teilarchiv ohne Git-Zugriff 53 Swift- und 25 Chromium-Tests erfolgreich ausgeführt und alle 14 statischen Dateien verglichen. Aus dem tatsächlichen Browserdownload die H1-Zahlen ohne Import von Laborcode nachgerechnet. 64, 80, 96 und 96 richtige Antworten je 96 Fragen. Die acht Fälle mit Unterschied zur erweiterten Ansicht ohne Logzeile sind 21 bis 24 und 45 bis 48. Die Gruppeneinteilung bleibt bei dieser Kontrolle vorgegeben.

Für die Cloud-Einrichtung den Installationsentwurf in der laufenden Linux-Umgebung mehrfach erprobt. Ein erster Versuch mit `swift build --build-tests -c release` scheiterte an der fehlenden Testbarkeit des Moduls. Der korrigierte Entwurf führt stattdessen den optimierten Swift-Pakettest direkt aus. Browserwerkzeuge, statische Seiten und beide internen HTTP-Antworten geprüft. Die Konfiguration wird getrennt vom Quellcode als Entwurf verwaltet. Eine frische Cloud-Instanz, Veröffentlichungen und die in der [Apple-Prüfanleitung](Horizon/IOS.md) beschriebenen nativen Schritte sind damit nicht geprüft.
