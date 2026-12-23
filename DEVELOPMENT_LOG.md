# Entwicklungsprotokoll für TrioHorizon

Dieses Protokoll begleitet die experimentelle Variante auf `custom/development`. Neue Einträge werden chronologisch angehängt. Die [Arbeitsregeln](AGENTS.md) gelten für alle weiteren Zwischenstände.

## 2026-12-23 · Ausgangsbasis festgelegt

Ziel ist eine eigenständige Entwicklung mit einer unveränderlichen Vergleichsbasis. Der offizielle [Release v1.1.0 „Frosty“](https://github.com/nightscout/Trio/releases/tag/v1.1.0) wurde über den Git-Tag geprüft.

```bash
git ls-remote https://github.com/nightscout/Trio.git refs/tags/v1.1.0
git rev-parse baseline/v1.1.0
```

Beide Referenzen ergeben `3491b2b12894cabc5701f9b036be00e25c685485`. Bei der Einrichtung zeigte auch `MacHackr/TrioHorizon` auf `main` auf diesen Stand. Alle 17 Submodule entsprachen den im Release festgelegten Commits.

| Branch | Zweck |
| --- | --- |
| `baseline/v1.1.0` | Unveränderter Release einschließlich der originalen Submodulverweise |
| `custom/development` | Von der Referenz abgezweigt für Projektregeln, Protokoll und experimentelle Entwicklung |

Der erste Zwischenstand fügt nur diese beiden Markdown-Dateien hinzu. Der Vergleich mit `git diff --stat baseline/v1.1.0...HEAD` zeigt künftig die Änderungen der Variante. Das einzige eingerichtete Remote ist `origin` für `MacHackr/TrioHorizon`.

### Referenztests unter Linux

Vor der ersten Änderung liefen beide Swift-Pakete mit Swift 6.2.3 auf Debian 13 (x86_64). Alle 28 Tests von `GlucoseSmoothing` bestanden. In `AlgorithmPackage` bestanden 233 von 234 Tests. Der Vergleich mit den gespeicherten Referenzwerten schlug in vier Szenarien fehl. Kein Test wurde übersprungen.
