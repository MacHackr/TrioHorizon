# Vergleichsplan H1 · vor der Implementierung festgelegt

**Prüffrage.** Welche automatischen Aufrufe erreichten in einem gestarteten Loop die Schnittstelle zum Pumpentreiber und wie kehrten sie zurück? Welche davon kann eine Statusdarstellung eindeutig belegen? Die zweite Frage betrifft die technisch zugängliche Information. Menschliches Verständnis, reale Abgabe und klinische Wirkung sind keine Endpunkte dieses Versuchs.

## 1. Paarweiser Replay

Jeweils derselbe deterministische Testfall durchläuft Quellcode aus `3491b2b12894cabc5701f9b036be00e25c685485` und die Forschungsfassung. Extrahiere zentrale Swift-Funktionen direkt aus Git bzw. dem Checkout. Ersetze Frameworkgrenzen wie Core Data, Uhr, UI-Farben und Pumpe durch dokumentierte Doubles. Lege offen, welche Pfade real und welche modelliert sind. Primäre Wahrheit ist die am Treiberdouble beobachtete geordnete Liste der Aufrufe und Resultate, unabhängig vom Horizon-Protokoll. Prüfe paarweise auch Argumente, Abschluss, Fehler, gespeicherte Kennzeichen und Nebenwirkungen, soweit im Labor beobachtbar.

Zwei Fragen je beendeten Lauf, getrennt für temporäre Basalrate und automatischen Bolus. Mögliche Antworten sind „kein Aufruf“, „Rückkehr ohne Fehler“, „Fehler“ und „ausdrücklich ungewisse Abgabe gemeldet“. Fehlende oder widersprüchliche Beobachtung zählt als Enthaltung. Unfertige Läufe gehören in einen eigenen Test, bei dem ein ausstehender Aufruf niemals als erfolgreich, gescheitert oder ausgeblieben erscheinen darf.

### Primäre Matrix

- Vier Planformen ohne, nur mit Basal-, nur mit Bolus- und mit beiden Aufrufen. Ein Plan umfasst die von der Ausführung ausgewerteten Felder. Bei beiden Schritten kommt die Basalrate zuerst.
- In der geschlossenen Automatik jeden erreichbaren Pfad genau einmal pro Plan. Dazu gehören die normale Rückkehr und an jeder erreichbaren Treibergrenze ein generischer Kommunikationsfehler sowie ausdrücklich ungewisse Abgabe. Nach dem ersten Fehler ist Schluss. Füge bei jedem Plan eine pausierte Pumpe, eine manuelle temporäre Basalrate und einen offenen Modus hinzu.
- Untersuche jeweils einen Start ohne vorigen Erfolg und einen mit einer vorherigen, weiterhin auswählbaren Berechnung. Gleiche Zeitpunkte, feste alte Daten, gleicher Fehlertyp an beiden Fehlerorten. Unterschiedliche hypothetische Ausgänge im Körper vervielfachen keine Testfälle.
- Die Matrix prüft die Ausführungsgrenze. Ein synthetischer Plan ist keine Aussage darüber, wie häufig oder unter welchen physiologischen Bedingungen er entsteht.

### Zusätzliche Untersuchungen, getrennt ausweisen

1. **Realitätsabgleich der Planformen.** Führe die vorhandenen 14 synthetischen Swift-Szenarien der Basis aus und untersuche die darin tatsächlich entstehenden Pläne einschließlich Lauf ohne Auftrag. Abweichungen zu vorhandenen Referenzdateien weder verstecken noch korrigieren.
2. **Grenzen.** Eingeschränkte Modi, nicht vorhandene Datensätze, abgebrochene Berechnung, Speicherfehler, andere Berechnung beim Lesen und beim späteren Markieren, fehlender Treiber, manuelle Sperre, Zeitgrenzen, künftige Uhrzeiten, Wiederanlauf nach Fehler und Neustart. Diese gezielten Tests sind kein repräsentativer Datenmix.
3. **Informationsverlust.** Verzögerung, Lücken, Duplikate, inkonsistente Reihenfolge, verschachtelte oder fremde IDs, abgebrochener Strom und Kapazitätsgrenze. Betrachte alle echten Präfixe, auch unmittelbar vor einem Fehler. Fehlende Enden dürfen nicht durch einen erfolgreichen späteren Lauf „geheilt“ werden.
4. **Negative Kontrolle.** Halte die gesamte App-Beobachtung fest und variiere den hypothetischen physischen Ausgang eines ungewissen Befehls. Eine Darstellung, die daraus einen eindeutigen körperlichen Ausgang oder eine Handlungsanweisung macht, ist gescheitert.
5. **Übersicht.** Prüfe, wie oft eine spätere erfolgreiche Berechnung einen früheren Fehler in einer Momentaufnahme ununterscheidbar macht. Falls der Rückblick gekürzt wird, muss die Grenze sichtbar bleiben. Eine kompaktere Ansicht beweist keine geringere kognitive Belastung.

## 2. Faire Auswertung

A. **Status der Basis.** Betrachte nach Abschluss einen festen Beobachtungszeitpunkt. Gruppiere nach den modellierten Eingangsdaten des Rings und der Statusansicht, einschließlich Modus, manueller Sperre, Gerätehinweis, Loopzeit, Fehler und der auswählbaren Berechnung einschließlich ihres Plans. Behalte auch Informationen, die wegen Rundung oder Zusammenfassung in der Anzeige verloren gehen können. Es geht um eine großzügige Obergrenze unter diesen Annahmen. Die Bedeutung der Farbe wird nicht in eine Therapiebestätigung umgedeutet.

B. **Stärkere Alternative ohne neue Ereignisse.** Gib der Auswertung zusätzlich den aktuellen Plan, Pumpenpause, Ergebnis des Programmlaufs und das gemeinsame Ausführungskennzeichen. Das ist eine analytische Vergleichsbedingung, keine Behauptung über die tatsächliche Oberfläche.

C. **Horizon.** Lies die Aussagen der getesteten Zustandsprojektion für dieselben Fragen. Keine Rückschlüsse aus dem Fallnamen, der Position in der Matrix oder der Testwahrheit. Beschreibe den Preis der zusätzlichen Beobachtung. Prüfe gezielt, ob sich ein Vorteil auch ohne sie erzielen lässt.

Für A und B werden alle Fälle mit demselben Informationsstand zu einer Klasse zusammengefasst. Eine Frage gilt innerhalb der Matrix genau dann als eindeutig, wenn alle Fälle dieser Klasse für diese Frage dieselbe Wahrheit haben. Das ist ein nachträglicher Orakelvergleich. Außerhalb der Matrix kann die Eindeutigkeit geringer sein. Eine uneindeutige Klasse ist ein konkretes Gegenbeispiel. Die Methode beschreibt weder eine reale Erfolgsquote noch die Fähigkeit von Menschen, die Information abzulesen.

**Auszuweisen** sind Zähler und Nenner korrekt bestimmter, falsch bestimmter und unbeantworteter Einzelfragen sowie die Zahl vollständig bestimmter Läufe. Ein Lauf ist nur dann vollständig bestimmt, wenn beide Antworten zutreffen. Zeige außerdem Fallgruppen, in denen die Basis bereits eindeutig ist, und mindestens ein minimales Paar ununterscheidbarer Verläufe. Keine Signifikanztests oder als Alltagswahrscheinlichkeit interpretierbaren Prozentwerte für das deterministische Raster.

## 3. Abbruchkriterien und Grenzen

- Kein neuer oder veränderter Pumpenaufruf, keine veränderte Reihenfolge, kein abgefangener Fehler und kein verändertes bestehendes Alarmsignal im beobachtbaren Vergleich. Bei einer Abweichung die Integration anhalten und untersuchen.
- Kein als erledigt ausgegebener ausstehender Vorgang. Keine Behauptung einer Insulinabgabe. Eine fremde oder fehlende Berechnungs-ID darf nicht als passende Verknüpfung erscheinen.
- Die Forschungsvariante muss bei intakten Spuren im primären Raster mehr Fragen eindeutig beantworten als B, ohne falsche Antworten. Bei identischen Ergebnissen reicht die einfachere Alternative.
- Tests im Swift-Labor ersetzen keine iOS-Integration. Die UI, zeitliche Einflüsse, Energiebedarf, Treiberspezifika und Verständlichkeit bleiben bis zu gesonderten Prüfungen offen.
- Änderungen an diesem Plan nach Sichtung der Ergebnisse werden mit Begründung protokolliert. Das Dokument ist eine vorab versionierte Projektspezifikation, keine externe Studienregistrierung.
