# Entscheidungen für Trio Horizon

## 01 · Forschungsrichtung

Stand vor der Implementierung. Die [Quellcodeanalyse](BASELINE.md) liefert unterscheidbare technische Fragestellungen. Die [Literatur](EVIDENCE.md) liefert Gründe, sie zu untersuchen. Für keines der Konzepte ist eine Entlastung durch unsere konkrete Umsetzung nachgewiesen.

### Auswahl

Die Einschätzungen beziehen sich auf das jetzige Projekt. „Sicherheit“ meint die Möglichkeit, Schaden und irreführende Aussagen im Experiment zu begrenzen. „Nachweis“ meint die Prüfbarkeit der unmittelbaren technischen Wirkung. Die ordinalen Einschätzungen sind begründete Designurteile. Es gibt keine erfundene Gesamtnote.

| Kandidat | Nutzenpotenzial | Plausibilität | Neuheit | Sicherheit | Machbarkeit | Perspektive | Nachweis |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Automatische, situationsabhängige Anpassung der Dosis | hoch | mittel | mittel | gering | gering | hoch | gering |
| Personalisierte Vorhersageintervalle aus historischen Abweichungen | hoch | mittel | mittel | mittel | mittel | hoch | mittel |
| Zusammenlegen und Zurückhalten ähnlicher Alarme | hoch | mittel | gering | gering | mittel | mittel | gering |
| Freie Textzusammenfassung des Algorithmus durch ein Sprachmodell | mittel | gering | gering | gering | hoch | mittel | gering |
| Erneute Auswertung des vorhandenen Erfolgskennzeichens zusammen mit Zeit und Plan | mittel | hoch | gering | mittel | hoch | mittel | hoch |
| Getrenntes, kausal zugeordnetes Protokoll automatischer Aufrufe mit erkennbaren Wissensgrenzen | hoch | hoch | mittel bis hoch | hoch bei Isolation | hoch | hoch | hoch |

**Auswahl.** Ein Mensch soll nach einer Unterbrechung nachvollziehen können, wie weit die Automatik kam, welcher Schritt unklar blieb und ob ein späterer Lauf etwas darüber aussagt. Die Innovation ist die Verbindung aus einem direkten Beleg pro Schritt, bewusster Enthaltung und einer auch nach mehreren Durchläufen nachvollziehbaren Kurzansicht. Die Einzeltechniken sind aus anderen Gebieten bekannt. Es wird keine weltweite Erstentwicklung behauptet.

**Bewusst zurückgestellt.** Für eine veränderte Dosisregel fehlen hier validierte physiologische Modelle, Hardwareprüfung und klinische Bewertung. Eine Prognose lernt in einem geregelten System auch die Reaktion auf die Prognose mit. Ohne repräsentative, zeitlich getrennte Verläufe und Prüfung von Datenlücken wäre eine Prozentangabe zur Sicherheit irreführend. Alarmunterdrückung könnte Dringliches verstecken. Ein Sprachmodell kann fehlende Beobachtungen nicht ergänzen und macht aus technischen Lücken leicht scheinbar plausible Erklärungen. Die einfache Kombination vorhandener Felder bleibt als ernsthafte Vergleichsbedingung erhalten.

## 02 · Was das Protokoll zeigen darf

- Geltungsbereich ist ein gestarteter regulärer Loop der aktuellen App-Sitzung. Ein manuell angeforderter Loop gehört dazu. Ein separater manueller Bolus, eine Simulation oder ein abgewiesener Start gehören nicht dazu.
- Ein eindeutiger Lauf verbindet die Beobachtungen. Die zugehörige Berechnung wird anhand ihrer tatsächlichen Datensatz-ID geprüft. Zeitnähe dient nicht als Ersatz. Algorithmuswerte, Insulinmengen, persönliche Kennungen und unstrukturierte Fehlertexte müssen nicht in die Spur.
- Jeder der beiden automatischen Aufrufe hat ein eigenes Ergebnis. Vor einem abgeschlossenen Versuch gibt es keinen sicheren Schluss „nicht aufgerufen“. Der Beginn ist keine Bestätigung. Nach einem Fehler bleibt die tatsächliche Abgabe offen. Ein regulärer Treiberrückruf ist ebenfalls kein Beleg dafür, dass Insulin im Körper angekommen ist.
- Bei widersprüchlichen, unvollständigen oder unplausibel geordneten Beobachtungen sinkt die Aussagekraft. Ein späterer Erfolg überschreibt keinen älteren unklaren Ausgang. Umgekehrt darf ein historischer Hinweis nicht so aussehen, als läge jetzt eine neue Störung vor.
- Die Oberfläche wird auf Wunsch in der Loop-Statusansicht geöffnet, mit kurzer Zusammenfassung und Details. Keine zusätzliche Warnung, Therapieempfehlung, Bestätigungsschaltfläche, Kopie an Dritte oder Änderung des Alarm- und Steuerpfads. Die Forschungserweiterung bleibt in regulären Builds ausgeschaltet. Selbst in Forschungsbuilds ist sie nur für isolierte Versuche mit synthetischen Daten vorgesehen.
- Der Arbeitsspeicher wird begrenzt. Ein Neustart bedeutet fehlende Beobachtung. Die Anzeige nennt ihre Grenzen. Das ist eine bewusste Abwägung zwischen Rückblick, Datenschutz und dem Risiko, alte Ereignisse als aktuell zu lesen.

## 03 · Maßstab

Ein Verfahren, das immer „unbekannt“ sagt, kann leicht wenige falsche Behauptungen erzeugen. Deshalb werden sowohl unbelegte Aussagen als auch beantwortbare Fragen gemessen. Der Vergleich muss auch den ungestörten Fall enthalten, in dem das Bestehende ausreicht. Aus technischer Zuordnung darf weder ein Gewinn an Lebensqualität noch eine Senkung medizinischer Risiken abgeleitet werden. Für diese Fragen sind eigene Studien nötig.

## 04 · Zuordnung nach Freigabe des Loops

Der erste Beobachter verglich die berechnete und die zur Ausführung gelesene UUID. In H1 blieb ein Wechsel beim nachträglichen Markieren unsichtbar. Nun begleitet ein zweiter, separat gebundener Task-Kontext den Aufruf von `finalizeLoop`. Er bleibt dem ursprünglichen Lauf zugeordnet, auch wenn dessen Sperre bereits frei ist. Ein Rückgriff auf „letzter Lauf“ würde genau das untersuchte Problem wiederholen.

Bis zur Rückkehr bleiben die neue UUID und gegebenenfalls die unveränderliche Lese-Objektkennung kurz lokal im Beobachter. An der Grenze zu Core Data wird der Beobachter vor dem Wechsel in den Kontext erfasst. Kein zusätzlicher Abruf, kein Halten eines verwalteten Objekts, kein Warten auf die Ansicht. Der Vergleich der Objektkennungen ergänzt die UUID-Prüfung bei kopierter UUID. Nach der Rückkehr werden beide Kennungen freigegeben. Die Zeit der Ausführung und der Speicherbedarf auf iOS sind noch nicht vermessen. Die Grenzen beschreibt [H2](../Results/H2.md).

## 05 · Warum nach dem Gleichstand weiterforschen?

Für ausschließlich abgeschlossene Aufruffragen mit einem sicher bekannten Plan ist der kompaktere Ansatz aus [H3a](../Results/H3a.md) ausreichend. Die bestehende Logzeile verdient als Diagnosequelle Beachtung. Eine produktive Funktion allein für diesen Endpunkt rechtfertigt den zusätzlichen Beobachter nicht. Der Forschungsprototyp bleibt für die weitergehenden Fragen interessant. Er kann bereits während des Wartens die offene Rückkehr darstellen, nachträglich zwei Speicherzugriffe vergleichen und eine begrenzte Historie ohne Auslesen umfassender Diagnoseprotokolle anbieten. Diese Fähigkeiten werden separat überprüft. Eine künftige Vergleichsstudie soll die vereinfachte Alternative ausdrücklich enthalten.

## 06 · Auf Wunsch gruppieren, Ungewissheit einzeln zeigen

Der letzte beobachtete Versuch bleibt separat. Der Rückblick öffnet sich auf Wunsch, zunächst in zeitlicher Reihenfolge. Eine zusätzliche Option bündelt benachbarte Wiederholungen mit identischen Rückmeldungen. Eine Gruppe sagt nichts über gleiche Mengen oder gleiche Berechnungen aus. Jeder Datensatz bleibt einzeln erreichbar. Die Entscheidung gilt nur für die Ansicht, der Sitzungsspeicher ändert sich dabei nicht.

Voraussetzungen sind aufeinanderfolgende Laufnummern, streng steigende Startzeit, derselbe Abschlusstyp und identische Aufrufergebnisse. Bei automatischer Ausführung müssen die Kennungen beim Lesen und Markieren übereinstimmen. Reine Berechnungen ohne beobachtete Markierung dürfen ebenfalls zusammengefasst werden. Pausen, manuelle Sperren, Fehler, fehlende Antworten, abweichende Kennungen und verdrängte Läufe werden nicht zusammengezogen. Bei rückwärts laufender Uhr entfällt die Gruppierung für die Sitzung.

Die [Swift-Tests](../Tests/HorizonCoreTests/HorizonOverviewTests.swift) prüfen die 256 geordneten Paare aus 16 synthetischen Mustern jeweils vor einem separaten jüngsten Lauf. Nur die fünf erwarteten identischen Routinepaare werden gebündelt. Die ursprüngliche Reihenfolge und der Inhalt bleiben nach dem Aufklappen erhalten. Ein früherer ungewisser Versuch vor elf Wiederholungen bleibt als Einzeleintrag sichtbar. Der zwölfte nachfolgende Lauf verdrängt ihn wie in H3a. Keine Messung der empfundenen Belastung oder des Zeitgewinns.

Die Texte für die Simulatoransicht und die Demonstration werden als reine Swift-Funktionen getestet. Deutsch richtet sich nach der Sprache der Ansicht. Für andere Sprachen ist Englisch die vorläufige Rückfallsprache. Es gibt keine Übersetzung durch einen Netzwerkdienst. Die Verständlichkeit der Fachbegriffe und Übersetzungen muss mit Nutzenden geprüft werden.

## 07 · Fehlerort, ungewisse Abgabe und getrennte Quellen

Durch die [Treiberprüfung](DRIVERS.md) wurde deutlich, dass die wörtliche Kategorie eines Aufruffehlers zu wenig über den physischen Ausgang sagt. Der Text nennt bei jedem allgemeinen Fehler die offene Abgabe. Nur ein direktes `uncertainDelivery` am Aufruf oder seine einfache App-Verpackung gilt als ausdrückliche Ungewissheit dieses Aufrufs. Separat eingehende Meldungen über den Delegate und das Statusflag bleiben in einem eigenen, auf zwei Quellen begrenzten Sitzungsspeicher. Er hat keinen Zugriff auf die Änderung von Aufrufdaten. Die Anzeige nennt nur den letzten Empfang je Quelle. Keine Diagnose aus der Anzahl, kein automatisches Zuordnen nach Zeit und kein Rückschluss auf einen inzwischen geklärten Ausgang. Die Grenzen dokumentiert [H4](../Results/H4.md).

## 08 · Qualität der Spur von der Zuordnung trennen

Im ersten Entwurf löschte ein Widerspruch alle Aussagen des Datensatzes. Das verhinderte eine ungerechtfertigte Zuordnung, ließ aber auch einen bereits empfangenen Hinweis auf Ungewissheit verschwinden. Der neue Entwurf merkt sich unabhängig von den Aufrufantworten, ob in der Spur überhaupt ein solcher Hinweis einging. Bei beschädigter Reihenfolge werden weiterhin beide Aufrufantworten zurückgezogen. Erkennbar bleibt nur ein **unbestätigter Hinweis**. Die betroffene Spur kann gefälschte, widersprüchliche oder falsch zugeordnete Eingänge enthalten. Weder der Treiber noch ein bestimmter Aufruf werden als gesicherte Quelle dargestellt.

Die Übersicht fasst höchstens einen Punkt zur früheren Historie in Worten zusammen. Vorrang hat eine nachweislich eingetroffene ausdrückliche Rückmeldung, gefolgt von einem unbestätigten Hinweis, einem allgemeinen Aufruffehler und einem unvollständigen Lauf. Die Einzelheiten bleiben im aufgeklappten Rückblick. Die Hinweise sind keine Alarme und beschreiben keinen aktuellen Gerätedefekt. Auch die Texte zu einer Pause und einer manuellen Basalrate beziehen sich auf die Wahrnehmung der App.

Die [Kontexttests](../Tests/HorizonCoreTests/HorizonOverviewTests.swift) überprüfen alle 1.024 Teilfolgen je eines zehnteiligen Pfads mit allgemeinem und mit ausdrücklich ungewissem Fehler. Die 1.013 Folgen mit einer erkennbaren Lücke je Pfad ergaben keine Aufrufzuordnung. Nur die 510 lückenhaften Folgen, in denen der ausdrückliche Hinweis noch enthalten war, behielten die unbestätigte Angabe. Auch spätere Widersprüche, Meldungen mit fremder Nummer und die Priorität der älteren Hinweise wurden geprüft. Diese Teilfolgen überschneiden sich mit [H3b](../Results/H3b.md). Inhaltlich falsche, aber formal gültige Eingänge bleiben eine Grenze. Ob Menschen die Unterscheidung angemessen verstehen, muss untersucht werden.

## 09 · Alarme bleiben unabhängig

[H8](../Results/H8.md) zeigt Fälle mit allgemeinem Aufruffehler und gleichzeitig angeforderter Warnung vor ungewisser Abgabe. Der kurze Hinweis bei allgemeinen Aufruffehlern macht diese Möglichkeit sichtbar. Er gibt keine Auskunft, ob in diesem Lauf ein Alarm angefordert, zugestellt oder gelesen wurde. Eine gleichzeitig festgestellte Abweichung der Kennungen bleibt daneben sichtbar. Die ursprüngliche Alarmierung bleibt eigenständig. Das Protokoll liest weder Einstellungen noch Benachrichtigungshistorie. Eine künftige Verständlichkeitsprüfung muss gezielt auf Fehlinterpretationen dieser Kombination achten.

## 10 · Zwei Beobachtungen und die Grenze der Vollständigkeit

[H10](../Results/H10.md) widerlegte die Annahme, dass eine durchgehende Nummerierung jedes ausgelassene Ereignis aufdeckt. Der ausführende Zweig und die Meldung direkt am Aufruf werden jetzt getrennt erfasst und vor der Auswertung des Abschlusses verglichen. Kein Zugriff auf Dosiswerte, keine Wiederholung der Dosierbedingungen und keine Wiederherstellung aus unstrukturierten Texten. Wenn die Meldungen nicht zusammenpassen, bleibt die Antwort offen. Ein Hinweis auf Ungewissheit bleibt ohne konkrete Zuordnung erhalten. Die im Test beobachtete Einbuße korrekter Einzelantworten wird vorläufig akzeptiert. Eine genauere Teilaussage braucht ein eigenes Fehlermodell.

Die beiden Beobachtungen im selben Prozess sind keine unabhängigen Belege für eine tatsächliche Abgabe. Ein gemeinsamer Fehler kann beide unbemerkt verfälschen. Die Anzeige sagt deshalb „Kein Aufruf erfasst“. Für den Vergleich mit dem Treiberdouble wird diese Kategorie weiterhin streng als Behauptung über einen ausgebliebenen Aufruf gewertet. Eine schwächere Formulierung darf die Fehlerzahl nicht verbessern. Ein weiterer identischer Beobachtungspunkt im selben Prozess würde das Grundproblem einer gemeinsamen Ursache nicht lösen.

Für die reine Rückschau sind die in [H9](../Results/H9.md) untersuchten vorhandenen Meldungen eine starke alternative Datenquelle. Ihre Vollständigkeit, Zuordnung und Verfügbarkeit dürfen im Alltag nicht vorausgesetzt werden. Sie enthalten zudem Informationen, die der neue Beobachter nicht speichern muss. Vor einer Ausweitung zunächst die kurzen und ausführlichen Darstellungen in den [isolierten Beispielen](../IOS.md) prüfen.

## 11 · Fehlerstelle nur mit passendem Rückruf

[H11](../Results/H11.md) zeigt den Preis einer durchgängig vorsichtigen Auswertung. Selbst bei vollständigen Daten würde eine Regel viele Fragen offenlassen. Unter einer engeren Annahme kann sie den Ort eines Fehlers sogar ohne jeden sichtbaren Hinweis auf diesen Aufruf bestimmen. Eine neue Fehlerquelle würde diesen Schluss entwerten. Beide Regeln bleiben im Labor.

Der [Simulatorentwurf H12](../Results/H12.md) erhält bei einem Fehlerrückruf die Aufrufart. Nur bei Übereinstimmung mit den übrigen Beobachtungen kommt eine Zuordnung infrage. Der Zusatz ist auf die beiden bereits vorhandenen Fehlerpfade beschränkt. Der erfolgreiche Aufruf hat keinen neuen Beobachtungsschritt im Rückruf. Ein neuer positiver Beleg jedes Erfolgs würde einen gemeinsamen Verlust aller Meldungen grundsätzlich nicht ausschließen. Der Abgleich beansprucht im Fehlerfall eine kurze Sperre vor der Fortsetzung. Vor einer weitergehenden Bewertung sind daher auch die Auswirkungen auf zeitkritische Abläufe zu messen.

Diese Änderung behebt im Auslassungsmodell die untersuchten falschen Fehlerorte und lässt alle vollständigen Kontrollen unverändert. Ein vertauschter Fehlerbeleg oder ein ganz verschwundener erfolgreicher Aufruf bleiben als konkrete Gegenbeispiele bestehen. Das Projekt bleibt auf den Simulator und synthetische Eingaben beschränkt.

## 12 · Die Aufrufhistorie bleibt von der Alarmhistorie getrennt

[H8](../Results/H8.md) zeigt verschiedene Sichtweisen auf denselben Fehler. [H13](../Results/H13.md) trennt den Eingang im Alarmmanager, die Übergabe an Planer und die unbekannte Wahrnehmung. Selbst zwei verschiedene Aufruffehler können nur eine neue Benachrichtigungsplanung ergeben. Auch die vorhandene Diagnosemeldung „issued“ geht der Prüfung auf Wiederholung voraus. Zurückhaltung kann unnötige Wiederholungen begrenzen. Ob sie im jeweiligen Fall angemessen ist, lässt sich an der Zahl der Meldungen allein nicht entscheiden.

Der Beobachter erhält keinen Zugriff auf die Alarmhistorie. Eine Antwort des Treibers darf weder als Nachweis eines Alarms noch als Erklärung eines ausgebliebenen Hinweises dienen. Für eine spätere Studie die Frage aufnehmen, ob die Menschen nach zwei getrennten Aufrufen eine Aussage über Zahl oder Wahrnehmung von Warnungen ableiten. Kein Eingriff in die Regeln für Prioritäten, Wiederholung, Quittierung oder Töne.

## 13 · Überspringen ausdrücklich festhalten

Eine nicht eingegangene positive Aufrufmeldung ist kein eigenständiger Nachweis für das Überspringen. [H14](../Results/H14.md) trennt deshalb die Zustände betreten, übersprungen und unbelegt. Bei einem Fehler im ersten Schritt wird der zweite Zweig gar nicht erreicht. Nur diese Konstellation ist mit einem fehlenden zweiten Beleg vereinbar. Die Prüfung umfasst die beiden Entscheidungen an der Aufrufstelle. Der Beobachter wertet keine Dosierbedingung zusätzlich aus.

Der Swift-Parser erlaubt keine isoliert bedingte Einfügung eines `else`-Teils. Zwei im Quelltext sichtbare Fassungen des kurzen Abschnitts sind nur mit der zusätzlichen [automatischen Prüfung gegen den Release](../Lab/branch_source.py) vertretbar. Sie lässt im aktiven Zweig ausschließlich die Beobachtungseinfügungen und im deaktivierten Zweig keine Abweichung zu. Die vorherige Prüfung der ganzen deaktivierten Datei bleibt bestehen. Vor einem Wechsel der Referenz müssen beide Zweige überprüft werden. Diese Pflegekosten gehören zur weiteren Bewertung des Prototyps.

Ein widersprüchlicher Lauf liefert vorerst keine Zuordnung. Das opfert auch einzelne korrekte Antworten. Eine schrittweise Auskunft trotz beschädigter Spur müsste ihre Voraussetzungen und möglichen Fehlinterpretationen separat prüfen. Die Anzeige behält „Kein Aufruf erfasst“ bei. Eine absichtlich falsche Negativmeldung oder ein Fehler in der Abschlussprüfung selbst liegt außerhalb des Auslassungsmodells.

## 14 · Eine vollständige Schlussmeldung und ein wiederholtes Merkmal

[H15](../Results/H15.md) zeigt zwei Grenzen der ersten Zweigprüfung. Die Zuverlässigkeit muss Teil der Abschlussmeldung selbst sein. Ein beobachteter Pumpenfehler ohne beobachtete Auswahl ist außerdem Grund zur Enthaltung. Die Typprüfung darf einen Fehler allein keiner Aufrufstelle zuordnen.

Bei Verlust des einzigen Abschlusses verschwinden auch darin enthaltene Hinweise. [H16](../Results/H16.md) übermittelt daher die Angabe zur ausdrücklichen Ungewissheit ein zweites Mal in der schon vorhandenen Nachricht über die spätere Zeilenprüfung. Der Empfänger verwendet sie ausschließlich zur Gegenprüfung oder zum Erhalten eines unbestätigten Hinweises. Keine Wiederholung von Fehlertext, Aufrufart oder Aufrufargumenten. Die ursprüngliche Alarmierung bleibt getrennt.

Die Änderung schützt weder vor einem gemeinsamen Verlust noch vor einer gemeinsam falschen Angabe. Ein Konflikt kann einen unbegründeten Hinweis hinterlassen. Die Zeit bis zur späteren Überprüfung und die Wirkung solcher Hinweise sind vor einer weitergehenden Nutzung zu untersuchen. Für eine Alternative, die mit jeder Zuordnung bis zum späteren Bericht wartet, müssten auch das Ausbleiben dieses Berichts und der Preis einer verspäteten Information bewertet werden.

## 15 · Gerätehinweis und Kontaktzeit separat ausdrücken

Im offenen Modus können die letzte Gerätekommunikation und der bestehende Gerätehinweis unterschiedliche Quellen betreffen. [H17](../Results/H17.md) zeigt, dass selbst beide exakten Kontaktzeiten den Hinweis nicht durchgehend erklären. Daher erhalten nur die betroffenen Ringbeschriftungen einen kurzen Zusatz aus dem bereits vorhandenen Wert. Das wahrt die bisherige Priorität der manuellen temporären Basalrate. Kein automatischer Hinweis beim Eintreffen neuer Werte. Die Ringfarbe, der Fortschritt und der sichtbare Aufbau bleiben unverändert.

Der Zusatz ist im Forschungsmodus auf Deutsch und Englisch begrenzt. Bei einer anderen Sprache bleibt der Text des Releases erhalten. Zu prüfen sind Unterschiede zwischen App-Sprache und Region, die Länge der Ansage und die Bedeutung der ursprünglichen Wendung „keine Dosierung“. Ein neues Symbol auf der kleinen Ringfläche könnte den Fortschritt überdecken. Für die sichtbare Oberfläche bleibt die nicht allein farbliche Kennzeichnung eine eigenständige Gestaltungsaufgabe.

## 16 · Die Zeit gehört zum beobachteten Start

[H18](../Results/H18.md) belegt, dass Ringtext, Titel und Start des neueren Versuchs unterschiedliche Zeitpunkte meinen können. Die Forschungsansicht bezeichnet die Uhrzeit eines Laufs daher ausdrücklich als Start. Eine fehlende Startzeit wird nicht aus der Reihenfolge oder anderen Uhren ergänzt. Bei gesonderten Meldungen gilt weiterhin der Empfangszeitpunkt.

Die mögliche Abweichung zwischen Ring, Statustitel und beobachtetem Lauf wird unmittelbar bei der Anzeige des jüngsten Laufs erläutert. Die vorherige Fußnote stand erst nach der Historie. Die kompakte und die ausführliche Fassung der Hauptaufgaben erhalten denselben Hinweis. Eine Aussage darüber, ob sich die sichtbare Zeile tatsächlich auf diesen Lauf bezieht, wäre mit der bisher beobachteten Identität allein nicht belegt. Es erfolgt keine zusätzliche Abfrage und keine dauerhafte Zuordnung zu Gesundheitsdaten.

## 17 · Der rote Fehlerblock hat keine gesicherte Laufkennung

[H19](../Results/H19.md) untersucht drei Wege in dasselbe Feld. Die Überschrift im aktiven Prototyp nennt auf Deutsch und Englisch den Zeitpunkt der Übernahme in den Status. Der vollständige Fehlertext und die Herkunft der Uhrzeit bleiben unverändert. Fehler aus separaten Vorgängen werden keinem Loop zugerechnet. Die alte Überschrift bleibt bei den übrigen Sprachen und deaktiviertem Schalter verfügbar.

Alternativ ließe sich versuchen, die Quelle aus dem Wort „Pumpenfehler“ oder der Nähe zu einer Startzeit abzuleiten. Das erste Merkmal trifft auf verschiedene hier geprüfte Wege zu und kann von Übersetzungen oder weiteren Fehlerhüllen abhängen. Die zweite Angabe entsteht erst beim Empfänger. Beide sind für eine Zuordnung zu einem konkreten Verlauf unzureichend. Ein späterer, belastbarer Entwurf müsste die Herkunft bereits an der Quelle zuverlässig unterscheiden. Bisher ist auch der Verlust an Spezifität für die tatsächlichen Loopfehler ungelöst. Die Sicherheitsbewertung darf die drei Eingänge nicht einfach gleich gewichten.
