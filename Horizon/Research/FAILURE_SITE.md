# H12 · Beleg für den Fehlerort

Explorativer Prüfplan nach dem Gegenbeispiel `+bxU` aus [H11](../Results/H11.md), vor der Änderung. Referenz der bisherigen Horizon-Beobachtung ist [4e437bb8e](https://github.com/MacHackr/TrioHorizon/tree/4e437bb8e8ae32f79e571920247b124130a9bc9b).

## Fragestellung

Kann eine positive Angabe **nur im Fehlerrückruf** eine falsche Zuordnung zum ersten Aufruf verhindern, ohne auf vollständigen Daten die Antworten von H1 und H5 zu verlieren? Die engere Schlussregel aus H11 ist bei anderen Fehlerquellen zu optimistisch. Die weitere erkennt keine Fehlerquelle sicher. Eine dritte Beobachtung aller Erfolge würde die Zahl der zu verlierenden Signale verändern, einen gemeinsamen Verlust aber prinzipiell nicht ausschließen.

## Eingriff und Schutzgrenze

Nur im Simulatorversuch. Den vorhandenen Beobachter vor dem asynchronen Übergang erfassen. Beim Fehlerrückruf ausschließlich den Typ des Aufrufs festhalten. Keine Auswertung von Gerätemeldung oder Dosis, keine zusätzliche Aufgabe, Speicherung oder Protokollierung. Keine Veränderung der Übergabe an den Treiber, der Fortsetzung oder des Fehlers. Für die spätere Zuordnung eines Aufruffehlers müssen der tatsächlich beobachtete Zweig, der letzte Aufruf und der Rückruf zusammenpassen. Fehlt der Rückrufbeleg, ist er doppelt oder widersprüchlich, bleiben die Antworten offen. Ein Hinweis auf Ungewissheit bleibt erkennbar. Ein Fehler vor der Datensatzauswahl braucht keinen solchen Beleg.

Das Festhalten vor der Fortsetzung im Fehlerrückruf kostet Zeit. Das Experiment ist trotz fehlender Steuerwirkung kein Nachweis unveränderter Laufzeit. Ein Simulatorbuild darf erst nach Prüfung der Schaltergrenzen, der Datenflüsse, des Wartens und der Alarmanforderungen bewertet werden. Keine Hardwareversuche.

## Gegenproben und Entscheidung

1. Den H11-Befund am archivierten Stand reproduzieren. Alle in H11 untersuchten 362 und 1.722 Abläufe erneut auf der neuen Beobachtung ausführen. Die ungestörten Kontrollen, Teilverluste und vollständig verdeckten Aufrufe getrennt ausweisen. Die Datensatzauswahl bleibt Voraussetzung für diese drei Gruppen. Fälle vor der Auswahl separat kontrollieren.
2. Für alle obigen Auslassungsvarianten mit Aufruffehler zusätzlich auch den neuen Fehlerortbeleg entfernen. Die Ungewissheit darf nicht verschwinden. Ohne diesen Beleg darf sie keinem Schritt zugeordnet werden. Zusätzlich **vertauschte** Fehlerortbelege in den gleichen Abläufen prüfen, als Gegenbeispiel außerhalb des Auslassungsmodells.
3. Beurteilen, ob die beobachteten Nebenwirkungen im Vergleich zum zugehörigen unveränderten Release-Ausschnitt gleich bleiben. Fälle mit falschem Fehlerort, falscher Zuordnung ausdrücklicher Ungewissheit, fälschlich ausgeschlossenem Aufruf und Enthaltungen getrennt berichten. Den Prototyp nur bei unveränderten vollständigen Kontrollen und **keiner** falschen Fehlerzuordnung unter reinen Auslassungen beibehalten. Ein völlig unsichtbarer erfolgreicher Aufruf bleibt ein erwarteter Gegenfall für die Ausschlussfrage. Keine Umdeutung des strengen Endpunkts „kein Aufruf“.
4. Im Swift-Kern Fälle mit doppeltem Beleg, falschem Beleg, anderem Fehler nach der Auswahl, späten Rückrufen in fremdem Ausführungskontext und normaler Rückkehr untersuchen. Für die getrennten Fehlerquellen und die bereits untersuchten App-Ausschnitte die bisherigen Gegenproben beibehalten. Ein Verstoß gegen die Annahmen des Modells ist ausdrücklich als solcher auszuweisen.
