# Den Forschungsprototyp im iOS-Simulator prüfen

**Nur für isolierte Forschung mit synthetischen Daten.** Kein Einsatz zur Therapie. Keine echte Pumpe, kein CGM, keine persönlichen Konten oder Server. Das Protokoll beobachtet die Ausführung. Die übrigen Funktionen von Trio bleiben im Simulator vorhanden. Der Schalter deaktiviert weder andere Dienste noch Netzwerkverbindungen der App.

Im regulären Build bleibt `TRIO_HORIZON` undefiniert. Mit Schalter bricht [HorizonMonitor.swift](../Trio/Sources/Horizon/HorizonMonitor.swift) einen iOS-Build außerhalb des Simulators mit `#error` ab. Projektdatei, Scheme und Signierung bleiben unverändert. Die synchronisierten Xcode-Gruppen unter `Trio` und `TrioTests` nehmen die neuen Swift-Dateien auf.

## 1. Ansicht separat prüfen

Voraussetzungen sind ein Mac, ein passendes Xcode mit iOS-Simulator-SDK und der Checkout auf `custom/development`. Die erste Prüfung braucht weder Signierung noch das Starten der Trio-App.

```bash
Horizon/Lab/check_ios.sh
```

Der Befehl überprüft die Typen von SwiftUI-Panel und Kern sowie den isolierten Betrachter. Exitcode 77 kennzeichnet ein fehlendes Apple-SDK. Er ersetzt keinen App-Build.

### Isolierter Betrachter für zwölf Aufgaben und acht Zusatzbeispiele

Ein Einstieg ohne Trio-Projekt, Account oder Treiber ist mit dem [eigenständigen SwiftUI-Betrachter](Simulator/Viewer.swift) vorbereitet. Er lädt nur die [festen Beispiele](Simulator/Samples.swift). Der Build schließt den Beobachter an den App-Schnittstellen, die Algorithmusbibliothek, Geräte, Hintergrunddienste und den eigentlichen App-Einstieg aus. Er benutzt eine eigene Paketkennung und eine lokale Ad-hoc-Signatur. Das [Skript](Simulator/build.sh) installiert und startet nichts.

Im Repository-Stamm mit eingerichtetem Xcode und einem **separaten iOS-Simulator ab 17.6** ausführen. `SIMULATOR_ID` bezeichnet die UUID des bereits gestarteten Testsimulators.

```bash
python3 Horizon/Simulator/check.py
Horizon/Simulator/build.sh --check
xcrun simctl list devices booted
APP="$(Horizon/Simulator/build.sh)" &&
  xcrun simctl install "${SIMULATOR_ID:?Simulator-ID fehlt}" "$APP" &&
  xcrun simctl launch "$SIMULATOR_ID" org.triohorizon.research.viewer
```

In „Horizon Lab“ einen H1-Fall wählen. Der Schalter „Kurzansicht“ wechselt zwischen K und dem aufgeklappten Panel H. Vergleichen lassen sich dieselben zwei Antworten, der Zeitstempel, die Aussagegrenze zur Abgabe und der Zusatzhinweis bei allgemeinem Aufruffehler. Die Detailansicht enthält außerdem die Zuordnung und den Kontext. Bei einem Fallwechsel wird der Zustand der aufklappbaren Details verworfen. Die acht Zusatzbeispiele zeigen nur H. Die Begriffe gelten für simulierte Abläufe. Der Text des übernommenen Panels verweist teils auf den Kontext der vollständigen Trio-App, die hier nicht geladen ist.

Aufgabe 48, die ausstehende Antwort, die Lücke, die separate Meldung und die beiden Rückblicke vergleichen. Beim elften Folgelauf muss die frühere Ungewissheit noch erkennbar sein. Beim zwölften verbleibt ein Hinweis auf den gekürzten Verlauf. Im Zeitbeispiel sind die beiden Einträge am 25. Oktober 2026 in Berlin mit verschiedenen GMT-Abständen gekennzeichnet. Die Anzeigezeitzone ist hier für die Vergleichbarkeit fest eingestellt. Der Sprachwechsel erfolgt über die Simulator-Einstellungen.

Das Fallmenü zeigt jeweils ein [Paar von H1-Nummern](Study/README.md), etwa 24 und 48. Die Vorgeschichte der Datenbank ist unterschiedlich. Die angezeigten Antworten von K und H sind in beiden Fällen dieselben. Für die spätere Referenzansicht R wäre der konkrete H1-Fall einschließlich seiner Vorgeschichte zu verwenden. Das Auswahlmenü ist nur für die technische Prüfung vorgesehen.

Die [Vorprüfung](Simulator/check.py) untersucht Eingabedateien, Manifest und die isolierten Kompilierbedingungen und prüft zusätzlich die Ergebnisse des portablen Kerns. Sie läuft auch unter Linux mit Swift im Suchpfad. `--show 48` gibt den Text eines einzelnen Falls aus. Das ist keine Prüfung der dargestellten Pixel. Das echte Referenzblatt R, die unabhängige Prüfung der Texte und die [Untersuchung mit Menschen](Research/HUMAN_FACTORS.md) sind nicht enthalten. Es gibt keine Erfassung von Antworten und keine Zuweisung zu Versuchsgruppen.

**Noch nicht auf einem Mac ausgeführt.** Vor einem Einsatz der Beispiele den Build, das Laden eines frischen Simulatorfensters, die Sprachauswahl und sämtliche Layouts kontrollieren.

## 2. App und Layouttest

Für die gesamte App werden die auf die Release-Stände festgelegten Submodule, Swift-Pakete und die lokale Xcode-Konfiguration von Trio benötigt. Die Projektdateien können beim Build erzeugte Metadaten ändern. Vor und nach der Prüfung den Arbeitsbaum kontrollieren. Die folgenden Befehle verwenden das vorhandene Testschema. `CI=true` überspringt laut Buildskripten die automatische Neuformatierung und den Upload von Debugsymbolen.

```bash
git status --short --branch
git submodule status --recursive
xcodebuild -workspace Trio.xcworkspace -scheme 'Trio Tests' -showdestinations
```

Für `SIMULATOR_ID` die ID eines auf diesem Mac installierten iPhone-Simulators ab iOS 17.6 einsetzen.

```bash
CI=true TZ=Europe/Berlin xcodebuild test \
  -workspace Trio.xcworkspace -scheme 'Trio Tests' \
  -destination "platform=iOS Simulator,id=${SIMULATOR_ID:?Simulator-ID fehlt}" \
  -only-testing:TrioTests/HorizonPanelTests \
  -only-testing:TrioTests/LoopIndicatorTests \
  SWIFT_ACTIVE_COMPILATION_CONDITIONS='$(inherited) TRIO_HORIZON'
git status --short
```

Im Testbericht ausdrücklich auf beide Sprachfälle von [HorizonPanelTests](../TrioTests/HorizonPanelTests.swift) achten. Ein Build mit null ausgewählten Tests ist kein Testnachweis. Die Größenprüfung bei 320 Punkten Breite erkennt einige Layoutprobleme. Sie überprüft keine tatsächliche Lesbarkeit und keine Bedienung mit VoiceOver.

## 3. Manuelle Prüfung

In einer isolierten Simulator-Konfiguration mit dem Schalter in den aktiven Swift-Kompilierungsbedingungen des Trio-Targets auf den Loop-Ring tippen. Im Statusblatt findet sich unter einer eventuell vorhandenen Fehlermeldung **Loop-Protokoll**. Die Ansicht ist zunächst geschlossen. Sie behandelt die zwei automatischen Treiberaufrufe. Der restliche Trio-Status kann ältere Berechnungen zeigen. Das Öffnen löst weder einen erneuten Versuch noch eine Bestätigung aus.

- Leerer Start, ein wartender Aufruf, Abbruch, spätere erfolgreiche Berechnung und Verdrängung nach zwölf weiteren Läufen. Niemals einen tatsächlichen Fluss aus einer technischen Antwort ableiten.
- Bildschirmleser auf Deutsch und Englisch, größte Schriftgröße, heller und dunkler Modus, schmales Display und Querformat. Prüfen, ob Titel, Laufnummer, Startzeit, Schritt und Antwort zusammen verständlich sind. Fokus beim Aufklappen und bei einem neuen Lauf prüfen.
- Frühere Ungewissheit zeitlich von der letzten Meldung trennen. Gruppierung an- und ausschalten, Einzelheiten und Zeitpunkt jedes Eintrags müssen erreichbar bleiben.
- Laufbeginn und gesonderte Meldungen folgen der aktuellen Zeitzone der Ansicht. Bei der Zeitumstellung die zwei Ortszeiten mit gleichem Stundenwert anhand des GMT-Abstands unterscheiden. Nach einem Wechsel der Geräteeinstellung wird die Historie in der jetzt gewählten Zeitzone dargestellt. Der ursprüngliche Aufenthaltsort wird nicht gespeichert.
- Die ursprünglichen Fehlerdetails, Hilfe, Rohdaten und Schließen bleiben verfügbar. Auf keinem Bildschirm eine zusätzliche Therapieaktion oder ein neues Alarmsignal.
- Die [Fehlerüberschrift](Results/H19.md) in der Trio-Ansicht mit und ohne Schalter, mit Deutsch, Englisch und mindestens einer weiteren Sprache prüfen. Dieselben Fehlerdetails und Zeitanzeigen, bei leerem Feld kein Fehlerblock. Ohne Schalter und bei anderen Sprachen bleibt die bisherige Überschrift. Umbruch, Farbkontrast und Sprachausgabe der zwei Zeilen prüfen. Ein gesondertes Ereignis und ein Fehler innerhalb des Loops können denselben Zeitpunkt haben. Die zusätzliche Überschrift gehört weder zum isolierten Betrachter noch zum Aufrufprotokoll.
- Bei aktivem und inaktivem Schalter den Simulator gegeneinander testen. Latenz am Treiber, CPU, Spitzen des Speicherbedarfs, Szenenwechsel und Verhalten bei blockiertem Hauptthread gesondert untersuchen.

**Prüfstatus dieser Arbeit.** Unter Linux wurde die Swift-Syntax auch für das Simulatorziel geprüft. Der portable Kern und ausgewählte App-Funktionen mit Testdoubles laufen dort. [guards.py](Lab/guards.py) prüft isoliert die ersten bedingten Kompilierungsanweisungen des Monitors mit dem Swift-Frontend ohne Standardbibliothek und SDK. Mit gesetztem Schalter erzeugte das iOS-Geräteziel den erwarteten Compilerfehler. Beide Simulatorziele für Intel und Apple Silicon akzeptierten die Direktiven. Bei ausgeschaltetem Schalter akzeptierten alle drei Ziele die isolierte Prüfung. Typprüfung mit dem Apple-SDK, Xcode-Build, native Layouttests, VoiceOver und tatsächliches Zeitverhalten stehen aus.

### Zusätzliche Prüfung des Rings in der vollständigen Simulator-App

[H17](Results/H17.md) prüft unter Linux die erzeugte Zeichenfolge. Der isolierte Betrachter enthält den Ring nicht. In einem geeigneten Simulatoraufbau mit synthetischen Zuständen die sechs Paare aus dem [Prüfplan](Research/ACCESSIBLE_STATUS.md) mit und ohne Schalter aufrufen. Apple-Werkzeuge zur Inspektion der Barrierefreiheit verwenden. Die vom System bereitgestellte Beschriftung, Tastenrolle, Bedienhinweis und Aktivierbarkeit getrennt prüfen. Das Öffnen des Statusblatts darf sich nicht ändern.

Deutsch und Englisch getrennt prüfen, jeweils auch mit abweichender Region, pausierter Bedienung, laufender Berechnung und manueller temporärer Basalrate. Mit einer weiteren App-Sprache auf einen unbeabsichtigten Sprachwechsel achten. Die App-Sprache und die SwiftUI-Umgebung können voneinander abweichen. Bei unterschiedlichen Sprachen, fehlender Status- oder Zeitangabe, doppelter Ansage oder verlorener Fokusposition den Befund vor einer Nutzungsuntersuchung klären. Der Simulator und die Inspektion der Beschriftung ersetzen keinen Hörtest mit VoiceOver. Den Geräteschutz dafür nicht entfernen.
