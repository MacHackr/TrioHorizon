# Trio Horizon · Labor

Alle Versuche laufen lokal ohne Netzwerk, Gerät oder Gesundheitsdaten. Benötigt werden Python 3.10+, Swift (hier 6.2.3 auf Linux), Git und das lokale Git-Objekt des Releases. Alle Befehle ab der Repositorywurzel. In der vorbereiteten Cloud zuerst die Werkzeuge aktivieren.

```bash
export PATH="/workspace/.trio/bin:/workspace/.trio/swift-6.2.3/usr/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
```

## Welche Pläne erzeugt der originale Algorithmus?

```bash
python3 Horizon/Lab/frosty.py
```

Der Probeaufbau liest das SwiftPM-Manifest sowie die ausgewählten Swift-Dateien direkt aus dem [Release-Commit](../../DEVELOPMENT_LOG.md#2026-12-23--ausgangsbasis-festgelegt). Die temporären Quellen und das Testprogramm entstehen unter `build/horizon/`. Die Swift-Pipeline wird in der Zeitzone Europe/Berlin ausgeführt. Nur unter Linux liefert [LinuxFoundation.swift](LinuxFoundation.swift) die nötigen Grafiktypen und String-Initialisierung. Dieser Adapter ist keine Nachbildung der Apple-Lokalisierung.

Für jedes der 14 synthetischen Szenarien zeichnet [PlanProbe.swift](PlanProbe.swift) zwei Wahrheitswerte auf. Eine temporäre Basalrate kommt für den Treiberpfad infrage, wenn Rate und Dauer gesetzt sind. Ein Bolus kommt bei einer positiven Menge infrage. Null als Rate kann ein Auftrag sein. Bei `stale-bg-error` sind beide Merkmale falsch. Die vorgelagerte App-Validierung wird hier nicht ausgeführt. Deshalb darf dieses Szenario nicht als erfolgreicher Loop ohne Auftrag gezählt werden.

Die Prüfroutine vergleicht beide Merkmale pro Szenario mit den eingefrorenen Referenzdateien und mit [plans.json](plans.json). Der Parameter `--write` aktualisiert nur diese Horizon-Datei. Mengen und Glukosewerte werden nicht exportiert. Bei den bekannten vier Abweichungen verändern sich Raten, aber beide Merkmale bleiben gleich. Ein erfolgreicher Durchlauf dieses Skripts besagt also nichts über die vollständige Golden-Parität.

| Planmerkmale | Szenarien |
| --- | ---: |
| Basal und Bolus | 8 |
| Nur Basal | 5 |
| Nur Bolus | 0 |
| Ohne beide Merkmale | 1 |

Das Repertoire des H1-Labors enthält zusätzlich strukturell mögliche Aufrufpfade, die diese kleine Szenarienmenge nicht abdeckt. Planformen sind keine realen Häufigkeiten.
