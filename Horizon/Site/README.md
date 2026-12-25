# Daten der Projektdemonstration

Die Website liegt unter [docs](../../docs/). Sie benötigt zur Laufzeit weder Swift noch Python oder einen Serverdienst. Das lokale Skript [export.py](export.py) verwendet Python 3, Swift 6 und die versionierten Ergebnisse. Ausschließlich synthetische Eingaben. Die Datei enthält weder Sitzungsdaten einer App noch Angaben zu Insulinmengen.

```bash
python3 Horizon/Site/export.py
```

Der Befehl erzeugt den Inhalt im Speicher und vergleicht ihn mit `docs/assets/data.js`. Nach einer bewussten inhaltlichen Aktualisierung kann die Ausgabe mit `--write` erneuert werden. Erst Ursache und Auswirkung geänderter Endpunkte prüfen.

[Exhibit.swift](Exhibit.swift) beschreibt zehn **Lehrbeispiele**. Der Swift-Code des Prototyps bildet die Meldungen und deutschen Texte. Der Export vergleicht sieben fertige Beispiele mit H1 und H2. Hinzu kommen ein offener Aufruf, ein gezielter Verlust und ein unverbundener Hinweis nach einer regulären Rückkehr. Schritte und ihre Abstände dienen der Erklärung und sind keine aufgezeichneten App-Zeiten.

Für die Vergleichsgrafik werden die Antworten des H1-Gesamtrasters auch beim Filtern beibehalten. Die Logvariante beantwortet in H3a alle Fragen korrekt. Das Exportskript fordert diese Eigenschaft, bevor Teilgruppen mit vollständiger Logzuordnung angezeigt werden dürfen. Der verbundene Vergleich aus H5 umfasst 56 Läufe ohne Vorlauf. Die übrigen 14 mit Vorlauf bleiben für die Kontrolle der Ausführung erhalten.
