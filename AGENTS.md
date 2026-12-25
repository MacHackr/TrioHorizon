# Trio Horizon

Trio Horizon ist eine eigenständige experimentelle Variante von Trio. Die verbindliche Ausgangsbasis ist [Trio v1.1.0 „Frosty“](https://github.com/nightscout/Trio/releases/tag/v1.1.0) mit Commit `3491b2b12894cabc5701f9b036be00e25c685485`.

## Git-Grenzen

- `nightscout/Trio` ist ausschließlich eine Lesequelle. Niemals dorthin pushen, dort Änderungen vornehmen oder Pull Requests eröffnen. Das gilt auch für Automatisierungen und Pull Requests aus einem Fork.
- `baseline/v1.1.0` bleibt exakt auf dem oben genannten Commit. Keine Commits, Merges, Rebases oder Verschiebungen auf diesem Branch. Auch bei einer neuen offiziellen Version bleibt diese Referenz erhalten.
- Entwickle auf `custom/development` in `MacHackr/TrioHorizon`. Lass `main` unverändert. Prüfe vor jedem Push das tatsächliche Ziel von `origin` mit `git remote get-url --push origin`. Pushe nur den ausdrücklich vorgesehenen Branch und verwende keinen Force-Push.

## Beginn einer Arbeitssitzung

Lies die jüngsten Einträge in [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md). Prüfe Branch, lokale Änderungen, Referenz und Submodule im vorhandenen Checkout.

```bash
git status --short --branch
git branch -vv
git rev-parse baseline/v1.1.0
git merge-base --is-ancestor baseline/v1.1.0 HEAD
git submodule status --recursive
```

In einer neuen Cloud-Aufgabe kann der lokale Branch `work` heißen. Prüfe bei fehlenden Branches zuerst die beiden gleichnamigen Branches auf `origin`. Hole sie gezielt und prüfe den vollständigen Referenz-Hash. Wechsle bei sauberem Arbeitsbaum auf `custom/development`. Sichere vorhandene Arbeiten und kläre abweichende Historien, bevor du fortfährst. Nutze den vorhandenen Checkout. Erstelle einen weiteren Worktree nur auf ausdrücklichen Wunsch.

## Änderungen und Zwischenstände

- Halte jeden fachlich abgeschlossenen Schritt in einem eigenen, nachvollziehbaren Commit fest. Prüfe die ausgewählten Dateien mit `git diff --cached` und `git diff --cached --check`. Bewahre fremde Änderungen.
- Pushe jeden solchen Commit unmittelbar nach dem Commit auf `custom/development`. Prüfe vorab den aktiven Branch und alle Push-Ziele mit `git remote get-url --push --all origin`. Einziges vorgesehenes Ziel ist `https://github.com/MacHackr/TrioHorizon.git`. Verwende `git push --no-follow-tags origin HEAD:refs/heads/custom/development`. Bei einem Fehler erst den Stand abgleichen und sicher nachholen. Keine Änderungen anderer Branches oder Tags.
- Ergänze das Entwicklungsprotokoll im selben Commit um Datum, Ziel, Entscheidungen, betroffene Bereiche, Tests mit Ergebnissen und offene Punkte. Verweise bei Bedarf auf frühere Commits. Mit `git log --oneline -- DEVELOPMENT_LOG.md` lassen sich Einträge ihren Commits zuordnen.
- Dokumentiere für Änderungen an Dosierung, Glukoseverarbeitung oder Pumpensteuerung das erwartete Verhalten und prüfe Grenzfälle mit synthetischen Daten. Erfasse Abweichungen zur Basis. Ändere Referenzwerte nur mit fachlicher Begründung und gesonderter Prüfung.
- Halte Zugangsdaten, Signaturmaterial, persönliche Gesundheitsdaten und lokale Testausgaben aus Git heraus. Beachte für Unterverzeichnisse und Submodule die dort geltenden Anweisungen.

## Tests

Die [Testanleitung und die Ergebnisse der Ausgangsbasis](DEVELOPMENT_LOG.md#referenztests-unter-linux) dienen zum Vergleich. Führe für Änderungen die betroffenen Tests aus. Trenne bekannte Abweichungen, neue Fehler, übersprungene und nicht ausführbare Tests im Bericht. Die iOS- und watchOS-Ziele erfordern macOS und Xcode. Pakettests unter Linux erlauben keine Aussage über den Betrieb mit realen Geräten.

## Forschungsarbeit fortsetzen

- Beginne mit [Projektüberblick](Horizon/README.md), [Entscheidungen](Horizon/Research/DECISIONS.md) und [Risiken](Horizon/Research/SAFETY.md). Arbeite am Prototyp mit synthetischen Daten. Der Schalter `TRIO_HORIZON` bleibt im Normalbetrieb aus. Den Geräteschutz erhalten. Die Untersuchung beobachtet Aufrufe, gibt keine Therapieempfehlung und verändert weder Dosierung noch Alarme.
- Starte im Repository-Stamm mit `python3 Horizon/verify.py --quick`. Für den gesamten Vergleich `python3 Horizon/verify.py --release --web --links`. [Voraussetzungen und Einzelbefehle](Horizon/Lab/README.md) beachten. `--reference` prüft zusätzlich die Originalpakete und gibt bei den bekannten Abweichungen einen Fehler zurück.
- Prüfe fachliche Änderungen zuerst gegen die archivierten Fälle und Gegenbeispiele. Laborbefunde, Hypothesen und klinische Fragen trennen. Neue Annahmen vor der Messung dokumentieren. Ergebnisdateien nur nach Prüfung der Ursache erneuern. Keine automatischen Neuschreibungen von Referenzwerten.
- Die [Website](Horizon/Site/README.md) liegt unter `docs/`. Daten über `Horizon/Site/export.py` aus den Versuchen ableiten. Relative URLs und lokale Assets erhalten. Die Vorbereitung für Pages umfasst keine Freigabe zur Veröffentlichung.
