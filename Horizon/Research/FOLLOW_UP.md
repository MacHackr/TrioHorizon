# Folgeversuche nach H1

Stand vor der zweiten Implementierung. Der [erste Vergleich](../Results/H1.md) bleibt unverändert. Die folgenden Untersuchungen sind durch seine Ergebnisse motiviert. Sie sind explorativ und keine unabhängige Bestätigung.

## H2 · Welcher Datensatz wurde nachträglich markiert?

Im Labor tritt eine Abweichung erst nach dem Lesen auf. H1 beantwortet die Frage nach Treiberaufrufen trotzdem richtig. Ein separater Endpunkt soll diese Lücke in der Zuordnung behandeln.

- Vergleiche die bei der Erstellung beobachtete UUID getrennt mit der beim Lesen und der beim späteren Speichern. Ein erfolgreicher Kontextaufruf beweist weder persistente Speicherung über mehrere Kontexte hinweg noch Pumpenwirkung.
- Binde die Nachbeobachtung an den ursprünglichen Lauf, auch wenn ein neuer schon beginnen kann. Kein Nachladen, kein zusätzlicher Schreibvorgang, keine Veränderung der Auswahl. Keine UUID in Verlauf oder Export.
- Spiele alle 102 H1-Fälle erneut ab. Ergänze getrennt Fehler beim späten Abruf, fehlende Zeile, inzwischen fehlende ID, fehlschlagendes Speichern und unveränderten Kontext, jeweils mit und ohne ältere Berechnung. Prüfe in drei Builds, dass die zuvor verglichenen Merkmale gleich bleiben.
- Das Speicherdouble erfasst unabhängig die adressierte Zeile und den Ausgang des Speicherns. Trenne gleiche, andere und fehlende Identität, keine beobachtete Erstellung, fehlende Zeile, Fehler, unveränderten Kontext und ausbleibende Meldung. Die beiden bekannten Fälle `late-row` sind Regressionstests. Bei fehlgeschlagenem Speichern keine Aussage über erfolgreich markierte Zeilen.
- Negativkontrolle zur Eindeutigkeit von UUIDs. Eine zweite Zeile mit kopierter UUID muss als prinzipielle Grenze dieses Vergleichs ausgewiesen werden. Wenn möglich untersuche auch eine Identität der tatsächlich gelesenen und später markierten Core-Data-Objekte, ohne Datenspeicherung oder neue Abfragen.

## H3 · Welche Beobachtung ist nötig und was geht verloren?

1. Prüfe auf der H1-Matrix die einfachere Alternative B plus nur ein Bit „Fehler im Bolusaufruf“. Würde das reichen, wäre der ganze Ereignisverlauf für die beiden primären Fragen allein zu aufwendig. Bewerte das Ergebnis getrennt von laufenden, abgebrochenen und nachträglich markierten Vorgängen.
2. Erzeuge an der Swift-Grenze vollständige Ereignisfolgen und prüfe systematisch Präfixe, Auslassungen, Vertauschungen, Wiederholungen und Widersprüche. Vor Abschluss keine unbelegte Negativaussage. Bei unvollständiger Reihenfolge keine sichere Antwort aus der beschädigten Spur. Auffälligkeiten offen ausweisen. Abschneiden des Endes ist ohne weiteres Signal grundsätzlich nicht von Verzögerung unterscheidbar.
3. Variiere hypothetischen physischen Ausgang bei identischer ungewisser Rückmeldung. Für dieselbe Spur muss die Ausgabe unverändert sein. Kein Schluss auf einen körperlichen Ausgang oder eine Therapieentscheidung.
4. Untersuche Wiederanlauf nach Fehler mit identischer erfolgreicher Fortsetzung. Vergleiche die aktuelle Momentaufnahme mit dem begrenzten Sitzungsspeicher. Unterscheide nachvollziehbar zwischen einer neuen Beobachtung, verlorener Historie und einem wiedererkannten früheren Fehler. Prüfe die erste Verdrängung aus dem Speicher und Neustart.

Ein Fehler in der Zuordnung oder im paarweisen Vergleich erfordert Untersuchung vor einer Weiterverwendung. Auch bestandene Laborprüfungen erlauben keine Aussage über klinische Sicherheit oder Verständlichkeit für Menschen.
