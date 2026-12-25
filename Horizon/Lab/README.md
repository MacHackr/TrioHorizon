# Trio Horizon · Labor

Alle Versuche laufen lokal ohne Netzwerk, Gerät oder Gesundheitsdaten. Benötigt werden Python 3.10+, Swift (hier 6.2.3 auf Linux), Git und das lokale Git-Objekt des Releases. Alle Befehle ab der Repositorywurzel. In der vorbereiteten Cloud zuerst die Werkzeuge aktivieren.

```bash
export PATH="/workspace/.trio/bin:/workspace/.trio/swift-6.2.3/usr/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
```

## Gemeinsamer Prüflauf

Der [Prüfbericht](../Results/VERIFICATION.md) dokumentiert den geprüften Stand und die Grenzen der einzelnen Läufe.

Für den vollständigen Durchlauf werden die Entwicklungshistorie und das festgelegte LoopKit-Submodul benötigt. Der [Einstieg](../verify.py) erkennt das vorbereitete Cloud-Swift selbst, sofern noch kein Swift im Suchpfad ist. Die Einzelskripte weiter unten erwarten `swift` und `swiftc` im Suchpfad.

```bash
python3 Horizon/verify.py --quick
python3 Horizon/verify.py
python3 Horizon/verify.py --release --web --links
```

- `--quick` prüft die Trennung von App und Forschungscode, den Swift-Kern, die Aufgabenzuordnung und den Webexport einschließlich der 48 Vergleichsfälle. Der vollständige Lauf prüft zusätzlich die Release-Szenarien, die Charakterisierung und H1 bis H19. Die Zeitwerte in H7 werden aus den hinterlegten Blöcken nachgerechnet.
- `--release` aktiviert die Optimierung für die Swift-Pakettests. `--web` ergänzt die [Browsertests](../Site/README.md). Die Prüfung für das Apple-SDK ist bei fehlendem Xcode ausdrücklich als übersprungen markiert. Details stehen in `build/horizon/verify/`.
- `--links` prüft die statischen Verweise und Codezitate offline. Dazu werden zusätzlich die fünf in der [Treiberanalyse](../Research/DRIVERS.md) zitierten Pumpen-Submodule benötigt.
- `--reference` startet zusätzlich die **beiden ursprünglichen Testsuiten**. Der [separate Läufer](legacy.py) entpackt hierzu die benötigten Pfade aus dem exakt fixierten Git-Objekt mit `git archive` und `tar` in ein temporäres Verzeichnis unter `build/horizon/`. Er setzt die Testoptionen aus dem [Referenzprotokoll](../../DEVELOPMENT_LOG.md#referenztests-unter-linux), deaktiviert die Aufzeichnung neuer Referenzwerte und stellt unter Linux den lokalen Kompatibilitätsadapter bereit. Ein fehlgeschlagener Test bleibt ein Fehler mit Exitcode 1, auch bei den vier bekannten Abweichungen. Die Zusammenfassung liegt in `build/horizon/reference-status.json`.

Die Programme schreiben keine aktualisierten Messwerte ins Repository, solange man die speziellen Exportbefehle nicht explizit mit `--write` aufruft. Die Prüfungen ersetzen weder die iOS-App noch eine Studie.

## Welche Pläne erzeugt der originale Algorithmus?

```bash
python3 Horizon/Lab/frosty.py
```

Der Probeaufbau liest das SwiftPM-Manifest sowie die ausgewählten Swift-Dateien direkt aus dem [Release-Commit](../../DEVELOPMENT_LOG.md#2026-12-23--ausgangsbasis-festgelegt). Die temporären Quellen und das Testprogramm entstehen unter `build/horizon/`. Die Swift-Pipeline wird in der Zeitzone Europe/Berlin ausgeführt. Nur unter Linux liefert [LinuxFoundation.swift](LinuxFoundation.swift) die nötigen Grafiktypen und String-Initialisierung. Dieser Adapter ist keine Nachbildung der Apple-Lokalisierung.

Für jedes der 14 synthetischen Szenarien zeichnet [PlanProbe.swift](PlanProbe.swift) zwei Wahrheitswerte auf. Eine temporäre Basalrate kommt für den Treiberpfad infrage, wenn Rate und Dauer gesetzt sind. Ein Bolus kommt bei einer positiven Menge infrage. Null als Rate kann ein Auftrag sein. Bei `stale-bg-error` sind beide Merkmale falsch. Die vorgelagerte App-Validierung wird hier nicht ausgeführt. Deshalb darf dieses Szenario nicht als erfolgreicher Loop ohne Auftrag gezählt werden.

Die Prüfroutine vergleicht beide Merkmale pro Szenario mit den eingefrorenen Referenzdateien und mit [plans.json](plans.json). Der Parameter `--write` aktualisiert nur diese Horizon-Datei. Mengen und Glukosewerte werden nicht exportiert. Bei den bekannten vier Abweichungen verändern sich Raten, aber beide Merkmale bleiben gleich. Ein erfolgreicher Durchlauf dieses Skripts besagt also nichts über die vollständige Golden-Parität.

| Planmerkmale | Szenarien |
| --- | ---: |
| Basal und Bolus | 8 |
| Nur Basal | 5 |
| Nur Bolus | 0 |
| Ohne beide Merkmale | 1 |

Das Repertoire des H1-Labors enthält zusätzlich strukturell mögliche Aufrufpfade, die diese kleine Szenarienmenge nicht abdeckt. Planformen sind keine realen Häufigkeiten.

## Charakterisierung der Ausführungsgrenze

```bash
python3 Horizon/Lab/test_frosty.py
```

[extract.py](extract.py) fügt Swift-Funktionskörper aus dem unveränderten Git-Objekt in [Boundary.swift.in](Boundary.swift.in) ein. Es ersetzt `Date()` an diesen Stellen durch eine eingefrorene Uhr. Bei geänderten oder mehrdeutigen Einsprungstellen bricht die Extraktion ab. Der Vergleich untersucht nur diese expliziten Ausschnitte.

| Verwendeter Release-Code | Modellierte Grenze |
| --- | --- |
| `DosingMode.automation`, `Determination`, `LoopStats`, Dezimalumwandlung | Feste Uhr und SwiftDate-Ersatz, nur notwendige Typen. Der Timer für die Ansicht wird relativ zum Ende festgelegt. |
| `loop` vom Anlegen der Statistik bis vor Ende der Hintergrundaufgabe, `executeLoop`, `finalizeLoop` | Bereits zugelassener Durchlauf. Berechnung als synthetischer Plan, Fehler oder Validierungsabbruch. Statistik, Freigabe, Upload-Anforderung, Fehlerrouting und Fortschritt als Spy-Aufrufe. Keine Ausführung von Benachrichtigungen oder Netzwerkcode. |
| `processDetermination`, `attemptToSaveContext`, `setValues`, `reportEnacted` | Einfache Objekte im Speicher, synchroner Zugriff über asynchrone Schnittstellen, modellierte 30-Minuten-Abfrage. Keine Aussage über Core-Data-Scheduling, echte Geräte oder Fehlerwahrscheinlichkeiten. |
| `enactDetermination`, `performBasal`, `performBolus` und beide Continuation-Brücken | Treiber protokolliert die echten Funktionsaufrufe und Eingangsargumente im Test. Er beantwortet jeden mit regulärer Rückkehr, einem generischen Kommunikationsfehler oder ausdrücklich ungewisser Abgabe. Eingesetzte Zahlen sind Testmarken. |
| `LoopView.ringColor` und 30-Sekunden-Toleranz | Farbwerte als Enum. Auswahl des letzten markierten Datensatzes nach Modell des Home-Filters. Statusblatt und VoiceOver werden nicht ausgeführt. Die Auswertung nutzt deren Eingangsgrößen nach Abschluss einschließlich der gespeicherten Planform und des gesamten Fehlercodes. |

[Die Fallmatrix](matrix.py) besteht aus 48 Primärfällen (24 Pfade jeweils mit und ohne vorherigen Erfolg). 40 gezielte Stör- und Randfälle und die 14 Planformen werden getrennt geprüft. Unter den künstlichen Annahmen enden die vorigen erfolgreichen Läufe 240 Sekunden vor dem getesteten Laufende, die primäre Ansicht öffnet 60 Sekunden danach. Dieselbe Eingabe lässt sich anhand von `name` reproduzieren. Die einzelnen Fälle sind gleich gewichtet, Ergebnisse stellen keine Inzidenz dar. Die Tests enthalten auch gezielte, im Modell erzeugte Speicherfehler. Sie sind keine Reproduktion eines iOS-Fehlers.

Das Programm schreibt in kein Benutzerprofil und sendet nichts an Geräte oder Server. Der Testprozess verarbeitet ausschließlich die im Quellcode erzeugten Fälle. Die Extraktion prüft den beobachteten Ablauf an der Treibergrenze und gibt keine Auskunft über Thread-Laufzeiten oder ein mögliches Ausbleiben des Rückrufs auf Hardware.

## Paarweiser Vergleich

```bash
python3 Horizon/Lab/replay.py
```

Der Befehl erzeugt drei unabhängige Swift-Programme mit denselben Laborgrenzen. Er verarbeitet die Referenz, den aktuellen Stand ohne Schalter und den aktuellen Stand mit `-DTRIO_HORIZON`. Der Beobachter und das Journal stammen direkt aus dem App-Verzeichnis. Für die fünf instrumentierten App-Dateien muss der Quelltext bei deaktiviertem Schalter mit der Referenz übereinstimmen. Änderungen müssen für eine neue Untersuchung bewusst bewertet werden.

Die Prüfung vergleicht jeden einzelnen Testfall einschließlich Aufrufreihenfolge und Argumenten, eingegangenen Fehlern, gespeicherten Markierungen, Ringfarbe, ausgewählter Zeile und Spy-Aufrufen an den Grenzen. Die App- und Betriebssystemwirkung hinter diesen Grenzen ist ungetestet. Verglichen wird auch das maschinenlesbare Ergebnis mit [H1.json](../Results/H1.json). `--write` dient der gezielten Aktualisierung dieser Ergebnisdatei. Die Felder `status`, `extended`, `horizon` und `truth` sind Paare in der Reihenfolge Basal, Bolus. `null` in den Antwortpaaren ist eine Enthaltung. `error` ist ein allgemeiner Rückgabefehler, `uncertainDelivery` die explizite Ungewissheit des Treibers.

In der App ist der Aufzeichnungspfad nur im Forschungsbuild aktiv. Der Schalter ist für die iOS-Simulation vorgesehen. Es wird keine Zielkonfiguration im Xcode-Projekt geändert.

## Spätes Speichern

```bash
python3 Horizon/Lab/identity.py
```

[H2](../Results/H2.md) wiederholt die 102 Paarvergleiche und ergänzt sechs Störungen mit und ohne Vorlauf. Das Double prüft, welche Zeile beim ersten und zweiten Zugriff adressiert wurde und ob der Speicheraufruf zurückkehrte. Es bildet weder Transaktionen noch die Core-Data-Persistenz vollständig ab. `creationToRead` und `creationToMark` beziehen sich auf die UUID der neu angelegten Berechnung. `readToMark` vergleicht die beiden abgerufenen Objektkennungen. `notRead` bedeutet hier, dass kein vergleichbares Paar aus Lesen und erfolgreichem Speichern vorliegt. Das Programm vergleicht mit [H2.json](../Results/H2.json). `--write` aktualisiert ausschließlich diesen Laborbericht.

## Informationsumfang und Wiederanlauf

```bash
python3 Horizon/Lab/alternatives.py
```

[H3a](../Results/H3a.md) vergleicht zwei knappere Beobachtungen, Reihen mit identischer Fortsetzung und Paare mit unterschiedlichen, vor der App verborgenen Labels. Der vorhandene Info-Aufruf wird unmittelbar vor Übergabe an den Logger erfasst. Es wird kein reales Log eingelesen. In den Reihen setzt eine neue Fixture den Zeitverlauf fort und übernimmt die modellierten Speicherzeilen, den letzten Fehler und die Zeit des letzten Erfolgs. Ohne `series` bleiben die einzelnen Fälle isoliert. Das Journal hat die reale Kapazitätsgrenze. Das Programm prüft [H3a.json](../Results/H3a.json).

## Fehler im Beobachtungsstrom

```bash
python3 Horizon/Lab/stress.py
```

[H3b](../Results/H3b.md) kompiliert den unveränderten Swift-Kern mit einem eigenen Testprogramm. Dieses enumeriert Teilfolgen sowie ausgewählte Fehlerklassen. Die vorgegebenen Erwartungen zu unerkannten Inhaltsänderungen sind negative Kontrollen. Das Programm vergleicht mit [H3b.json](../Results/H3b.json).

## Separate Meldungen der Pumpensoftware

```bash
python3 Horizon/Lab/signals.py
```

[H4](../Results/H4.md) benötigt zusätzlich das im Release festgelegte LoopKit-Submodul. Das Programm liest dessen Fehlertyp aus dem referenzierten Git-Objekt, kompiliert die beiden [App-Ausschnitte](SignalRelay.swift.in) mit Doubles und startet je Sequenz einen neuen Prozess. Baseline, ausgeschalteter Schalter und Forschungsfassung durchlaufen dieselben 175 Eingaben. Nur die Forschungsfassung erhält vorgegebene synthetische Journalzustände zum Nachweis der Trennung. Verglichen wird mit [H4.json](../Results/H4.json). Die ursprünglichen fünf App-Dateien müssen sich weiterhin ohne Schalter bytegenau rekonstruieren lassen.

## Verbundener Swift-Versuch

```bash
python3 Horizon/Lab/connected.py
```

[H5](../Results/H5.md) kompiliert die 14 Szenarien und die Release-Bibliothek von `frosty.py` gemeinsam mit der jeweiligen Laborgrenze. Das feste Flag `HORIZON_PIPELINE` gehört nur zu diesem Labor. [Pipeline.swift.in](Pipeline.swift.in) ruft die komplette Szenario-Pipeline innerhalb des extrahierten Validierungswegs auf. Der resultierende Swift-Typ wird ohne erneute Kodierung an die App-Ausschnitte übergeben. Vergleich mit [H5.json](../Results/H5.json). Der Versuch sichert ausschließlich die Aufrufergebnisse und die zur Prüfung nötigen Kategorien.

## Verzögerte Treiberantwort und Task-Abbruch

```bash
python3 Horizon/Lab/interruptions.py
```

[H6](../Results/H6.md) fügt mit dem reinen Laborflag `HORIZON_DEFERRED` Haltepunkte in die Doubles ein. [CallbackGate.swift](CallbackGate.swift) hält genau eine Freigabe pro Stopp. Der Vergleich leitet die erreichbaren Aufrufe aus dem sofort antwortenden Release-Durchlauf ab und vergleicht 52 verzögerte Fälle pro Build mit [H6.json](../Results/H6.json). Ein hängen gebliebenes Testprogramm führt nach 120 Sekunden zu einem Fehler. Die Stoppfolge misst keine Latenz.

## Verzögerte Aktualisierung der Ansicht

```bash
python3 Horizon/Lab/pressure.py
```

[H7](../Results/H7.md) benötigt zusätzlich das lokale Git-Objekt `fbd44a2c651400c0c4007f1005a78158c82e5acd` aus der Entwicklungshistorie. Der Test ersetzt in zwei Versionen des Monitors ausschließlich die Einreihung auf der Hauptwarteschlange. Die tatsächlichen Übergabeaufträge werden in einem [steuerbaren Empfänger](Pressure.swift) gezählt und ausgeführt. Zwölf Reihen je Version mit Abgleich gegen [H7.json](../Results/H7.json). `batch: 0` bezeichnet eine einzige Abholung nach der vollständigen Folge.

Die zusätzliche Zeitmessung ist absichtlich vom deterministischen Vergleich getrennt. `python3 Horizon/Lab/timing.py` berechnet die Tabelle aus den hinterlegten Blockdaten neu. `python3 Horizon/Lab/timing.py --measure` startet eine neue Messung und sichert sie in `build/horizon/timing-latest.json`. Eine identische Laufzeit wird nicht erwartet.

## Alarmanforderungen der Automatik

```bash
python3 Horizon/Lab/alerts.py
```

[H8](../Results/H8.md) benötigt das fixierte LoopKit-Submodul wie H4. Der Laborschalter `HORIZON_ALERTS` verknüpft die Ausführung mit der Fehlerverarbeitung und dem [stillen Empfängerdouble](AlertOutput.swift.in). Drei Builds mit je 449 Eingaben. [H8.json](../Results/H8.json) enthält Zähler und die gezielten Fehler- und Zeitvarianten, keine App-Protokolle oder Meldungsinhalte. Kein Alarm wird ausgelöst.

## Aussagekraft vorhandener Diagnosemeldungen

```bash
python3 Horizon/Lab/test_diagnostics.py
python3 Horizon/Lab/diagnostics.py
```

[H9](../Results/H9.md) führt die 48 Hauptfälle und 70 verbundenen Läufe je Programm erneut aus. Das Logger-Double beobachtet ausschließlich die vier Meldungsarten. [H9.json](../Results/H9.json) enthält die dadurch gemessenen Folgen und den Vergleich bei jeder Auswahl. Die Positionsnummer in den Ergebnislisten ist eine Bitmaske ab 0. Die Werte 1, 2, 4 und 8 stehen in der Reihenfolge von `markerOrder` für Basalrückkehr, Bolusrückkehr, Basalfehler und Bolusfehler. `guaranteed` zählt Fragen mit eindeutiger Antwort bei jeder zugelassenen Störung, `complete` die Läufe mit zwei solchen Antworten. `unchanged` beschränkt den Empfang auf die Originalfolge, während die Auswertung weiterhin Störungen für möglich hält. Gruppenkennungen und einbasierte Fallnummern sind jeweils lokal für einen Datensatz und Informationsstand.

## Verlust an der Beobachtungsstelle

```bash
python3 Horizon/Lab/omissions.py
```

[H10](../Results/H10.md) verwendet die archivierten Beobachter `a721139eec8868e6824b45cb316d1b6c0b6ab644` und `7eb820f645f304b120668dec174e2dc4227f5e19` vor und nach der ersten Zweigprüfung. Der Versuch kompiliert für H1 und H5 je eine Referenz, eine deaktivierte und zwei aktive Fassungen. Nur in den temporären aktiven Fassungen gibt es die gezielten Auslassungen. Der [Vorhervergleich](../Results/H10-before.json) bleibt als Negativkontrolle eingefroren und muss vor jeder Auswertung der [damaligen Fassung mit Zweigprüfung](../Results/H10.json) reproduziert werden. Keine Änderung der Referenz mit `--write`.

## H11 · Gegenprobe mit unvollständigen Belegen

```bash
python3 Horizon/Lab/partial.py
```

[H11](../Results/H11.md) unterdrückt im temporären Swift-Programm alle Teilmengen der tatsächlich erreichbaren Eingänge, Rückkehrmeldungen und gesetzten Zweigmerkmale. Die Erfassung in [PartialEvidence.swift](PartialEvidence.swift) sieht erst das, was tatsächlich beim Beobachter eingeht. Die beiden Regeln werden in einem separaten Swift-Prozess berechnet, unabhängig von Testbezeichnung und Störerzeugung. Überprüft werden alle 192 zulässigen Empfangsmuster im weiteren Modell, darunter die 128 im engeren Modell, anhand einer Aufzählung aller vereinbaren Ursprünge in Python. Anschließend wird die Verteilung der Antworten über die beiden Versuchsreihen mit den Angaben des Treiberdoubles verglichen.

Für den verbundenen Teil wird die Szenarioberechnung bei jeder Variante tatsächlich wiederholt. Die zeitliche Obergrenze des Laborprozesses steigt deshalb bei großen verbundenen Testfeldern mit deren Umfang. Sie hat keinen Bezug zu einem Zeitlimit in Trio. Die beiden Regeln sind ausschließlich im Labor enthalten.

## H12 · Zuordnung zum Fehlerrückruf

```bash
python3 Horizon/Lab/failure_site.py
```

Zur Erhaltung des Gegenbeispiels bezieht H11 die alte Beobachtung aus dem Commit `4e437bb8e8ae32f79e571920247b124130a9bc9b`. [H12](../Results/H12.md) verwendet dieselben Auslassungen mit dem damaligen Prototyp `509db83cbc0070f1ceeefd0ad91116f79609c2f5`. Anschließend wird die zusätzliche Information zum Fehlerort unterdrückt oder inhaltlich vertauscht. Die Laborschalter befinden sich ausschließlich in temporären Kopien. Die Vergleichsgruppe besteht aus dem ungestörten Release-Ausschnitt und dem Kontrollbuild pro Grundfall. Die zusätzlichen Varianten stören allein die Beobachtung.

## Trennung von App und Experiment

```bash
python3 Horizon/Lab/test_guards.py
python3 Horizon/Lab/guards.py
```

[Die Prüfung](guards.py) kontrolliert die Abstammung vom Release und vorhandene lokale Referenznamen, den Link des Swift-Pakets sowie Änderungen an den im Release enthaltenen Produkt-, Projekt- und Abhängigkeitspfaden. Nach Entfernen der flachen `TRIO_HORIZON`-Ergänzungen in den fünf geänderten Dateien muss jede betroffene Datei bytegleich zum Git-Objekt sein. Auch Zeilenenden zählen. Verschachtelte Schalter innerhalb eines solchen Blocks unterstützt die Rekonstruktion nicht. Sie ist kein allgemeiner Swift-Präprozessor. [Gegenproben](test_guards.py) prüfen Veränderungen und fehlerhafte Blöcke. Der Test umfasst auch den isolierten [Simulatorschutz](../IOS.md). Er prüft keine lokalen Signier- oder Build-Einstellungen außerhalb der Versionsverwaltung und keine Binärgleichheit.

## H13 · Vom Alarmmanager bis zur Systemplanung

```bash
python3 Horizon/Lab/notifications.py
```

[H13](../Results/H13.md) benötigt das fixierte LoopKit-Submodul. Das Programm führt zunächst die H8-Abschnitte für die drei Varianten aus. Es übergibt die tatsächlichen Anforderungen jeweils einem zweiten Swift-Programm mit den [stillen Ersatzempfängern](NotificationBoundary.swift.in). Die Ergebnisse enthalten die 160 Paare und die 32 Einstellungskontrollen. Die 24 Prüfungen der Loop-Zulassung laufen getrennt. Es wird kein Dienst für Benachrichtigungen oder Audio importiert. Das Labor prüft Aufrufe bis zur Systemgrenze, keine Zustellung.

## H14 · Ein Beleg für den übersprungenen Schritt

```bash
python3 Horizon/Lab/test_negative_evidence.py
python3 Horizon/Lab/negative_evidence.py
```

[H14](../Results/H14.md) führt zuerst dieselben Verlust- und Vertauschungsvarianten wie [H12](../Results/H12.md) auf dem neuen Entwurf aus. Hinzu kommen alle weiteren Auslassungen der jeweiligen Zweigentscheidung und der gesamten Übermittlung sowie gezielte verfälschte Inhalte. Die Klasse der reinen Auslassungen wird für jeden Grundfall auf Vollständigkeit geprüft. Die aktive Fassung enthält für zwei sehr kurze Verzweigungen jeweils auch den negativen Fall. [branch_source.py](branch_source.py) leitet den zulässigen aktiven Quelltext und die unveränderte Variante ohne Schalter direkt aus dem Release ab. Die Prüfung gehört zu `--quick` und wird in H14 wiederholt. Sie ist kein in Xcode eingebauter Build-Schritt.

## H15 · Auswahl und Abschluss vor Vergabe der Ereignisnummer

```bash
python3 Horizon/Lab/terminal.py
```

[H15](../Results/H15.md) prüft zuerst den [vorherigen Stand](../Results/H15-before.json) anhand des archivierten Beobachters `10377ccf25328b4fc1cc4f953fefca9afaa0748f`. Danach werden die gleichen Entnahmen an der Auswahl und der ersten oder letzten Abschlussmeldung mit dem einteiligen Abschluss ausgeführt. Die Entnahmen liegen vor der Erzeugung einer Nummer. Der erste und letzte Teil bezeichnen bei einem einzigen Ereignis dieselbe Stelle. `--before-only` wiederholt nur die ursprünglichen Gegenbeispiele.

## H16 · Ungewissheit in der Nachbearbeitung

```bash
python3 Horizon/Lab/redundancy.py
```

[H16](../Results/H16.md) prüft H15 am aktuellen Beobachter, anschließend beide Nachrichten einzeln und gemeinsam sowie die Ersetzungen aus H3b. Die früheren Ergebnisse H3b und H15 bleiben auf `dec69115a2184d318ce3b453c4d5ee629f4c6888` nachprüfbar. Die erweiterten Wiederholungen und die zusätzlichen Eingriffe liegen in [H16.json](../Results/H16.json). Die Sichtbarkeit beim Empfänger wird an den Ereignissen geprüft. Weder ein Bildschirm noch eine Zeitdauer bis zur Darstellung werden gemessen.

## H17 · Gerätehinweis und zugänglicher Ringtext

```bash
python3 Horizon/Lab/test_indicator.py
python3 Horizon/Lab/indicator.py
```

[H17](../Results/H17.md) entnimmt die Berechnung des Gerätekennzeichens, Ringfarbe und zugänglichen Text der jeweiligen Fassung. [Indicator.swift.in](Indicator.swift.in) stellt die Werte, die Uhr und den begrenzten Adapter für die 16 Katalogschlüssel bereit. Das Programm verwendet eine feste Sprachregion, Swift Foundation und den Release-Katalog. Die Sprachumgebung der tatsächlichen SwiftUI-Ansicht wird durch die vorgegebene Region ersetzt. Eine SwiftUI-Hierarchie wird nicht aufgebaut. Die Versuchsreihen in Deutsch und Englisch werden gegen die Ausgangsmessung und die Ausgabe des aktiven Prototyps geprüft. Ein Lauf mit `--write` aktualisiert nur die Ausgabe der aktiven Fassung.

## H18 · Letzter Erfolg, ausgewählte Berechnung und neuerer Versuch

```bash
python3 Horizon/Lab/test_status_time.py
python3 Horizon/Lab/status_time.py
```

[H18](../Results/H18.md) führt zuerst alle drei Programme aus H1 mit der Hauptmatrix aus und prüft das Ergebnis gegen H1. [Indicator.swift.in](Indicator.swift.in) erhält anschließend die Zeit seit dem letzten Erfolg und die Zeit der markierten Berechnung getrennt. Das Labor entnimmt auch die Entscheidungsfunktionen des Statusblatts der jeweiligen Swift-Quelle. Vier weitere Funktionen bzw. Eingaben betreffen Zeitformat, Titel, Titelauswahl und Farbe im Blatt. Geprüft wird die jeweils neu geöffnete Ansicht ohne zuvor gespeicherte Auswahl. Die Zeitrechnung verwendet `Europe/Berlin`. Der Kontrollvergleich braucht die Zeitzonendaten für Python. Das ist keine Messung der tatsächlichen SwiftUI-Aktualisierung.

## H19 · Herkunft und Uhrzeit der roten Fehlermeldung

```bash
python3 Horizon/Lab/test_error_time.py
python3 Horizon/Lab/error_time.py
```

[H19](../Results/H19.md) prüft in [StatusError.swift.in](StatusError.swift.in) die Swift-Anweisungen zum Weiterreichen eines bereits vorliegenden Fehlers. Pro Fall wird nur der untersuchte Weg eingespeist. Aus dem Release stammen die Sendeanweisungen, die Umwandlung der separaten Meldung, die Fehlerhüllen, die Umwandlung im Home-Modell und die beiden Textzeilen im Statusblatt. Die alternativen Programme verwenden dieselben Ausschnitte des Entwicklungsstands mit inaktivem bzw. aktivem Schalter. Das Skript bezieht den Fehlertyp und vier Meldungen aus LoopKit. Es überprüft die Messungen vor der Änderung auch beim erneuten Schreiben der neuen Ergebnisse.

Die Übertragung, die künstliche Uhr und die Visualisierung der zwei Textzeilen sind Testdoubles. Keine Aufrufe an einen Treiber und keine Durchführung des manuellen Vorgangs. Keine Alarmausgabe. Systemgenerierte Texte werden im selben Lauf auf Gleichheit geprüft. Die dauerhafte Ergebnisdatei enthält für die Darstellung nur das Beispiel mit dem explizit übersetzten Kommunikationsfehler. Ein echtes SwiftUI- und Combine-Verhalten ist damit nicht überprüft.
