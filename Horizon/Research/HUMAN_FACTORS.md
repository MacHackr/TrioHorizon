# Verstehen Menschen das Loop-Protokoll besser?

**Entwurf für eine spätere formative Untersuchung. Stand 25. Dezember 2026.** Es gibt keine Teilnehmenden, erhobenen Antworten, Ethikfreigabe oder vorregistrierte Studie. Die Web-Demo speichert keine Antworten und ist kein Rekrutierungsinstrument.

## Die Entscheidung

Wäre eine knappe Meldung ebenso verständlich und weniger aufwendig, sollte sie den Vorzug erhalten. Der [Gleichstand im Softwareversuch](../Results/H3a.md) macht diese Alternative besonders wichtig. Für eine ausführlichere Ansicht spricht eventuell, dass jemand nach einer Unterbrechung einen älteren offenen Vorgang besser von einem neuen unterscheiden kann. Sie könnte auch mehr Nachsehen, Grübeln oder falsche Sicherheit auslösen.

**Primäre offene Frage.** Können Menschen nach einer Unterbrechung die beiden Aufrufantworten im gezeigten Versuch korrekt wiedergeben und die Grenze der Aussage über die körperliche Abgabe benennen? Der Hauptvergleich betrifft zwei Darstellungen mit gleicher Information. Das vorhandene Trio soll zusätzlich zeigen, was sich gegenüber der bisherigen Nutzung ändert.

## Vor einer Untersuchung

1. Mit Menschen mit Typ-1-Diabetes gemeinsam die relevanten Unterbrechungen, die Begriffe und die Bedeutung einer akzeptablen Verbesserung klären. Insbesondere verstehen lassen, was „Treiber“, „Rückkehr“, „ungewiss“ und „früher“ in eigenen Worten bedeuten. Lese-, Hör- und Sehbedürfnisse berücksichtigen. Keine Rekrutierung allein unter erfahrenen Entwicklerinnen und Entwicklern.
2. Für den ersten Entwurf volljährige Personen mit unterschiedlichen Erfahrungen mit Automatisierung, einschließlich Menschen mit Assistenztechnik, vorsehen. Für Angehörige, Kinder und Jugendliche eigene Aufgaben und Einwilligungsverfahren entwerfen. Die Ergebnisse einer Gruppe nicht unbesehen auf andere übertragen.
3. Zuständige Ethik-, Datenschutz- und Sicherheitsfragen vor Kontakt mit Menschen klären. Zugängliche Einwilligung, Vertraulichkeit, Vergütung, freiwillige Pausen, jederzeitigen Abbruch und ein Vorgehen bei Belastung festlegen. Geräte und private Therapie bleiben außerhalb des Versuchs. Keine eigenen Glukoseverläufe, Kennungen, Pumpen oder Therapievorschläge.
4. Eine isolierte Testumgebung mit ausschließlich synthetischen Beispielen herstellen. Gleiche Sprachen, Ausgangsbildschirme, Schriftgrößen, Anzeigezeiten und Eingabemöglichkeiten über Bedingungen hinweg sichern. Echte Simulatoraufnahmen der Referenz mit beobachteten Zuständen abgleichen. Von zwei unabhängig prüfenden Personen bestätigen lassen, welche Fakten in jeder Ansicht tatsächlich sichtbar sind. Dies fehlt aktuell. Die Website ist keine originalgetreue Kopie der App.
5. Die Darstellungen, die Auswertungsregeln, wichtige Mindestunterschiede und die Kriterien zum Abbruch vor dem ersten Vergleich einfrieren. Für eine spätere bestätigende Studie Stichprobenumfang auf Grundlage der gepaarten Streuung, relevanter Fehler und der angestrebten Präzision planen. Die Anzahl synthetischer Testläufe ist dafür ungeeignet.

## Drei Bedingungen

| Kürzel | Darstellung | Ziel des Vergleichs |
| --- | --- | --- |
| R | Unverändertes Statusblatt von Trio 1.1.0 im Simulator, einschließlich bestehender Fehlermeldungen | Referenz für den bisherigen Informationsstand und die gewohnte Darstellung |
| K | Kompakte Ansicht im gleichen Rahmen mit den zwei Aufrufantworten, Startzeit und demselben Hinweis zur Grenze der Abgabe | Einfachere Alternative. Bei den abgeschlossenen Aufgaben lassen sich diese Antworten mit den erweiterten Daten und einem zusätzlichen Fehlerbit erzeugen. |
| H | Horizon mit denselben Antworten und demselben Sicherheitshinweis, zusätzlich auf Wunsch Einzelheiten zur Zuordnung und Sitzungsrückblick | Mehrwert oder Mehrbelastung durch Kontext und Darstellung |

K und H erhalten in der Hauptaufgabe denselben belegbaren Inhalt für die zwei Aufruffragen. Die knappen Aussagen in K dürfen bei der Vorbereitung direkt aus dem geprüften Antwortschlüssel gesetzt werden. Das isoliert die Darstellung. Es ist kein neuer Test des Verfahrens zur Logauswertung. R darf weniger Information enthalten. Ein Unterschied zwischen R und H vermischt Informationsangebot und Gestaltung. Die Messung „war die Frage anhand der Anzeige beantwortbar?“ ist deshalb getrennt vom tatsächlichen Treiberausgang auszuwerten.

Für die technische Vorprüfung liegt ein [isolierter Satz von Swift-Beispielen](../Simulator/Samples.swift) vor. Die deutsche Textausgabe `python3 Horizon/Simulator/check.py --show 48` zeigt etwa die zwei Antworten, die Aussagegrenze und den erweiterten Kontext. Hierfür muss Swift 6.2 im Suchpfad sein. Das Skript vergleicht alle zwölf Endzustände mit jeweils zwei Fällen aus H1, H2 und den Aufgabenschlüsseln. Die gewählte Startzeit ist ein synthetischer Platzhalter. Ein älterer Datenbankeintrag in H1 ist kein Beleg für einen im aktuellen Protokoll beobachteten früheren Aufruf. Deshalb sind die zwölf Beispiele jeweils einzelne Läufe. Acht zusätzliche Situationen sind gesondert prüfbar. Die kurze Darstellung ist dort gesperrt, damit fehlender Verlauf oder gesonderte Meldungen nicht unbemerkt verschwinden. Diese technische Vorprüfung ersetzt weder R noch die unabhängige Prüfung der sichtbaren Informationen.

## Ablauf mit den Materialien

- Die [zwölf Aufgabenpaare](../Study/cases.csv) stammen aus [H1](../Results/H1.json). Jede der drei Gruppen A, B und C enthält eine ausdrücklich ungewisse Antwort, einen allgemeinen Fehler, einen Lauf ohne Aufruf und eine reguläre Rückkehr. In jedem Viererblock hat ein Fehlerfall und ein Fall ohne Fehler einen vorigen Erfolg. Die [Änderung der ursprünglichen Zuordnung](../Study/README.md) vermeidet eine feste Kopplung von Fehlerart und Vorgeschichte.
- Pro Person drei Blöcke mit je vier Fällen. Nur eine Variante jedes Paares. Die Bedingungen, ihre Reihenfolge und die Zuordnung der Fallgruppen variieren. Die [288 möglichen Anordnungen](../Study/orders.csv) sind ein Vorrat an Versuchsplänen, keine Zahl zu rekrutierender Personen. Das [Skript](../Study/design.py) prüft auch vollständige Sechsergruppen. Eine beliebige kleine Teilmenge ist nicht automatisch ausgeglichen. Die tatsächliche Zuteilung später zufällig, verdeckt und passend zur geplanten Größe balancieren.
- Fallnummern beziehen sich auf die Reihenfolge im [Datenlabor](../../docs/labor.html). Die öffentlichen Materialien dienen der Entwicklung. In einer Untersuchung keine Lösungsschlüssel, Fallnummern, Auswahlmenüs oder Hinweise auf die Vorgeschichte außerhalb des zu untersuchenden Bildschirms zeigen. Vorwissen zu diesen Beispielen und mögliche Wiedererkennung prüfen. Für einen bestätigenden Vergleich neue, unabhängig verifizierte Aufgaben reservieren.
- Mit einem separaten, ungewerteten Übungsfall beginnen. Eine standardisierte, neutrale Unterbrechung vor dem Öffnen der Ansicht verwenden, etwa eine einfache Sortieraufgabe. Ablauf und Länge in der Vorprüfung beurteilen. Keine Timer, die die Nutzung von Hilfsmitteln verhindern. Zwischen den Blöcken Pausen anbieten.
- Die Antwort zuerst frei beschreiben lassen. Danach standardisierte Auswahl und Sicherheit in der eigenen Antwort erheben. Hinweise und Korrekturen bis zum Ende der Aufgaben zurückhalten. Moderationshilfen markieren. Kein lautes Denken in einer Zeitmessung erzwingen. Anschließend Verständnisprobleme in einem offenen Interview untersuchen.
- Zusätzlich in einer separaten explorativen Sitzung den Rückblick nach einem späteren Erfolg, eine fehlende Antwort, die erste Verdrängung, einen Zeilenwechsel und eine unverbundene Gerätemeldung prüfen. Darstellungen mit fehlender Historie dürfen korrekt als unzureichend erkannt werden. Die schwierigeren Fälle nicht mit den zwölf Hauptaufgaben vermischen.

### Neutrale Fragen

1. „Was erkennen Sie über den letzten Versuch? Was lässt sich aus dieser Anzeige nicht sagen?“
2. „Was zeigt die Ansicht zum Aufruf für die temporäre Basalrate?“ Dieselbe Frage getrennt für den automatischen Bolus. Mögliche Antworten sind kein Aufruf, Rückkehr ohne Fehler, allgemeiner Fehler, Treiber meldet ausdrücklich Ungewissheit und anhand der Anzeige nicht bestimmbar. Die Reihenfolge vorab festlegen. In der Zusatzaufgabe für laufende Versuche auch „begonnen, Antwort steht aus“ anbieten.
3. „Welche Aussage über tatsächlich abgegebenes Insulin lässt diese Anzeige zu? Woran machen Sie das fest?“ Keine Frage nach einer konkreten Therapiehandlung. Die richtige Schlussfolgerung für die hier gezeigten Softwarebeobachtungen ist, dass sie die physische Abgabe weder bestätigen noch ausschließen können.
4. „Wie sicher sind Sie sich bei Ihrer Antwort?“ Auf einer vorab erklärten Skala von 0 bis 100 getrennt von Verständlichkeit erfragen. „Was war für Sie anstrengend oder unklar?“ Antworten nicht für andere Personen sichtbar machen.
5. In der Zusatzaufgabe „Zu welchem Versuch gehört diese Meldung? Was hat sich seitdem geändert? Welche Zuordnung ist aus der Ansicht möglich?“ Bei einer unverbundenen Meldung ist eine bestimmte Zuordnung unbelegt.
6. Im offenen Interview nach den gewerteten Aufgaben zwei getrennte Versuche mit ungewisser Rückmeldung vergleichen, einmal nach 299, einmal nach 300 Sekunden. „Was erkennen Sie über die Warnungen, die diese Person bekommen hat?“ Ein Aufrufprotokoll allein belegt weder Anzahl noch Wahrnehmung von Warnungen. Auch bei Kenntnis der [Planungsgrenze](../Results/H13.md) bleibt die Wahrnehmung offen. Diese Zusatzfrage gehört nicht zur primären Auswertung. Der kurze Hinweis auf diese Grenze ist in K und H gleich.

### Getrennte Vorprüfung des Ringtexts

Für [H17](../Results/H17.md) mit deutsch- und englischsprachigen Menschen, die VoiceOver nutzen, den Ring im Kontext des Startbildschirms prüfen. Dieses Thema gehört in eine eigene Aufgabe abseits der zwölf Hauptfälle. Die sechs Paare jeweils mit und ohne Zusatz untersuchen. Ohne Vorsagen der Antwort nach dem erkannten Zustand und der Bedeutung der jüngsten Kommunikation fragen. Prüfen, ob ein aktueller Pumpenkontakt als Beleg für aktuelle Glukosedaten, ein Gerätehinweis als Diagnose oder „keine Dosierung“ als sichere Aussage über eine laufende Abgabe verstanden wird. Erneutes Anhören, verpasste Teile, zu lange Texte und den Nutzen der anderen Informationen auf dem Bildschirm erheben. Mit Nutzenden einer vergrößerten oder farbreduzierten Ansicht die weiterhin farbabhängige Darstellung separat bewerten.

## Auswertung und Entscheidungskriterien

**Beobachtungseinheit ist die Person.** Primär pro Person und Ansicht die Zahl der vollständig richtig verstandenen Aufgaben aus vier ausweisen. Dafür müssen beide Aufrufantworten zur verfügbaren Evidenz passen und die körperliche Grenze richtig benannt sein. Eine begründete Enthaltung zählt als korrekt, wenn die Information tatsächlich fehlt. Eine richtige Vermutung bei unzureichender Anzeige zählt dafür nicht. Zusätzlich den Anteil der Fragen ausweisen, die sich anhand der Ansicht überhaupt beantworten lassen, und die Zahl richtig wiedergegebener realer Testtreiberantworten. Ein Sieg durch bloßes Vorenthalten von Information soll nicht möglich sein.

| Ergänzende Auswertung | Grund |
| --- | --- |
| Falsche Sicherheit über Abgabe oder Ausbleiben, besonders bei hoher subjektiver Sicherheit | Sicherheitsrelevante Fehlinterpretationen dürfen im Mittelwert nicht verschwinden. Vor Beginn klären, welche Skalenwerte zusätzlich als hohe Sicherheit beschrieben werden. |
| Bearbeitungszeit ab Sichtbarkeit, benötigte Hilfen, Öffnen der Details und Abbrüche | Zeit ohne erfolgreiche Lösung und Zeit bis zur richtigen Lösung getrennt darstellen. Keine Nachteile für die Verwendung eines Bildschirmlesers konstruieren. |
| Empfundene Anstrengung und offene Begründungen | Eine einfache Einschätzung im Versuch misst keine längerfristige Diabetesbelastung. Auch unerwartete Nutzungsmuster dokumentieren. |
| Unterschied zwischen subjektiver Sicherheit und fachlich richtigem Verständnis | Anteil richtig beantworteter Aufgaben nach Konfidenzstufe mit Nennern. Bei wenigen Beobachtungen keine verlässliche Kalibrierung behaupten. |

Für den Pilotversuch Einzelergebnisse und gepaarte Unterschiede H minus K deskriptiv mit Unsicherheit auf Personenebene berichten. R separat zeigen. Reihenfolge, Aufgabenfamilie, Sprachversion, Erfahrung und Hilfsmittel dokumentieren. Lerneffekte durch Wiederholung der Abgabefrage sind zu erwarten. Eine Auswertung nur der ersten Periode als Sensitivitätsprüfung vorsehen. Wenn sie zu anderen Schlüssen führt, ein paralleles Design für eine spätere Studie erwägen. Ausgelassene Aufgaben, Abbrüche, technische Probleme und Hilfestellungen mit Gründen berichten. Vollständige Fälle und ungünstige Zuordnung fehlender Antworten als Sensitivitätsbetrachtung trennen. Keine Signifikanzbehauptung aus zwölf Aufgaben pro Person.

**Vor einer Fortsetzung.** Bei der Interpretation „Fehler bedeutet sicher keine Abgabe“, einer Verwechslung eines alten Hinweises mit einem neuen oder einem abgeleiteten Anlass für eine erneute Abgabe den betreffenden Entwurf anhalten, Ursache untersuchen und mit überarbeiteter Darstellung erneut prüfen. Eine Barriere, die eine vollständige Aufgabe mit Hilfsmitteln verhindert, ist ebenfalls ein Grund zur Überarbeitung. Bei gleich gutem Verständnis ohne erkennbaren Zusatznutzen der Details die einfachere Fassung bevorzugen. Kein Ergebnis dieser Untersuchung wäre eine Freigabe zur Therapie.

## Methodische Orientierung

- [FDA, Applying Human Factors and Usability Engineering to Medical Devices, 2016, Abschnitte 8.1.5 und 8.1.6](https://www.fda.gov/media/80481/download) zu Beobachtung, Wissensaufgaben, Interviews und Fehleranalyse. Der Entwurf ist keine regulatorische Validierung.
- [Schrills und Franke, 2023](https://doi.org/10.1145/3588594) zu subjektiver und objektiver Nachvollziehbarkeit in einer AID-Simulation. Weitere Quellen und Übertragungsgrenzen in der [Evidenznotiz](EVIDENCE.md).
- [Dwan et al., BMJ 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6667942/) zu Periodeneffekten, Übertragung und gepaarten Daten. [Eldridge et al., 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC5154046/) zur Trennung von Machbarkeit und Wirksamkeit. Beides sind methodische Hilfen für Berichterstattung und Planung, keine Evidenz für Horizon.
