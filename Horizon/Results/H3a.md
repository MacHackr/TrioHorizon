# H3a · Reicht weniger Information?

Explorative Prüfung vom 25. Dezember 2026. [Ablauf](../Lab/alternatives.py) · [Daten](H3a.json) · [Plan](../Research/FOLLOW_UP.md). 129 Ausführungen pro Programm, aufgeteilt auf 48 H1-Fälle, 65 Schritte in fünf Folgen und 16 Gegenproben. Kein Unterschied bei den paarweise verglichenen Merkmalen. Diese Fälle überschneiden sich mit H1 und H2.

## Ein wichtiges Gegenargument

**Für die zwei abgeschlossenen Aufruffragen in diesem Raster ist der vollständige Horizon-Verlauf nicht erforderlich.** A bezeichnet die modellierten Statusdaten und B die erweiterten Daten wie in [H1](H1.md). Eine zusätzliche Information über den Ort des Fehlers genügt bereits für B. Ein nachträglich ergänzter Vergleich mit einem vorhandenen Logaufruf erzielt ebenfalls Gleichstand, sofern er lückenlos und dem richtigen Versuch zugeordnet vorliegt.

| Verfügbare Information | Richtig | Offen | Falsch | Beide Fragen richtig |
| --- | ---: | ---: | ---: | ---: |
| A | 64 | 32 | 0 | 32/48 |
| A + Fehler im Bolusaufruf ja/nein | 88 | 8 | 0 | 40/48 |
| A + bestehender Basal-Logaufruf ja/nein | 72 | 24 | 0 | 36/48 |
| B | 80 | 16 | 0 | 40/48 |
| B + Fehler im Bolusaufruf ja/nein | 96 | 0 | 0 | 48/48 |
| B + bestehender Basal-Logaufruf ja/nein | 96 | 0 | 0 | 48/48 |
| Horizon | 96 | 0 | 0 | 48/48 |

Die Informationsgrenzen werden wie in H1 im gesamten Raster ermittelt. Für B mit einem zusätzlichen Fehlerbit erzielt auch eine explizite [Fallunterscheidung](../Lab/alternatives.py) dieselben 96 Antworten. Sie setzt einen bekannten, tatsächlich verwendeten Plan, ausschließlich die vorgegebenen Fehler und die Reihenfolge Basal vor Bolus voraus. Die Fehlerposition kommt aus der Instrumentierung und wird gegen den Treiber geprüft. Sie ist kein frei verfügbares Feld der vorhandenen Statusansicht.

**Bestehendes Log.** Der Release ruft nach erfolgreicher Basalrückkehr `info(.loop, "Temp basal enacted: …")` auf. Im zweiten Vergleich erfasst ein Spy ausschließlich das Vorhandensein dieses Aufrufs. Die erste Charakterisierung hatte alle Logging-Aufrufe verworfen. Die früheren Aussagen über Gleichheit gelten weiter für die definierten Merkmale von A und B, keinesfalls für alle Daten der App. Die [Logger-Implementierung](../../Trio/Sources/Logger/Core/TrioLogger.swift) enthält eine Sitzungskennung und geordnete Zeitstempel. Ein Logeintrag kennt an dieser Stelle keine Kennung des einzelnen Loops. Speicherung, Verfügbarkeit und Zuordnung der Logdatei wurden nicht ausgeführt.

**Störung dieser Alternative.** Bei den acht Fällen mit positivem Logsignal wurde jeweils genau dieses Signal nachträglich entfernt. Eine auf vollständige Logs ausgelegte Nachschlagetabelle für B behandelt einen fehlenden Eintrag wie einen nicht erfolgten Aufruf. Sie gibt 8 falsche Antworten und enthält sich 8-mal bei 16 Fragen. Vier Bolusfehler erscheinen so fälschlich als Basalfehler, die vier übrigen Kombinationen sind unbekannt. Das ist eine absichtlich verletzte Annahme der Tabelle. Es ist weder ein Fehler der vorhandenen Trio-Anzeige noch eine Messung tatsächlicher Logverluste. Bei unbekannter Vollständigkeit darf die Abwesenheit einer Zeile nicht als Beleg dienen.

## Was verrät der nächste Erfolg?

Fünf Reihen beginnen mit einem Plan für beide Schritte. Vier scheitern an Basal oder Bolus mit jeweils zwei Fehlerarten. Ein Kontrolllauf endet ohne Fehler. Danach folgen pro Reihe zwölf erfolgreiche Durchläufe ohne neuen Auftrag im synthetischen Abstand von fünf Minuten. Das Double übernimmt zwischen zwei Schritten gespeicherte Zeilen, letzten Erfolg und Fehler. Die Originalfunktion `finalizeLoop` setzt den Fehler zurück. Andere App-Zustände, echte Gerätehistorie und Meldungssysteme sind nicht enthalten.

| Zeitpunkt | Verschiedene aktuelle Statusbilder A bei 5 Reihen | Noch zuordenbare frühere Fehler im Journal |
| --- | ---: | ---: |
| Nach 1 weiterem Lauf | 1 | 4/4 |
| Nach 11 weiteren Läufen | 1 | 4/4 |
| Nach 12 weiteren Läufen | 1 | 0/4 |

Bei der zwölften Fortsetzung war der Anfang in allen fünf Reihen verdrängt. Die Begrenzung war in allen fünf Fällen erkennbar. Auch ein Neustart bedeutet fehlende Historie. Aus dem aktuellen Programmzustand folgt keine Klärung des früheren Fehlers. Umgekehrt bedeutet der ältere Eintrag keine erneute Störung. Ob Menschen diese Unterscheidung besser verstehen, bleibt offen.

## Wo das Wissen endet

Bei allen acht H1-Fällen mit ausdrücklich ungewisser Rückmeldung variierten wir ein verborgenes binäres Label am Treiberdouble. Es steht für zwei hypothetische physische Ausgänge. Die Treibermeldung bleibt absichtlich identisch. Alle acht Paare führten nach Entfernen von Laufnummer und fremder Historie zu identischen App-Beobachtungen, alle 16 Verläufe enthielten die Ungewissheit. Das ist ein konstruktiver Nachweis der fehlenden Identifizierbarkeit unter dieser Annahme. Der Test modelliert weder Wahrscheinlichkeit noch Physiologie. Eine Entscheidung zwischen den Ausgängen wäre ohne unabhängige Evidenz unbegründet.
