# Suchauszug vom 25. Dezember 2026

Die acht thematischen Abfragen ergaben 877 abgerufene Datensätze, davon 773 unterschiedliche Schlüssel (DOI, ersatzweise Quelle und ID). Dazu kam eine gezielte Suche zu Trio. Die Trefferlisten überlappen sich. Diese Zahlen beschreiben den Abruf, nicht die Zahl vollständig geprüfter oder eingeschlossener Arbeiten. Gesichtet wurden gezielt passende Titel und Abstracts. Die Auswahl und Einschränkungen stehen in der [Evidenznotiz](EVIDENCE.md).

Die folgende Beispielabfrage lässt sich mit jeder unten aufgeführten Suchzeile wiederholen. Die Trefferzahlen im Index können sich nachträglich ändern.

```bash
curl -fsSG https://www.ebi.ac.uk/europepmc/webservices/rest/search \
  --data-urlencode 'query=TITLE_ABS:("Trio" OR "iAPS" OR "FreeAPS") AND TITLE_ABS:("insulin delivery" OR "openaps" OR "open-source automated" OR "artificial pancreas") AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]' \
  -d 'format=json&pageSize=150&resultType=core'
```

Für die acht Themen wurde pageSize=300 gewählt. Es wurde jeweils nur die erste Seite der Standardsortierung abgerufen. Das begrenzt insbesondere den Überblick über Open Source. Hinzu kamen eine explorative Vorabfrage zu Belastung und Vertrauen sowie die gezielte Quellensuche über Crossref, beide außerhalb der obigen Zählung.

## Vertrauen und Nachvollziehbarkeit

59 von 59 Treffern abgerufen.

```text
TITLE_ABS:("automated insulin delivery" OR "artificial pancreas" OR "hybrid closed loop" OR "closed-loop system") AND TITLE_ABS:(trust OR transparency OR "mental model" OR "sensemaking" OR "automation bias" OR "explainable" OR "mode confusion" OR "situational awareness" OR "understandability") AND TITLE_ABS:diabetes AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

## Erleben und Human Factors

206 von 206 Treffern abgerufen.

```text
TITLE_ABS:("automated insulin delivery" OR "hybrid closed loop" OR "artificial pancreas") AND TITLE_ABS:("qualitative" OR "human factors" OR accessibility OR "alarm fatigue" OR "diabetes distress" OR "patient-reported outcomes") AND TITLE_ABS:diabetes AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

## Open Source

300 von 426 Treffern abgerufen.

```text
TITLE_ABS:("open-source" OR "open source" OR "androidaps" OR "diyaps" OR "do-it-yourself" OR "nightscout") AND TITLE_ABS:("artificial pancreas" OR "automated insulin delivery" OR "closed loop" OR "insulin delivery") AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

## Fehler und Unterbrechungen

103 von 103 Treffern abgerufen.

```text
TITLE_ABS:("insulin pump" OR "automated insulin delivery" OR "hybrid closed loop") AND TITLE_ABS:("failure modes" OR "safety" OR "communication" OR "adverse events" OR "errors") AND TITLE_ABS:("user interface" OR "usability" OR "interruption" OR "disconnect" OR "malfunction" OR "consensus" OR "human factors" OR "communication" OR "uncertainty") AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

## Zugänglichkeit

43 von 43 Treffern abgerufen.

```text
TITLE_ABS:("insulin pump" OR "automated insulin delivery" OR "diabetes technology") AND TITLE_ABS:(blindness OR accessibility OR "low vision" OR "visual impairment" OR disability OR "visually impaired") AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

## Prognosen und Datenlücken

16 von 16 Treffern abgerufen.

```text
TITLE_ABS:("continuous glucose monitoring" OR "blood glucose prediction") AND TITLE_ABS:("prediction intervals" OR conformal OR "uncertainty quantification" OR "forecast uncertainty" OR "prediction uncertainty" OR "missing data") AND TITLE_ABS:("type 1" OR t1d) AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

## Alarme

81 von 81 Treffern abgerufen.

```text
TITLE_ABS:(alarm OR alert OR alarms OR "alarm fatigue") AND TITLE_ABS:("automated insulin delivery" OR "continuous glucose monitoring" OR "insulin pump") AND TITLE_ABS:(burden OR fatigue OR qualitative OR "sleep" OR "unnecessary") AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

## Konsens und Übersichten

69 von 69 Treffern abgerufen.

```text
TITLE:("automated insulin delivery" OR "diabetes technology") AND TITLE:(recommendations OR consensus OR "standards of care" OR guidelines OR "systematic review") AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

## Trio, iAPS und FreeAPS

7 von 7 Treffern abgerufen.

```text
TITLE_ABS:("Trio" OR "iAPS" OR "FreeAPS") AND TITLE_ABS:("insulin delivery" OR "openaps" OR "open-source automated" OR "artificial pancreas") AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

## Nachsuche nach H12

Ergänzend am 25. Dezember 2026. Gleicher Abruf über Europe PMC mit resultType=core, pageSize=300 und demselben Datumsfenster. Drei Treffer zur ersten und 36 zur zweiten Abfrage. Diese Zahlen sind separat und werden wegen Überschneidungen nicht zu den früheren Anfragen addiert. Viele Treffer der zweiten Suche betrafen z. B. Kostenmodelle oder absichtliches Abkoppeln bei Sport. Die Auswahl für die [Evidenznotiz](EVIDENCE.md) stützt sich auf die Relevanz für Beobachtbarkeit, Interpretation oder Belastung. Keine systematische Vollsichtung.

```text
TITLE_ABS:("insulin pump" OR "automated insulin delivery") AND TITLE_ABS:("MAUDE" OR "cause of failure" OR "adverse event narrative" OR "use errors" OR "uncertain delivery" OR "unexpected bolus" OR "confirmed delivery" OR "delivery confirmation") AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
TITLE_ABS:("insulin pump" OR "automated insulin delivery" OR "hybrid closed loop") AND TITLE_ABS:("disconnection" OR "connectivity loss" OR "communication failure" OR "connection loss" OR "lost connection" OR "uncertainty" OR "trust repair" OR "status display") AND TITLE_ABS:(diabetes OR insulin) AND FIRST_PDATE:[2016-01-01 TO 2026-12-25]
```

Ergänzender Abruf bei Crossref über `/works`, Parameter `query.bibliographic`, je 15 Treffer angefordert.

```text
runtime verification partial observations gaps loss uncertainty missing events trace monitoring
diagnosability discrete event systems intermittent loss of observations robust diagnosability
first order carryover effects Williams experimental designs balanced estimation residual effects crossover 1949
insulin pump adverse events failure communication patient confusion delivery infusion human factors perception
```

Für die methodischen Arbeiten wurden der bei Crossref vorhandene Abstract zu Williams und der über OpenAlex verfügbare Abstract zu Oliveira et al. verwendet. Treffer ohne inhaltlich prüfbaren Text wurden nicht als Beleg aufgenommen. Die FDA-Mitteilung wurde über das Literaturverzeichnis von Brandão et al. gefunden und auf der Behördenseite geprüft. Weitere Primärtexte und Übertragungsgrenzen stehen jeweils im Literaturvermerk.
