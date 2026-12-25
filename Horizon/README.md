# Trio Horizon

**Was weiß die App, wenn ich nach einer Unterbrechung zurückkomme?** Eine Berechnung kann erfolgreich enden, ohne dass Trio einen automatischen Pumpenaufruf ausführt. Eine spätere erfolgreiche Berechnung kann außerdem auf einen älteren Versuch mit ungewisser Rückmeldung folgen. Horizon erprobt, wie sich das auf Wunsch verständlich auseinanderhalten lässt.

**Forschung mit synthetischen Daten. Keine klinische Validierung.** Der Prototyp beobachtet die Softwaregrenze zum Pumpentreiber. Kein Aufrufstatus beweist oder widerlegt eine Insulinabgabe. Die Auswertung eignet sich weder zur Behandlung noch als Alarmhistorie. [Bekannte Risiken und Abbruchkriterien](Research/SAFETY.md)

## Ausprobieren

Die [Projektwebsite](../docs/index.html) und das [Datenlabor](../docs/labor.html) sind vollständig im Repository. Für eine lokale Ansicht auf einem Rechner mit Python im Stammverzeichnis starten.

```bash
python3 -m http.server 4193 --bind 127.0.0.1 --directory docs
```

1. In der [Demo](http://127.0.0.1:4193/index.html#demo) zwischen einem Fehler beim Basalaufruf und einem Fehler beim Bolusaufruf wechseln. Den Ablauf schrittweise ansehen. Was bleibt im bisherigen Status gleich?
2. Im [Labor](http://127.0.0.1:4193/labor.html#faelle) Fall 48 überprüfen. Zwischen den drei Informationsständen wechseln. Ein vollständig zugeordnetes bestehendes Protokoll kann einen Teil der neuen Beobachtung ersetzen.
3. [Beobachtungen entfernen](http://127.0.0.1:4193/labor.html#belege) und die Annahme zur Fehlerquelle wechseln. Danach [dieselben Störungen vor und nach der Änderung](http://127.0.0.1:4193/labor.html#zweige) vergleichen.
4. In [Fall 48 mit fehlenden Meldungen](http://127.0.0.1:4193/labor.html#hinweis) den späteren Bericht abwählen. Die Testantwort hat sich nicht geändert. Was zeigt die Anzeige bei fehlendem Abschluss?
5. In der [Zeitansicht](http://127.0.0.1:4193/labor.html#zeitbezug) dreimal „Nächste Änderung“ wählen. Wann wechseln Titel, Ringfarbe und Text für die Sprachausgabe? Dann den vorigen Erfolg abwählen und vergleichen. Den lokalen Server mit Strg+C beenden.

Die [Anleitung für GitHub Pages](Site/README.md) beschreibt die Auslieferung von `custom/development` aus dem Ordner `/docs`. Es gibt keinen Veröffentlichungsschritt im Prüflauf. Für die spätere native Sichtprüfung ist ein [isolierter iOS-Betrachter](IOS.md) mit denselben Swift-Anzeigebausteinen vorbereitet.

## Was haben wir gemessen?

Zwei Fragen je Lauf. Wie endete der Aufruf für die temporäre Basalrate? Wie endete der Aufruf für den automatischen Bolus? Ein synthetischer Testtreiber protokolliert die tatsächlich erreichten Aufrufe unabhängig von der Anzeige. Die Nenner bezeichnen **Aufruffragen in einem absichtlich konstruierten Testfeld**. Es handelt sich weder um Personen noch um Glukoseergebnisse.

| Informationsstand nach Abschluss | H1 · 48 Läufe | H5 · 56 Läufe ohne vorherige Zeile |
| --- | ---: | ---: |
| Eingaben der bisherigen Statusansicht, modelliert | 64 von 96 | 28 von 112 |
| Zusätzlich Plan, Pause, Zeilen und Gesamtergebnis | 80 von 96 | 48 von 112 |
| Dazu eine lückenlose, korrekt zugeordnete Basal-Infozeile aus Trio | 96 von 96 | 112 von 112 |
| Horizon mit vollständiger Beobachtung | 96 von 96 | 112 von 112 |

Gezählt sind eindeutige richtige Antworten. In diesen Vergleichen blieben die übrigen Antworten offen. Die ersten drei Zeilen sind nachträgliche Informationsobergrenzen im jeweiligen Raster. Die letzte Zeile ist die Ausgabe des getesteten Codes. H1 enthält auch synthetische Planformen, H5 führt die Szenarioberechnung des Releases aus. Die Versuche ersetzen Teile der App durch Testkomponenten.

**Wichtigster Einwand.** Bei den beiden Abschlussfragen herrscht Gleichstand mit der stärksten einfacheren Alternative. Über die erweiterten Daten allein hinaus entsteht in H1 ein Unterschied nur in acht Fehlerfällen mit zwei möglichen Aufrufen. Die weitergehende Forschung betrifft das Warten auf eine Antwort, die Zuordnung zur Berechnung, den Rückblick und die Grenzen unvollständiger Information. Eine bessere Verständlichkeit oder Entlastung im Alltag wurde nicht nachgewiesen.

## Weg durch die Forschung

[Analyse des Releases](Research/BASELINE.md) · [Treiber](Research/DRIVERS.md) · [Wissenschaftliche Evidenz](Research/EVIDENCE.md) · [Suchweg](Research/SEARCH.md) · [Priorisierung und Architekturentscheidungen](Research/DECISIONS.md) · [Vergleichsplan](Research/PROTOCOL.md)

| Untersuchung | Was für die Fortsetzung zählt |
| --- | --- |
| [H1 · Aufrufantworten](Results/H1.md) | 102 Fälle pro Programm einschließlich 48 Primärfällen. Die erste Fassung übersah einen späteren Datensatzwechsel. |
| [H2 · Zeilenidentität](Results/H2.md) | Erstellen, Lesen und spätere Markierung getrennt. Auch Objektkennungen mit gleicher UUID können sich unterscheiden. |
| [H3a · Alternativen und Verlauf](Results/H3a.md) | Ein zusätzlicher Hinweis kann genügen. Nach zwölf Folgeläufen ist der erste Eintrag verdrängt. |
| [H3b · Beschädigte Folgen](Results/H3b.md) | 7.672 Teilfolgen geprüft. Durchgehende Nummern schützen nicht gegen sechs gültig aussehende Ersetzungen. |
| [H4 · Getrennte Signale](Results/H4.md) | Meldungen ohne sichere Aufrufkennung bleiben getrennt. Ein allgemeiner Fehler lässt die Abgabe offen. |
| [H5 · Verbundene Berechnung](Results/H5.md) | 70 Fälle einschließlich Vorläufen. 100 Vergleiche der Aufrufargumente je Programm mit der tatsächlichen Swift-Ausgabe. |
| [H6 · Unterbrechung](Results/H6.md) | 68 gezielt angehaltene Rückgaben. In sechs Beispielen folgte nach gesetztem Task-Abbruchflag noch der zweite Aufruf. |
| [H7 · Verzögerte Ansicht](Results/H7.md) | Im Extremversuch eine statt 6.848 wartender Übergaben. Kurze Zwischenstände können entfallen. |
| [H8 · Alarmanforderungen](Results/H8.md) | 449 Fälle, 227 gleiche Anforderungen je Programm. Eine Alarmanforderung sagt nichts über die Zustellung aus. |
| [H9 · Vorhandene Diagnosedaten](Results/H9.md) | Drei Meldungsarten reichen in einem Modell mit höchstens einer fehlenden oder zusätzlichen Zeile. Bei beidem zugleich bleiben Fragen offen. |
| [H10 · Ausfall vor Nummerierung](Results/H10.md) | Zweig und beobachteter Aufruf werden abgeglichen. Gemeinsamer Verlust bleibt möglich. |
| [H11 · Mehrere Erklärungen](Results/H11.md) | Zwei Schlussregeln auf 192 Beobachtungen geprüft. Ein verborgenes Ereignis kann den Fehlerort verändern. |
| [H12 · Direkter Fehlerbeleg](Results/H12.md) | Keine falschen Fehlerorte unter den geprüften Auslassungen. In 14 von 90 gezielt gestörten H1-Läufen übersah die damalige Fassung dennoch Aufrufe. Falsche Belege können täuschen. |
| [H13 · Benachrichtigungsplanung](Results/H13.md) | Zwei verschiedene Fehler können dieselbe Alarmkennung tragen. In 36 von 160 gezielt konstruierten Paaren gab es für die zweite Anforderung keinen neuen Planungsaufruf. Weder Zustellung noch Wahrnehmung geprüft. |
| [H14 · Überspringen belegen](Results/H14.md) | Im selben H1-Versuch mit 90 verdeckten Aufrufen zog die nächste Fassung alle 180 Antworten zurück. Kein falscher Ausschluss in dieser Gruppe. Eine erfundene Negativmeldung kann weiterhin täuschen. |
| [H15 · Abschluss](Results/H15.md) | Ein gemeinsam mit der Gültigkeit übermittelter Abschluss verhindert im Versuch falsche Antworten. Bei seinem Entzug geht auch die Ungewissheit verloren. |
| [H16 · Hinweis erhalten](Results/H16.md) | Bei fehlendem Abschluss und intakter Nachbearbeitung blieben in einer H1-Störgruppe 384 von 384 Hinweisen ohne Zuordnung erhalten. Bei Verlust beider Nachrichten fehlen die Hinweise. |
| [H17 · Gerätehinweis im Ringtext](Results/H17.md) | In sechs gezielten Paaren je Sprache wechselte die Ringfarbe im offenen Modus bei zuvor identischem Text. Ein Zusatz für Deutsch und Englisch trennte alle sechs Paare. Die tatsächliche Sprachausgabe ist ungeprüft. |
| [H18 · Zeitpunkt der Statusmeldung](Results/H18.md) | Bei acht simulierten Aufruffehlern mit vorherigem Erfolg enthielt der Ringtext nach 60 Sekunden noch „Loop läuft normal“. Die Fehlerangabe im Statusblatt ist davon getrennt. |
| [H19 · Herkunft der Fehlermeldung](Results/H19.md) | In 120 konstruierten Fällen ohne fehlgeschlagenen Loop nannte die rote Überschrift einen Loopfehler. Die neue Formulierung vermeidet die Festlegung, auch in den 60 Fällen mit tatsächlichem Loopfehler. Der vollständige Fehlertext blieb erhalten. |

Die Messreihen überschneiden sich. Fallzahlen nicht addieren und keine Häufigkeiten im Alltag ableiten. Die Berichte verlinken Daten und Programme. Ältere negative Befunde bleiben in der Entwicklungshistorie nachvollziehbar.

## Architektur und Prüfung

Der [Prüfbericht vom 25. Dezember 2026](Results/VERIFICATION.md) trennt bestandene, fehlgeschlagene und übersprungene Tests. Er enthält eine kurze Python-Anleitung, um die Hauptzahlen aus dem JSON-Download der Website nachzurechnen.

- **Referenz** ist [Trio 1.1.0 „Frosty“](https://github.com/MacHackr/TrioHorizon/tree/3491b2b12894cabc5701f9b036be00e25c685485), festgehalten auf `baseline/v1.1.0`. Eigenständige Entwicklung auf `custom/development` in `MacHackr/TrioHorizon`. [Git-Regeln](../AGENTS.md) und [chronologisches Protokoll](../DEVELOPMENT_LOG.md).
- **App** mit standardmäßig deaktiviertem `TRIO_HORIZON`. Beobachtung von Erstellung, Aufruf, Rückruf und Nachbearbeitung innerhalb des jeweiligen Laufs. [Swift-Kern](../Trio/Sources/Horizon/Core/) und [SwiftUI-Ansicht](../Trio/Sources/Horizon/HorizonLoopPanel.swift) verwenden eine begrenzte Sitzungshistorie. Kein Eingriff in Dosierregeln, Entscheidungsschwellen oder Alarmregeln. Der Prototyp führt zusätzlichen Code aus. Sein Zeitverhalten im vollständigen Programm ist offen.
- **Labor** mit Git, Python ab 3.10 und Swift 6.2. Die [Testanleitung](Lab/README.md) beschreibt die benötigte Historie, Submodule und zusätzlichen [Webwerkzeuge](Site/README.md). Der Swift-Pakettest verwendet über einen relativen Symlink dieselben Kernquellen wie die App.

```bash
python3 Horizon/verify.py --quick
python3 Horizon/verify.py --release --web --links
```

Die Ausgaben liegen unter `build/horizon/verify/`. Der separate Lauf `python3 Horizon/verify.py --quick --reference` prüft zusätzlich die ursprünglichen Pakete. Unter Linux bestanden 28 von 28 Glättungstests und 233 von 234 Algorithmustests. **Ein parametrisierter Test schlägt in vier Szenarien fehl.** Der Lauf meldet das mit Exitcode 1. [Befund und Einordnung](../DEVELOPMENT_LOG.md#referenztests-unter-linux). Die Referenzwerte bleiben unverändert.

## Was als Nächstes zählt

1. Den [Xcode- und Simulatorplan](IOS.md) auf macOS durchführen, einschließlich großer Schrift, VoiceOver, Unterbrechungen, Datenschutz und Auswirkungen der zusätzlichen Arbeit am Fehlerrückruf. Auf Linux wurden weder eine iOS-App ausgeführt noch ein Gerät oder Funkverkehr geprüft.
2. Begriffe und Aufgaben gemeinsam mit Menschen mit Typ-1-Diabetes entwickeln. [Vorbereitete Untersuchung](Research/HUMAN_FACTORS.md) mit zwölf synthetischen Aufgaben und einer kompakten Vergleichsansicht. Es wurden keine Personen einbezogen. Besonders falsche Sicherheit und zusätzlichen Kontrollaufwand prüfen.
3. Erst bei nachvollziehbarem Zusatznutzen eine umfangreichere Ansicht verfolgen. Eine einfachere Lösung, die genauso gut verstanden wird, hätte Vorrang. Die verbleibenden [Sicherheitsfragen](Research/SAFETY.md) sind unabhängig davon offen.

Geänderte Fassung vom 25. Dezember 2026 unter [AGPL-3.0-or-later](../LICENSE.txt). [Urheberhinweise](../NOTICE.md) und [Lizenzen der Webinhalte](Site/README.md).
