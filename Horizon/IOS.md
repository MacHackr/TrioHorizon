# Den Forschungsprototyp im iOS-Simulator prüfen

**Nur für isolierte Forschung mit synthetischen Daten.** Kein Einsatz zur Therapie. Keine echte Pumpe, kein CGM, keine persönlichen Konten oder Server. Das Protokoll beobachtet die Ausführung. Die übrigen Funktionen von Trio bleiben im Simulator vorhanden. Der Schalter deaktiviert weder andere Dienste noch Netzwerkverbindungen der App.

Im regulären Build bleibt `TRIO_HORIZON` undefiniert. Mit Schalter bricht [HorizonMonitor.swift](../Trio/Sources/Horizon/HorizonMonitor.swift) einen iOS-Build außerhalb des Simulators mit `#error` ab. Projektdatei, Scheme und Signierung bleiben unverändert. Die synchronisierten Xcode-Gruppen unter `Trio` und `TrioTests` nehmen die neuen Swift-Dateien auf.

## 1. Ansicht separat prüfen

Voraussetzungen sind ein Mac, ein passendes Xcode mit iOS-Simulator-SDK und der Checkout auf `custom/development`. Die erste Prüfung braucht weder Signierung noch das Starten der Trio-App.

```bash
Horizon/Lab/check_ios.sh
```

Der Befehl überprüft die Typen von SwiftUI-Panel und Kern. Exitcode 77 kennzeichnet ein fehlendes Apple-SDK. Er ersetzt keinen App-Build.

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
- Ursprüngliche Fehlermeldungen, Hilfe, Rohdaten und Schließen bleiben verfügbar. Auf keinem Bildschirm eine zusätzliche Therapieaktion oder ein neues Alarmsignal.
- Bei aktivem und inaktivem Schalter den Simulator gegeneinander testen. Latenz am Treiber, CPU, Spitzen des Speicherbedarfs, Szenenwechsel und Verhalten bei blockiertem Hauptthread gesondert untersuchen.

**Prüfstatus dieser Arbeit.** Unter Linux wurde die Swift-Syntax auch für das Simulatorziel geprüft. Der portable Kern und ausgewählte App-Funktionen mit Testdoubles laufen dort. [guards.py](Lab/guards.py) prüft isoliert die ersten bedingten Kompilierungsanweisungen des Monitors mit dem Swift-Frontend ohne Standardbibliothek und SDK. Mit gesetztem Schalter erzeugte das iOS-Geräteziel den erwarteten Compilerfehler. Beide Simulatorziele für Intel und Apple Silicon akzeptierten die Direktiven. Bei ausgeschaltetem Schalter akzeptierten alle drei Ziele die isolierte Prüfung. Typprüfung mit dem Apple-SDK, Xcode-Build, native Layouttests, VoiceOver und tatsächliches Zeitverhalten stehen aus.
