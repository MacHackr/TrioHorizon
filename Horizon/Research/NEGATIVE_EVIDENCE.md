# H14 · Ein übersprungener Schritt braucht einen eigenen Beleg

Explorativer Prüfplan nach [H12](../Results/H12.md), vor der Änderung. [Stand vor der Untersuchung](https://github.com/MacHackr/TrioHorizon/tree/ae5b281dac59d2fcded4e3a6a9897cf9a948418f). Es geht um den Nachweis einer **nicht ausgeführten Softwareanweisung** in einem definierten Programmabschnitt. Der körperliche Ausgang bleibt unbestimmt.

## Beobachtung und Hypothese

In H12 konnte selbst ein Vergleich zweier Beobachtungsstellen einen gemeinsam verdeckten Aufruf übersehen. Der zweite Beobachter begann mit zwei Werten `false`. Unterbleibt die Zuweisung `true`, sieht das Ergebnis so aus wie bei einem übersprungenen Schritt. Ein dritter Beobachter, der ebenfalls nur bei erfolgtem Aufruf etwas meldet, verschiebt das Gegenbeispiel um eine ausgelassene Meldung.

Die Alternativhypothese ist, dass ein positiver Beleg **für jeden der beiden Ausgänge einer Entscheidung** das Problem unter reinen Auslassungen lösen kann. Wenn der Aufrufzweig durchlaufen wurde, ist der Beleg aus dem anderen Zweig unerreichbar. Der Verlust aller Aufrufmeldungen erzeugt keinen Beleg dafür, dass der Schritt ausgelassen wurde.

| Ausgang des untersuchten Abschnitts | Basalentscheidung | Bolusentscheidung |
| --- | --- | --- |
| Rückkehr ohne Fehler | betreten oder übersprungen, passend zu den Aufrufen | betreten oder übersprungen, passend zu den Aufrufen |
| Fehler im ersten Aufruf | betreten, mit passendem Fehlerbeleg | nicht erreicht, kein Beleg zulässig |
| Fehler im zweiten Aufruf | betreten oder übersprungen, passend zum Aufruf | betreten, mit passendem Fehlerbeleg |

Ein fehlender Beleg zu einer erreichten Entscheidung macht die Spur unvollständig. Kein Ergänzen einer Antwort. Bei widersprüchlicher Spur beide Aufrufergebnisse zurücknehmen, einen empfangenen Hinweis auf Ungewissheit erkennbar halten. Die frühe Vorbereitung, die noch ungeklärte Rückmeldung und der manuelle Modus behalten ihre eigenen Zustände.

## Technische Alternativen

- Der Swift-Compiler akzeptiert einen mit `#if` allein bedingten nachträglichen `else`-Teil nicht. Ein kleiner isolierter Syntaxversuch endete mit `expected expression`. Ein bedingungsloser leerer Zweig würde den bisherigen exakten Vergleich ohne Forschungsschalter aufweichen.
- Die Bedingung für die Bolusausführung ein zweites Mal auszuwerten würde die fachliche Entscheidung im Beobachter nachbauen. Das passt nicht zur beabsichtigten Trennung und bleibt ausgeschlossen.
- Zu prüfen ist ein auf die zwei sehr kurzen Verzweigungen begrenzter alternativer Quelltext unter dem bereits vorhandenen Simulatorschalter. In jedem Build existiert jede Entscheidung nur einmal. Die beiden Fassungen im Quelltext bergen ein Wartungsrisiko. Deshalb **vor** einer Integration beide mit dem Release vergleichen. Der aktive Abschnitt muss bytegenau aus dessen beiden Verzweigungen durch ausschließlich festgelegte Beobachtungseinfügungen ableitbar sein. Ein veränderter Aufruf, eine andere Bedingung, eine zusätzliche Anweisung oder eine falsche Zweigmarkierung müssen die Prüfung scheitern lassen. Einbezug in die Schnellprüfung. Keine Änderung des deaktivierten Programms, kein weiterer Zugriff auf Mengen oder Fehlertexte.

## Geplante Prüfungen

1. H10 und H12 anhand der jeweils archivierten Beobachter erneut ausführen. Deren Gegenbeispiele und Ergebnisdateien unverändert erhalten. Den voll beobachteten Stand weiterhin gegen den unveränderten Release und die Fassung ohne Schalter prüfen.
2. Dieselben 714 und 2.954 Varianten wie H12 am neuen Entwurf untersuchen. Nach Vorlauf, vollständiger Auswahl, Teilverlust, verdecktem Aufruf, fehlendem und vertauschtem Fehlerbeleg ausweisen. Fälschlich ausgeschlossene Aufrufe, falsch zugeordnete Fehler, ungewisse Zuordnungen, offene und korrekte Antworten getrennt berichten. Gezielt den vollständigen Entzug der **neuen** Belege für übersprungene Schritte ergänzen.
3. Über alle in einem Lauf erreichbaren Stellen sämtliche Kombinationen aus Auslassungen der neuen und alten Zweigmarken, Beginn, Rückkehr, Fehlermeldestelle und gesamter Zweigübermittlung untersuchen. Nur diese Beobachtungspunkte variieren. Die eigentliche Ausführung, Auswahl und Abschlussmeldung sowie der Empfänger bleiben in dieser Versuchsreihe intakt. Ohne verletzte Annahmen darf kein Lauf mit unzutreffendem Ausschluss oder falscher Zuordnung durchkommen. Der Preis in nicht mehr verfügbaren Antworten ist Teil des Ergebnisses.
4. Eine gültige **falsche** Markierung ist kein Verlust. Positivbelege gezielt zu Überspringen verfälschen und gleichzeitig die sichtbaren Aufrufmeldungen entfernen. Unveränderte H12-Kontrollen mit vertauschtem Fehlerort einbeziehen. Weitere Gegenfälle auch dann festhalten, wenn der reine Auslassungsversuch besteht. Keine Aussage zu einem beliebigen gemeinsamen Fehler, einer zweiten Aufrufstelle außerhalb des Modells oder Fehlern des Beobachters selbst.
5. Die Gegenprüfung aus H1, H5, H6, H8 und H13 auf betroffene Nebenwirkungen ausdehnen. Übernahme in die Simulatorfassung nur bei vollständiger Übereinstimmung der intakten Kontrollen, unveränderten Messpunkten der Ausführung, gesicherter Quelltextgrenze und keiner falschen Antwort im spezifizierten Auslassungsversuch. Bei Abweichung die Änderung isolieren. Keine Lockerung der bereits vorsichtigen Formulierung „Kein Aufruf erfasst“ und kein Betrieb an Geräten.
