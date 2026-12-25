# Daten der Projektdemonstration

Die Website liegt unter [docs](../../docs/). Sie benötigt zur Laufzeit weder Swift noch Python oder einen Serverdienst. Das lokale Skript [export.py](export.py) verwendet Python 3, Swift 6 und die versionierten Ergebnisse. Ausschließlich synthetische Eingaben. Die Datei enthält weder Sitzungsdaten einer App noch Angaben zu Insulinmengen.

```bash
python3 Horizon/Site/export.py
```

Der Befehl erzeugt den Inhalt im Speicher und vergleicht ihn mit `docs/assets/data.js`. Nach einer bewussten inhaltlichen Aktualisierung kann die Ausgabe mit `--write` erneuert werden. Erst Ursache und Auswirkung geänderter Endpunkte prüfen.

[Exhibit.swift](Exhibit.swift) beschreibt zehn **Lehrbeispiele**. Der Swift-Code des Prototyps bildet die Meldungen und deutschen Texte. Der Export vergleicht sieben fertige Beispiele mit H1 und H2. Hinzu kommen ein offener Aufruf, ein gezielter Verlust und ein unverbundener Hinweis nach einer regulären Rückkehr. Schritte und ihre Abstände dienen der Erklärung und sind keine aufgezeichneten App-Zeiten.

Für die Vergleichsgrafik werden die Antworten des H1-Gesamtrasters auch beim Filtern beibehalten. Die Logvariante beantwortet in H3a alle Fragen korrekt. Das Exportskript fordert diese Eigenschaft, bevor Teilgruppen mit vollständiger Logzuordnung angezeigt werden dürfen. Der verbundene Vergleich aus H5 umfasst 56 Läufe ohne Vorlauf. Die übrigen 14 mit Vorlauf bleiben für die Kontrolle der Ausführung erhalten.

Für das [Datenlabor](../../docs/labor.html) führt der Export zusätzlich die 48 Primärfälle am unveränderten Release-Ausschnitt aus. Er gruppiert sie anhand der tatsächlich beobachteten Merkmale für A, B und B mit Basal-Infozeile. Gleiche Gruppennummern sind nur innerhalb einer Auswertungsart vergleichbar. Die Antworten werden aus den Gruppen erneut berechnet und gegen H1 und H3a geprüft. Der lokale JSON-Download enthält die Aufrufpaare in der Reihenfolge Basal und Bolus. `null` bedeutet keine eindeutige Antwort, `uncertainDelivery` eine ausdrücklich ungewisse Rückmeldung.

## Gestaltung und Lizenzen

Die eigens für Trio Horizon generierte Landschaft ist eine symbolische Illustration. Sie stellt keine reale Person, Messung oder Fallgeschichte dar. [WebP-Datei](../../docs/assets/horizon.webp) in 1536 × 1024 Pixeln, ohne weitere Bilddienste. Die [Bildmarke](../../docs/assets/mark.svg) und die Diagramme sind für dieses Projekt gezeichnet.

Beide Schriftfamilien werden lokal von der Website ausgeliefert. Die WOFF2-Dateien stammen aus dem lateinischen Zeichensatz von Google Fonts. Bei den Lizenzdateien wurden Zeilenenden und Leerzeichen am Zeilenende normalisiert.

- [DM Sans](https://fonts.gstatic.com/s/dmsans/v17/rP2Yp2ywxg089UriI5-g4vlH9VoD8Cmcqbu0-K4.woff2), variable Gewichte 400–800. [SIL Open Font License 1.1](../../docs/assets/fonts/dm-sans-OFL.txt).
- [Newsreader Italic](https://fonts.gstatic.com/s/newsreader/v26/cY9kfjOCX1hbuyalUrK439vogqC9yFZCYg7oRWaIP4obnf7fTXglsMwaT9ZHFjQ.woff2), optische Größe 60, Gewicht 500. [SIL Open Font License 1.1](../../docs/assets/fonts/newsreader-OFL.txt).

Für Trio gelten [Lizenz](../../LICENSE.txt) und [Urheberhinweise](../../NOTICE.md).

## Zusätzliche Experimente

Die Wartepunkte im Beispiel „Antwort steht aus“ werden gegen die beiden zurückgehaltenen Rückgaben in [H6](../Results/H6.md) geprüft. Der Direktlink `index.html?fall=pending#demo` lädt dieses Beispiel. Der Endstatus der Referenz wird dabei nicht geschätzt. Das Beispiel „Lücke im Verlauf“ entfernt eine Antwort und lässt danach einen ausdrücklichen, nicht verlässlich zuordenbaren Hinweis eintreffen.

Im Datenlabor lädt `labor.html#rueckstau` die drei Abholrhythmen der Mischfolge aus [H7](../Results/H7.md). „Früher“ bezeichnet hier den vorherigen **Horizon**-Monitor. Die Zahl der Übergaben mit offenem Aufruf ist keine Zahl realer Bildschirmbilder. Unter `labor.html#alarme` stehen alle 20 gezielt variierten Eingaben aus [H8](../Results/H8.md). Die Auswahl liest die tatsächlich angeforderte Kategorie und die unmittelbare Aufrufantwort getrennt aus dem Export. Die Seite erzeugt keine Benachrichtigung.
