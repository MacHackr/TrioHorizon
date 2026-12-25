# H3b · Was bleibt bei einer beschädigten Spur?

[Versuchsplan](../Research/FOLLOW_UP.md) · [Swift-Versuch](../Lab/FaultCampaign.swift) · [Zählwerte](H3b.json)

Am 25. Dezember 2026 unter Linux mit Swift 6.2.3 zweimal im optimierten Swift-5-Modus und einmal unoptimiert im Swift-6-Modus ausgeführt. Gleiche Zählwerte. Dieser Versuch setzt direkt beim Beobachter an. Er vergleicht keine App-Versionen. Er untersucht die Robustheit der Anzeigegrundlage, ohne Ausfälle an einer Pumpe zu erzeugen.

## Teilfolgen

Für 20 festgelegte vollständige Abläufe erzeugt das Programm alle Teilfolgen unter Beibehaltung von Reihenfolge und ursprünglichen Positionsnummern. Die letzte Meldung betrifft das Markieren, die vorletzte den Abschluss der Ausführung. Insgesamt ergeben sich 7.672 Folgen, einschließlich der unveränderten und der leeren. Gleiche Präfixe verschiedener Abläufe werden pro Ursprung gezählt.

| Teilfolge | Anzahl | Beobachtung |
| --- | ---: | --- |
| Vollständig | 20 | Alle erwarteten Aufruf- und Ausführungsergebnisse stimmen. |
| Leer | 20 | Ohne empfangene Meldung gibt es keinen Nachweis eines Laufs. |
| Nicht leer, vor Ende der Ausführung abgeschnitten | 111 | Kein unbelegter Ausschluss eines Aufrufs. Eine beobachtete Rückkehr bleibt erkennbar, ein begonnener Aufruf ohne Rückkehr bleibt offen. |
| Nur die letzte Speichermeldung fehlt | 20 | Ergebnis der Ausführung bleibt erhalten, spätere Zuordnung unbekannt. |
| Lücke vor einer noch empfangenen Meldung | 7.501 | Alle enden als unvollständig, beide Aufruffragen bleiben offen. |

## Störungen der Reihenfolge

- 532 einzelne Vertauschungen zweier Positionen und 683 nachträglich widersprüchliche Wiederholungen führten zu unvollständigen Spuren. 683 identische Wiederholungen blieben folgenlos. 151 eingefügte fremde Laufnummern änderten den jeweils geprüften Einzeldatensatz nicht.
- In den 400 geordneten Paaren der 20 Pfade wurde die letzte Speichermeldung an jeder möglichen Stelle des folgenden Laufs zugestellt. Alle 3.420 Überlagerungen blieben korrekt zugeordnet. Bei 2.220 unterbrochenen Läufen mit fehlendem Ausführungsende blieb der ältere Lauf unvollständig, auch bei späterer Nachlieferung. Der neue Lauf war separat lesbar.
- Die Initialisierung eines neuen Journals enthält keinen älteren Verlauf. Kein Prozessabsturz auf iOS wurde simuliert.

## Negatives Ergebnis

In sechs unbeschädigt nummerierten Fehlerverläufen wurde eine generische Fehlermeldung durch eine ausdrücklich ungewisse ersetzt oder umgekehrt. **Keine der sechs inhaltlichen Ersetzungen wurde erkannt.** Das Ergebnis änderte sich. Die Reihenfolge schützt vor strukturellen Lücken, nicht vor einem falschen, aber formal gültigen Signal. Die Anzeige hängt von korrekter Zuordnung am Beobachtungspunkt und der Verlässlichkeit des Treibers ab.

Ein abgerissener Strom sieht bis zu einer weiteren Meldung wie eine Verzögerung aus. Ein nie beobachteter letzter Lauf kann unsichtbar bleiben. Die Tests erfassen keine beliebigen Kombinationen aus Umsortierung und Mutation, keine Laufzeitgarantien und keine echten Unterbrechungen durch iOS. Die Zählwerte sind vom Aufbau der Tests bestimmt und keine Ausfallraten.
