# Entscheidungen für Trio Horizon

## 01 · Forschungsrichtung

Stand vor der Implementierung. Die [Quellcodeanalyse](BASELINE.md) liefert unterscheidbare technische Fragestellungen. Die [Literatur](EVIDENCE.md) liefert Gründe, sie zu untersuchen. Für keines der Konzepte ist eine Entlastung durch unsere konkrete Umsetzung nachgewiesen.

### Auswahl

Die Einschätzungen beziehen sich auf das jetzige Projekt. „Sicherheit“ meint die Möglichkeit, Schaden und irreführende Aussagen im Experiment zu begrenzen. „Nachweis“ meint die Prüfbarkeit der unmittelbaren technischen Wirkung. Die ordinalen Einschätzungen sind begründete Designurteile. Es gibt keine erfundene Gesamtnote.

| Kandidat | Nutzenpotenzial | Plausibilität | Neuheit | Sicherheit | Machbarkeit | Perspektive | Nachweis |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Automatische, situationsabhängige Anpassung der Dosis | hoch | mittel | mittel | gering | gering | hoch | gering |
| Personalisierte Vorhersageintervalle aus historischen Abweichungen | hoch | mittel | mittel | mittel | mittel | hoch | mittel |
| Zusammenlegen und Zurückhalten ähnlicher Alarme | hoch | mittel | gering | gering | mittel | mittel | gering |
| Freie Textzusammenfassung des Algorithmus durch ein Sprachmodell | mittel | gering | gering | gering | hoch | mittel | gering |
| Erneute Auswertung des vorhandenen Erfolgskennzeichens zusammen mit Zeit und Plan | mittel | hoch | gering | mittel | hoch | mittel | hoch |
| Getrenntes, kausal zugeordnetes Protokoll automatischer Aufrufe mit erkennbaren Wissensgrenzen | hoch | hoch | mittel bis hoch | hoch bei Isolation | hoch | hoch | hoch |

**Auswahl.** Ein Mensch soll nach einer Unterbrechung nachvollziehen können, wie weit die Automatik kam, welcher Schritt unklar blieb und ob ein späterer Lauf etwas darüber aussagt. Die Innovation ist die Verbindung aus einem direkten Beleg pro Schritt, bewusster Enthaltung und einer auch nach mehreren Durchläufen nachvollziehbaren Kurzansicht. Die Einzeltechniken sind aus anderen Gebieten bekannt. Es wird keine weltweite Erstentwicklung behauptet.

**Bewusst zurückgestellt.** Für eine veränderte Dosisregel fehlen hier validierte physiologische Modelle, Hardwareprüfung und klinische Bewertung. Eine Prognose lernt in einem geregelten System auch die Reaktion auf die Prognose mit. Ohne repräsentative, zeitlich getrennte Verläufe und Prüfung von Datenlücken wäre eine Prozentangabe zur Sicherheit irreführend. Alarmunterdrückung könnte Dringliches verstecken. Ein Sprachmodell kann fehlende Beobachtungen nicht ergänzen und macht aus technischen Lücken leicht scheinbar plausible Erklärungen. Die einfache Kombination vorhandener Felder bleibt als ernsthafte Vergleichsbedingung erhalten.

## 02 · Was das Protokoll zeigen darf

- Geltungsbereich ist ein gestarteter regulärer Loop der aktuellen App-Sitzung. Ein manuell angeforderter Loop gehört dazu. Ein separater manueller Bolus, eine Simulation oder ein abgewiesener Start gehören nicht dazu.
- Ein eindeutiger Lauf verbindet die Beobachtungen. Die zugehörige Berechnung wird anhand ihrer tatsächlichen Datensatz-ID geprüft. Zeitnähe dient nicht als Ersatz. Algorithmuswerte, Insulinmengen, persönliche Kennungen und unstrukturierte Fehlertexte müssen nicht in die Spur.
- Jeder der beiden automatischen Aufrufe hat ein eigenes Ergebnis. Vor einem abgeschlossenen Versuch gibt es keinen sicheren Schluss „nicht aufgerufen“. Der Beginn ist keine Bestätigung. Nach einem Fehler bleibt die tatsächliche Abgabe offen. Ein regulärer Treiberrückruf ist ebenfalls kein Beleg dafür, dass Insulin im Körper angekommen ist.
- Bei widersprüchlichen, unvollständigen oder unplausibel geordneten Beobachtungen sinkt die Aussagekraft. Ein späterer Erfolg überschreibt keinen älteren unklaren Ausgang. Umgekehrt darf ein historischer Hinweis nicht so aussehen, als läge jetzt eine neue Störung vor.
- Die Oberfläche wird auf Wunsch in der Loop-Statusansicht geöffnet, mit kurzer Zusammenfassung und Details. Keine zusätzliche Warnung, Therapieempfehlung, Bestätigungsschaltfläche, Kopie an Dritte oder Änderung des Alarm- und Steuerpfads. Die Forschungserweiterung bleibt in regulären Builds ausgeschaltet. Selbst in Forschungsbuilds ist sie nur für isolierte Versuche mit synthetischen Daten vorgesehen.
- Der Arbeitsspeicher wird begrenzt. Ein Neustart bedeutet fehlende Beobachtung. Die Anzeige nennt ihre Grenzen. Das ist eine bewusste Abwägung zwischen Rückblick, Datenschutz und dem Risiko, alte Ereignisse als aktuell zu lesen.

## 03 · Maßstab

Ein Verfahren, das immer „unbekannt“ sagt, kann leicht wenige falsche Behauptungen erzeugen. Deshalb werden sowohl unbelegte Aussagen als auch beantwortbare Fragen gemessen. Der Vergleich muss auch den ungestörten Fall enthalten, in dem das Bestehende ausreicht. Aus technischer Zuordnung darf weder ein Gewinn an Lebensqualität noch eine Senkung medizinischer Risiken abgeleitet werden. Für diese Fragen sind eigene Studien nötig.

## 04 · Zuordnung nach Freigabe des Loops

Der erste Beobachter verglich die berechnete und die zur Ausführung gelesene UUID. In H1 blieb ein Wechsel beim nachträglichen Markieren unsichtbar. Nun begleitet ein zweiter, separat gebundener Task-Kontext den Aufruf von `finalizeLoop`. Er bleibt dem ursprünglichen Lauf zugeordnet, auch wenn dessen Sperre bereits frei ist. Ein Rückgriff auf „letzter Lauf“ würde genau das untersuchte Problem wiederholen.

Bis zur Rückkehr bleiben die neue UUID und gegebenenfalls die unveränderliche Lese-Objektkennung kurz lokal im Beobachter. An der Grenze zu Core Data wird der Beobachter vor dem Wechsel in den Kontext erfasst. Kein zusätzlicher Abruf, kein Halten eines verwalteten Objekts, kein Warten auf die Ansicht. Der Vergleich der Objektkennungen ergänzt die UUID-Prüfung bei kopierter UUID. Nach der Rückkehr werden beide Kennungen freigegeben. Die Zeit der Ausführung und der Speicherbedarf auf iOS sind noch nicht vermessen. Die Grenzen beschreibt [H2](../Results/H2.md).

## 05 · Warum nach dem Gleichstand weiterforschen?

Für ausschließlich abgeschlossene Aufruffragen mit einem sicher bekannten Plan ist der kompaktere Ansatz aus [H3a](../Results/H3a.md) ausreichend. Die bestehende Logzeile verdient als Diagnosequelle Beachtung. Eine produktive Funktion allein für diesen Endpunkt rechtfertigt den zusätzlichen Beobachter nicht. Der Forschungsprototyp bleibt für die weitergehenden Fragen interessant. Er kann bereits während des Wartens die offene Rückkehr darstellen, nachträglich zwei Speicherzugriffe vergleichen und eine begrenzte Historie ohne Auslesen umfassender Diagnoseprotokolle anbieten. Diese Fähigkeiten werden separat überprüft. Eine künftige Vergleichsstudie soll die vereinfachte Alternative ausdrücklich enthalten.
