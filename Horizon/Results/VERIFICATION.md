# Trio Horizon · Prüfbericht vom 25. Dezember 2026

**Ergebnis für die Weiterentwicklung.** Die Wiederholung der synthetischen Vergleiche unter Linux bestätigte die dokumentierten Ergebnisse. Bei den ursprünglichen Pakettests bleibt ein bekannter Fehler mit vier betroffenen Szenarien bestehen. Die vollständige App wurde weder gebaut noch an einer Pumpe geprüft. Es gibt keine klinische Validierung und keine Messung der Verständlichkeit oder Entlastung im Alltag.

[Projekt und Einzelbefunde](../README.md) · [Laboranleitung](../Lab/README.md) · [Website prüfen](../Site/README.md) · [Risiken](../Research/SAFETY.md) · [Noch offene Apple-Prüfungen](../IOS.md)

## Stand und Umfang

- **Referenz** [Trio 1.1.0 „Frosty“](https://github.com/MacHackr/TrioHorizon/tree/3491b2b12894cabc5701f9b036be00e25c685485). Das offizielle Tag, `baseline/v1.1.0` und `main` im eigenen Repository zeigten auf `3491b2b12894cabc5701f9b036be00e25c685485`. Alle 17 Submodule entsprachen den festgelegten Ständen.
- **Prüfstand** [dfd2274c1](https://github.com/MacHackr/TrioHorizon/tree/dfd2274c12f0d2322250c1a0033906bbd6a37386). Der Gesamtvergleich begann auf [7d325c2d8](https://github.com/MacHackr/TrioHorizon/tree/7d325c2d8c2b10d935ef0e73cf835fc03241eb7a). Vor der Webprüfung kamen Direktlinks, Webtests und Dokumentation hinzu. App, Swift-Kern, Versuchsprogramme und Messdateien blieben gleich. Kurzlauf und Archivprüfung erfolgten anschließend auf dem aktualisierten Stand.
- **Umgebung** Debian GNU/Linux 13 auf x86_64, Swift 6.2.3, Python 3.12.14, Zeitzone Europe/Berlin. Die Vergleiche verwenden ausgewählte Swift-Pfade, synthetische Eingaben und Testdoubles. Unterschiede der jeweils untersuchten Fassungen und die jeweiligen Messgrenzen stehen in den [Einzelberichten](../README.md#weg-durch-die-forschung).

## Durchgeführte Prüfungen

Vom Repository-Stamm mit vollständiger Historie, initialisierten Submodulen und den [Webwerkzeugen](../Site/README.md#prüfen) nacheinander ausführen. Die beiden Läufe schreiben in dasselbe lokale Protokollverzeichnis. Der Kurzlauf wiederholt einen Teil der Prüfungen.

```bash
python3 Horizon/verify.py --release --web --links
python3 Horizon/verify.py --quick --release --web --links
```

| Prüfung | Beobachtung |
| --- | --- |
| [Gesamtlauf](../verify.py) und Kurzlauf | 36 bzw. 8 Gruppen bestanden. In beiden Läufen nur die Apple-SDK-Prüfung übersprungen. Eine Gruppe kann viele Fälle umfassen. |
| [Abgrenzung zur Basis](../Lab/guards.py) | Fünf bestehende App-Dateien nach Ausblenden der Forschungsteile bytegleich zum Release. Die beiden instrumentierten Aufrufzweige zusätzlich im aktiven Quelltext geprüft. Vier Kontrolltests, Syntaxprüfung und sechs isolierte Prüfungen der Zielbedingungen bestanden. |
| [Swift-Kern](../Tests/HorizonCoreTests/) | 53 Tests in 11 Gruppen mit Optimierung, vollständiger Prüfung der Nebenläufigkeit und Compilerwarnungen als Fehler bestanden. `--release` betrifft hier den Pakettest. |
| Szenarien und Vergleiche | 14 Planformen aus dem originalen Swift-Paket abgeglichen. Die Prüfungen H1 bis H19 einschließlich H3a und H3b stimmen mit den dokumentierten Ergebnissen überein. Für die Zeitmessung in [H7](H7.md) wurden die hinterlegten Messblöcke neu ausgewertet. |
| [Versuchsplanung](../Study/README.md) und [Betrachter](../Simulator/check.py) | Zwölf Aufgabenpaare, 24 H1-Fälle und 288 mögliche Anordnungen in 48 Sechsergruppen geprüft. Die Aufgaben und acht Zusatzbeispiele mit dem portablen Code geprüft. Keine Teilnehmenden, kein Start von SwiftUI. |
| [Website](../Site/test_pages.py) | 25 Tests je Browser bestanden. Chromium 156.0.8078.79 im Prüflauf, Firefox 153.0 und WebKit 26.5 separat. Playwright 1.62.0 und axe-core 4.10.3. Beide Seiten bei 17 Breiten von 320 bis 1.920 Pixeln und 54 weiteren Kombinationen mit größerer Schrift. |
| Daten und Navigation | Export gegen die hinterlegten Werte geprüft. Unter anderem alle 144 Kombinationen aus H1-Fall und Ansicht, Tastaturbedienung, verzögerte und fehlende Daten, Darstellung ohne JavaScript sowie JSON-Download geprüft. Interne Ziele und Quelltextzitate offline geprüft. Der Verweistest ruft externe Literatur nicht ab. |
| Frisches Teilarchiv | `git archive` der Verzeichnisse `Horizon`, `Trio/Sources/Horizon` und `docs` ohne Zugriff auf die Git-Historie entpackt. Alle 14 Website-Dateien einschließlich `.nojekyll` bytegleich. Aufgabenzuordnung, 53 Swift-Tests und 25 Chromium-Tests dort erneut bestanden. Der gesamte historische Vergleich benötigt weiter Git. |

**Ein bestandener Vergleich kann einen unerwünschten Befund bestätigen.** Beispiele sind die in [H12](H12.md) übersehenen Aufrufe, der Informationsverlust bei ausbleibenden Meldungen in [H16](H16.md) und die geringere Genauigkeit der Überschrift bei tatsächlichen Loopfehlern in [H19](H19.md). Die Fallzahlen der verschiedenen Untersuchungen überlappen sich.

## Separater Befund in der unveränderten Referenz

```bash
python3 Horizon/Lab/legacy.py
```

Der [Referenzläufer](../Lab/legacy.py) entpackte die benötigten Originaldateien aus dem fixierten Commit. Er verwendete den Linux-Adapter mit deaktivierter Aufzeichnung neuer Sollwerte. **Exitcode 1.** In GlucoseSmoothing bestanden 28 von 28 Tests, in AlgorithmPackage 233 von 234. Der parametrisierte Test `pipeline output matches golden` meldete in vier von 14 Szenarien Abweichungen in `rate` und dem zugehörigen Zahlenwert in `reason`.

- `autosens-resistance`
- `dynamic-isf-sigmoid`
- `override-active`
- `post-meal-cob-active`

Das entspricht dem [Befund vor Entwicklung des Prototyps](../../DEVELOPMENT_LOG.md#referenztests-unter-linux). Die Sollwerte blieben unverändert. Der separate Prüflauf zählt nicht zu den 36 bestandenen Gruppen. Ein Aufruf mit `--reference` gibt den Fehler weiter.

## Die Hauptzahlen selbst nachrechnen

Im [Datenlabor](../../docs/labor.html#faelle) „48 Fälle als JSON“ wählen. Das folgende Beispiel im Download-Ordner mit Python 3 ausführen. Es benötigt keine Projektbibliothek. Die vom Testtreiber protokollierte Antwort steht in `truth`, zuerst für die temporäre Basalrate, dann für den automatischen Bolus. Sie gibt keine Auskunft über eine körperliche Abgabe.

```python
import json
from pathlib import Path

data = json.loads(Path("trio-horizon-h1.json").read_text(encoding="utf-8"))
rows = data["cases"]
assert len(rows) == 48
for view in ("status", "extended", "extendedWithLog", "horizon"):
    correct = wrong = open_questions = 0
    for row in rows:
        for i, truth in enumerate(row["truth"]):
            answer = row[view][i]
            if view != "horizon":
                group = row["groups"][view]
                options = {r["truth"][i] for r in rows if r["groups"][view] == group}
                assert answer == (next(iter(options)) if len(options) == 1 else None)
            if answer is None:
                open_questions += 1
            elif answer == truth:
                correct += 1
            else:
                wrong += 1
    print(view, correct, wrong, open_questions)
```

| Auswertung | Richtig | Falsch | Offen |
| --- | ---: | ---: | ---: |
| `status` | 64 | 0 | 32 |
| `extended` | 80 | 0 | 16 |
| `extendedWithLog` | 96 | 0 | 0 |
| `horizon` | 96 | 0 | 0 |

Dieses Beispiel wurde mit dem über Chromium heruntergeladenen JSON ausgeführt. Es prüft die Rechnung **unter den mitgelieferten Gruppenzuordnungen**. Deren Herleitung aus den beobachteten Feldern und die gemessenen Antworten erfordern das [Labor](../Lab/README.md). Die drei Vergleichswerte sind Informationsobergrenzen im gewählten Raster. Die Horizon-Antworten stammen aus dem getesteten Programm.

**Gegenprobe mit Fall 46 und 48.** Die erweiterte Sicht lässt beide Fälle zu. Einmal meldet bereits der erste Aufruf Ungewissheit, einmal der zweite. Im zweiten Fall gibt es zuvor eine erfolgreiche Basalrückmeldung. Ein vollständiges Protokoll mit richtig zugeordneter Basal-Logzeile kann die beiden Fälle ebenso trennen wie Horizon. Der Unterschied zur erweiterten Sicht ohne Logzeile betrifft nur Fälle 21 bis 24 und 45 bis 48. [H3a](H3a.md) und [H9](H9.md) untersuchen, wann dieser Gleichstand von der Verfügbarkeit der Meldungen abhängt.

## Was offen bleibt

Keine Typprüfung mit Apple-SDK, kein Xcode-Build, keine Messung der iOS-Laufzeit und keine native Prüfung mit VoiceOver. WebKit unter Linux liefert dafür keinen Ersatz. Auch die Zahl zugestellter oder wahrgenommener Alarme, die tatsächliche Insulinabgabe und klinische Ergebnisse sind unbekannt. Die nächsten aussagekräftigen Schritte sind der [isolierte Simulatoraufbau](../IOS.md) und eine anschließend gemeinsam mit Betroffenen vorbereitete [Untersuchung zu Verständnis und Belastung](../Research/HUMAN_FACTORS.md).
