# Verständlichkeitsprüfung · Material für die Vorplanung

[Fragestellung, Endpunkte und Voraussetzungen](../Research/HUMAN_FACTORS.md) · [synthetische Fälle](cases.csv) · [mögliche Anordnungen](orders.csv) · [Prüfung](design.py)

Es gibt keine Teilnehmenden, Zuteilungen oder erhobenen Daten. Die Dateien dienen der methodischen und technischen Vorbereitung. Die 288 Zeilen sind mögliche Abläufe. Sie begründen keinen Stichprobenumfang.

## Warum der erste Entwurf geändert wurde

Im [ersten Aufgabenschlüssel](https://github.com/MacHackr/TrioHorizon/blob/ca0299970117982414c1581fac8569b9cb9e5258/Horizon/Study/cases.csv) waren alle drei Fälle ausdrücklicher Ungewissheit mit einem vorigen Erfolg verbunden, die drei allgemeinen Aufruffehler durchgehend ohne. Auch ausbleibende Aufrufe und reguläre Rückkehr waren fest an eine Vorgeschichte gebunden. Die Ansichten und Fallgruppen wechselten zwar die Position. Das behob die Kopplung der Merkmale innerhalb einer Aufgabe nicht.

In [H1](../Results/H1.json) gibt es für jeden der zwölf Pfade eine passende zweite Vorgeschichte. Bei allen sechs Fehleraufgaben ändern sich dadurch der modellierte Statusring, der sichtbare Datensatz und das Alter des letzten Erfolgs. Bei acht der zwölf Aufgaben ändert sich mindestens eines dieser Merkmale. Die zwei aktuellen Aufrufantworten, die beobachteten Zuordnungen und der Abschluss bleiben bei allen Paaren gleich. Damit ist eine Störquelle im Material belegt. Ob Menschen diese Information wahrnehmen oder nutzen, ist unbekannt.

## So liest man die Dateien

- Eine Zeile in `orders.csv` enthält drei Blöcke mit je vier Fällen. R steht für das noch zu prüfende originale Trio-Statusblatt, K für den knappen Vergleich und H für das Protokoll mit optionalen Einzelheiten. Beispiel für Zeile 1 ist R mit 46, 15, 17 und 42, K mit 33, 1, 24 und 35, H mit 20, 29, 21 und 40.
- `set` ist die Fallgruppe A, B oder C. `task` bezeichnet innerhalb der Gruppe die Aufgabenfamilie mit 1 für ausdrückliche Ungewissheit, 2 für allgemeinen Aufruffehler, 3 für keinen automatischen Aufruf und 4 für Rückkehr ohne Fehler. `case` ist die konkrete H1-Nummer. `prior` ist 1 bei einem früheren Erfolg und sonst 0. Die Vorratsdaten einer früheren Berechnung sind kein beobachteter zusätzlicher Loop im Betrachter.
- `viewer` verbindet beide H1-Nummern mit demselben [isolierten Beispiel](../Simulator/Samples.swift) für K und H. Zum Beispiel verwenden 24 und 48 dieselbe Anzeige für den aktuellen Versuch. Der echte Referenzbildschirm R wäre getrennt zu erzeugen und mit der richtigen Vorgeschichte zu prüfen. Fallnummern und Menü sind in einer späteren Sitzung auszublenden.
- `basal` und `bolus` stammen aus dem Testtreiber. Er kennt keinen körperlichen Ausgang. Diese Stufen sind auch **kein fertiger Lösungsschlüssel für R**. In der Modellierung der bisherigen Statusansicht sind bei sämtlichen sechs Fehleraufgaben beide Antworten mehrdeutig. Vor einer Untersuchung die tatsächlich sichtbaren Belege pro Bildschirm unabhängig bewerten und bei unzureichender Information die begründete Enthaltung vorsehen. Wer zufällig einen nicht erkennbaren Fehlerort richtig errät, hat ihn dadurch nicht aus der Anzeige erschlossen.

## Welche Verteilungen werden geprüft?

Jede Anordnung enthält alle zwölf Aufgaben genau einmal. Jedes der vier Aufgabenthemen hat pro Anordnung entweder eine oder zwei Vorgeschichten mit Erfolg. Bei drei Aufgaben pro Thema ist eine exakte Halbierung unmöglich. Innerhalb jedes Viererblocks gibt es jeweils einen Fehlerfall mit und einen ohne vorigen Erfolg. Dasselbe gilt für die beiden regulären Verläufe. Zu jeder der 144 Grundreihenfolgen gibt es eine zweite mit identischer Reihenfolge und entgegengesetzter Vorgeschichte in **allen** Positionen.

- In jeder vollständigen Sechsergruppe (`sextet`) kommen alle sechs Reihenfolgen der drei Ansichten und alle sechs Reihenfolgen der Fallgruppen einmal vor. Jeder konkrete H1-Fall erscheint genau einmal je Ansicht.
- In jeder ab Gruppe 1 ausgerichteten Folge von vier Sechsergruppen kommt jeder konkrete Fall je Ansicht auf jeder der vier Positionen einmal vor. Im Gesamtvorrat gilt dies je zwölfmal. Die Nachbarschaft der Ansichten und der Fallgruppen sowie die Reihenfolge der Aufgabenthemen innerhalb der Viererblöcke werden zusätzlich geprüft.
- Der vollständige Vorrat kontrolliert diese Verteilungen. Einzelne Personen und unvollständige Gruppen tun dies nicht. Vorab geeignete Teilmengen und eine verdeckte zufällige Zuteilung planen. Keine Vergabe einfach in Dateireihenfolge. Ähnliche Antworten in verschiedenen Aufgaben, Übungseffekte, erkennbare Muster und die Wiederholung der Abgabefrage bleiben mögliche Verzerrungen.

Im Repository-Stamm mit Swift 6.2 im Suchpfad prüfen.

```bash
python3 Horizon/Study/design.py
python3 Horizon/Simulator/check.py --show 24
python3 Horizon/Simulator/check.py --show 48
```

Der zweite und dritte Befehl liefern bis auf die Fallnummer dieselbe Textansicht. Die Vorprüfung bindet jede der 24 H1-Nummern an das passende Ergebnis aus H1 und H2. Sie kann ein tatsächliches iOS-Layout, eine fachliche Bewertung von R und das Verstehen durch Menschen nicht bestätigen.
