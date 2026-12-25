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
