# Während auf eine Antwort gewartet wird

Explorativer Prüfplan nach [H3a](../Results/H3a.md) und [H5](../Results/H5.md). Vor den folgenden Messungen am 25. Dezember 2026 festgelegt. Diese Versuche verwenden nur synthetische Eingaben. Sie ergänzen den Vergleich der abgeschlossenen Aufrufe um zwei andere Fragen.

## H6 · Was lässt sich vor der Rückkehr erkennen?

Für die beiden Endergebnisse reichte in H3a bereits die zusätzliche, korrekt zugeordnete Information über die reguläre Basalrückkehr. Diese Zeile kann vor der ersten Antwort noch nicht vorliegen. Daraus folgt eine überprüfbare Vermutung. Direkt nach dem Lesen des Plans und bei bereits laufendem ersten Aufruf können Plan, Speicher und Logsignal gleich aussehen. In einem Fall hat die App die Schnittstelle zum Treiber erreicht, im anderen noch nicht.

- Verwende aus H1 alle 24 Eingaben, die den Plan im automatischen Pfad tatsächlich lesen. Führe für jede die drei Programme aus. Beobachte direkt nach dem Lesen der Werte und jeweils nach Eintritt in das Double vor dessen Antwort. Setze an jeder erreichbaren Treiberstelle in einer eigenen Wiederholung das Abbruchflag des Swift-Tasks. Lasse danach den Treiber wie vorgesehen antworten. Nutze geordnete Übergaben ohne Warten auf bestimmte Uhrzeiten.
- Erfasse die tatsächlich erreichte Stelle unabhängig vom Beobachter. Vor dem ersten Aufruf sind beide Aufrufantworten noch offen. Bei Eintritt in das Double muss der aktuelle Schritt als begonnen ohne Antwort und der andere als noch unbekannt oder bereits zurückgekehrt erscheinen. Auch nach Setzen des Abbruchflags darf kein erfundener Abschluss entstehen.
- Vergleiche innerhalb desselben ungestörten Ablaufs vor und während des ersten Aufrufs die modellierten Daten für laufende Ausführung, Plan, Speicher, bisherige Fehler und Basal-Infozeile. Stelle etwaige Gleichheit nur für diese Beobachtungen fest. Keine Aussage über die gesamte App, Debugger, weitere Logzeilen oder separat gemeldeten Pumpenstatus.
- Vergleiche nach jeder Freigabe und am Ende Treiberfolge, Argumente, Fehler, Status, Speicherdaten und beobachtete Abschlussaufrufe der drei Builds. Überprüfe, ob das Abbruchflag spätere Schritte in diesem Ausschnitt unterbindet. Keine Änderung der Abbruchlogik. Ein Task-Abbruch ist kein Test eines Abbruchs an der Pumpe.
- Ein hängender Laborprozess gilt als fehlgeschlagener Test. Keine Messung realer Dauern. Das Testprogramm gibt bei jedem Halt die Antwort wieder frei. Es simuliert weder einen App-Absturz noch einen Neustart des Betriebssystems.

## H7 · Wenn die Ansicht nicht nachkommt

Die bisherige Weitergabe an die Hauptwarteschlange plant pro Ereignis einen asynchronen Aufruf. Die Begrenzung auf zwölf Läufe und zwei Meldequellen betrifft erst den empfangenden Speicher. Ein Rückstau beim Empfänger könnte Arbeit und Speicher für bereits überholte Stände binden.

Untersuche eine Alternative, die jede Beobachtung verarbeitet und nur die Veröffentlichung an die Ansicht zusammenfasst. Der zuletzt sichtbare Stand nach Freigabe muss dem seriellen Ergebnis entsprechen. Zwischenstände können dabei ungesehen bleiben. Der Beobachtungspfad darf keine Ansicht aufrufen, keine externe Ein- oder Ausgabe durchführen und niemals auf eine Bestätigung der Anzeige warten. Der zusätzliche Aufwand synchroner Arbeit ist gesondert abzuwägen.

1. Vergleiche den bestehenden und den neuen Transport bei einem absichtlich nicht bedienten Empfänger. Zähle geplante Übergaben, keine geschätzten Bytes. Prüfe Bursts von Loop-Ereignissen und separaten Signalen, gewöhnliche Einzelzustellung, verspätete Markierung, Verdrängung, Uhrsprung und Wiederaufnahme.
2. Prüfe Zustellung mitten im Publizieren und nebenläufige Produzenten. Kein verlorener letzter Zustand. Nach der ersten vorgemerkten Aktualisierung darf bis zum Abholen keine weitere nötig sein. Keine Zusammenfassung von Daten, die zu einer falschen Aufrufantwort führt.
3. Wiederhole die Vergleiche mit der Referenz einschließlich der Haltepunkte von H6. Prüfe, welche Zwischenstände bei verzögerter Anzeige ausgelassen werden. Eine kleinere Zahl von Übergaben belegt keine geringere Latenz, weniger Energieverbrauch oder eine größere Sicherheit der App.

Für beide Versuche gelten die [Abbruchkriterien aus H1](PROTOCOL.md). Die iOS-Integration und das Verständnis der Darstellung bleiben separate Prüfungen.

## H8 · Bis zur Anforderung eines Alarms

Vor dem Versuch ergänzt. H1 stoppt mit einem Spy am Eingang von `processError`. [Die Quellcodeprüfung](DRIVERS.md) weist auf eine weitere Frage hin. Die Kategorisierung nach Fehlerbeschreibung in Trio kann anders ausfallen als die enge Prüfung eines ausdrücklich ungewissen Treiberrückrufs in Horizon. Beide Aussagen können sich auf denselben Fehler beziehen. Die Untersuchung soll sowohl eine unbeabsichtigte Änderung an der Alarmschnittstelle als auch mögliche Widersprüche der Darstellung sichtbar machen.

- Verwende den Typ von LoopKit aus dem fixierten Submodul wie in H4. Kompiliere den Fehlerempfänger, die Klassifikation, die Entscheidung zur Weitergabe und die Erstellung der Alarmanforderung direkt aus der jeweiligen Version. Die Grenze bleibt der Eingang von `TrioAlertManager.issueAlert` mit einem Empfängerdouble. Kein realer Alarm.
- Wiederhole die 48 H1-Eingaben. Setze an beiden möglichen Treiberstellen jeweils einen generischen Kommunikationsfehler, eine ausdrücklich ungewisse Abgabe, eine in einem Kommunikationsfehler geschachtelte Ungewissheit, einen inneren Fehler namens `unacknowledged` und einen Verschlusshinweis ein. Prüfe je einen Hintergrundlauf und einen von der Person angeforderten Lauf.
- Untersuche Folgen aus je drei Läufen mit regulärer Rückkehr sowie generischen und ausdrücklich ungewissen Fehlern an beiden Positionen. Prüfe die Schwelle für wiederholte Kommunikationsfehler und das Zurücksetzen nach einem Erfolg. Vergleiche Zeitabstände direkt unter, auf und über 60 Sekunden. Die Testeingaben setzen einen bereits zugelassenen Loop voraus. Untersuche keine Startfrequenz an realen Geräten.
- Vergleiche zwischen den drei Programmen zusätzlich Fehlerweitergabe, interne Wiederholungszähler und Zeiten, vollständige Anfragen an das Managerdouble einschließlich Kennung, Auslösungsart, Dringlichkeit und beider Inhalte. Prüfe die erwartete Folge unabhängig im Python-Programm. Bei einer Abweichung die Integration anhalten. Dokumentiere inhaltliche Unterschiede zwischen Aufruffehler und Alarmkategorie. Keine Änderungen an der Zuordnung, Dringlichkeit oder Unterdrückung von Alarmen.
- Ob der nachgelagerte Manager, das Betriebssystem oder die Person die Meldung tatsächlich erhalten, ist kein Endpunkt. Dafür wären eigene Versuche mit Einstellungen, Stummschaltungen, Darstellung, Sprache und Unterbrechungen nötig.
