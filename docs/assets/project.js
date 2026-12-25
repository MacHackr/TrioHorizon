"use strict";

(() => {
  const data = window.HorizonData;
  const byId = id => document.getElementById(id);
  const text = (id, value) => { byId(id).textContent = value; };
  const make = (name, value, className) => {
    const node = document.createElement(name);
    if (value) node.textContent = value;
    if (className) node.className = className;
    return node;
  };
  if (!data) {
    document.querySelectorAll(".js-only").forEach(el => { el.hidden = true; });
    text("source-note", "Die interaktiven Daten fehlen. Hier steht der erste Beispielfall.");
    return;
  }
  const demo = data.demo;
  const icons = {
    unknown: "question", pending: "clock", returned: "check",
    error: "notice", notCalled: "minus", uncertainDelivery: "question"
  };
  const summary = {
    basal: "Der Aufruf für die Basalrate erreichte den Treiber. Der Bolusaufruf begann in diesem Loop nicht.",
    bolus: "Der erste Aufruf kehrte ohne Fehler zurück. Erst beim automatischen Bolus meldete der Treiber Ungewissheit.",
    regular: "Beide Aufrufe kehrten ohne Fehler zurück. Das sagt etwas über die Kommunikation mit der Pumpensoftware aus.",
    idle: "Der Loop endete regulär. Für keinen der beiden Schritte wurde der Treiber aufgerufen.",
    paused: "Die App erkannte eine Pumpenpause. Der Loop endete ohne einen der beiden Aufrufe.",
    error: "Der Bolusaufruf endete mit einem allgemeinen Fehler. Auch dabei bleibt der physische Ausgang offen.",
    pending: "Die Bolusantwort steht aus. Eine Verzögerung und eine verlorene Antwort sehen bis hierhin gleich aus.",
    gap: "Eine Meldung fehlt. Ein späterer Hinweis bleibt erkennbar, doch die Spur reicht für keine der beiden Aufrufantworten.",
    changed: "Die App las eine Berechnung und markierte später eine andere Zeile. Die Aufrufe selbst ändern sich dadurch nicht.",
    separate: "Eine spätere Meldung kann auch zu einem anderen Ereignis gehören. Sie wird keinem Aufruf nachträglich zugewiesen."
  };
  const notes = {
    gap: "Lehrbeispiel zur ausgelassenen Meldung aus H3b.",
    pending: "Beide Wartezustände sind mit den verzögerten Treiberantworten aus H6 abgeglichen.",
    separate: "Lehrbeispiel zu den getrennten Meldewegen aus H4."
  };
  const missing = {
    pending: "Hier endet das Beispiel vor dem Abschluss. Der Vergleich der beiden abgeschlossenen Abläufe ist dafür nicht ausgelegt.",
    gap: "In diesem Beispiel fehlt eine Meldung innerhalb des Horizon-Protokolls. Ein Endstatus von Trio wurde dafür nicht erhoben.",
    separate: "Dieser Fall zeigt eine separate Meldung ohne Aufrufkennung. Für diese Kombination wurde kein Gesamtbild der bisherigen Ansicht gemessen."
  };
  const primaryButtons = document.querySelectorAll("[data-case]");
  const otherCase = byId("other-case");
  const phase = byId("phase");
  let selected = "basal";

  function original() {
    const reference = demo.reference[selected];
    const number = reference ? data.cases.findIndex(row => row.name === reference.name) + 1 : 0;
    const example = byId("example-case");
    example.hidden = number === 0;
    if (number) {
      example.querySelector("span").textContent = "Fall " + number + " im Labor";
      example.href = "labor.html?fall=" + number + "#fall";
    } else {
      example.removeAttribute("href");
    }
    const timed = Object.hasOwn(data.times, number) ? number : 48;
    const clockLink = byId("compare-times");
    clockLink.querySelector("span").textContent = "Zeiten in Fall " + timed + " vergleichen";
    clockLink.href = "labor.html?fall=" + timed + "#zeitbezug";
    const pane = byId("old-status");
    pane.replaceChildren();
    byId("status-words").hidden = !reference?.ringLabel;
    text("release-label", reference?.ringLabel || "");
    text("release-title", reference?.title || "");
    if (!reference) {
      text("old-label", "Ergänzendes Lehrbeispiel");
      pane.append(make("p", missing[selected]));
      return;
    }
    text("old-label", "Statusmodell · 60 Sekunden nach Abschluss");
    const ring = make("div", "", "ring-row");
    const icon = make("span", "", "loop-ring");
    icon.setAttribute("aria-hidden", "true");
    const indicator = make("div");
    indicator.append(make("strong", reference.ring === "loopGreen" ? "Grüner Ring" : "Anderer Ringstatus"),
      make("span", "Letzter erfolgreicher Loop vor " + reference.age / 60 + " min"));
    ring.append(icon, indicator);
    const error = reference.failure
      ? (selected === "error" ? "Der Treiber meldet einen Kommunikationsfehler." : "Der Treiber meldet eine ungewisse Abgabe.")
      : "Der Loop endete ohne Fehler.";
    const visible = {
      old: "Die angezeigte Berechnung stammt vom vorherigen Loop.",
      new: "Die angezeigte Berechnung stammt aus diesem Loop.",
      other: "Die Anzeige nutzt eine andere Berechnung als die zuvor gelesene."
    };
    pane.append(ring, make("p", error + " " + visible[reference.visible]));
  }

  function drawStep(announce = true) {
    const frames = demo.samples[selected];
    const number = Number(phase.value);
    const sample = frames[number - 1];
    const finished = number === frames.length;
    const label = "Schritt " + number + " von " + frames.length;
    text("phase-name", label);
    phase.setAttribute("aria-valuetext", label + " · " + sample.step);
    text("horizon-step", sample.step);
    byId("back").disabled = number === 1;
    byId("restart").disabled = number === 1;
    byId("next").disabled = finished;
    ["basal", "bolus"].forEach((id, i) => {
      const row = byId(id);
      const state = sample.states[i];
      row.querySelector(".reply-icon").className = "reply-icon " + state;
      row.querySelector("use").setAttribute("href", "#" + icons[state]);
      row.querySelector("strong").textContent = sample.replies[i];
    });
    const caveat = sample.separate
      ? demo.signalHeading + " · " + sample.separate + ". " + demo.signalScope
      : sample.caveat;
    byId("caveat").hidden = !caveat;
    text("caveat", caveat || "");
    byId("details").replaceChildren(...sample.details.map(line => make("p", line)));
    const ongoing = sample.outcome === "incomplete"
      ? "Die Reihenfolge weist eine Lücke auf. Die Ansicht zieht die Aussagen zu beiden Aufrufen zurück."
      : "Der Abschluss dieses Loops ist noch offen. Ein bisher fehlender Aufruf kann noch folgen.";
    text("demo-takeaway", finished ? summary[selected] : ongoing);
    text("boundary", demo.boundary);
    if (announce) {
      text("demo-live", [label, sample.step, "Temporäre Basalrate", sample.replies[0],
        "Automatischer Bolus", sample.replies[1], caveat].filter(Boolean).join(". "));
    }
  }

  function choose(key, announce = true) {
    selected = key;
    primaryButtons.forEach(button => button.setAttribute("aria-pressed", String(button.dataset.case === key)));
    otherCase.value = ["basal", "bolus"].includes(key) ? "" : key;
    otherCase.dispatchEvent(new Event("input"));
    original();
    phase.max = demo.samples[key].length;
    phase.value = phase.max;
    byId("linkage").open = false;
    text("source-note", notes[key] || (demo.reference[key]?.ringLabel
      ? "Synthetischer Fall aus H1 und H2 mit Ringtext und Titel aus H18. Die Schritte sind zusammengefasst."
      : "Synthetischer Fall aus H1 und H2. Schritte sind zur Erklärung zusammengefasst."));
    drawStep(announce);
  }

  primaryButtons.forEach(button => button.addEventListener("click", () => choose(button.dataset.case)));
  otherCase.addEventListener("change", () => choose(otherCase.value));
  phase.addEventListener("input", () => drawStep());
  for (const [id, delta] of [["next", 1], ["back", -1], ["restart", 0]]) {
    byId(id).addEventListener("click", () => {
      phase.value = delta ? Number(phase.value) + delta : 1;
      drawStep();
      if (byId(id).disabled) phase.focus({ preventScroll: true });
    });
  }
  const requested = new URLSearchParams(location.search).get("fall");
  choose(Object.hasOwn(demo.samples, requested) ? requested : "basal", false);

  const filters = {
    all: {
      note: "48 synthetische Läufe, 96 Fragen. Jede Zeile verwendet dieselben Fälle. Der Vergleich prüft verfügbare Information.",
      title: "Eine vorhandene Logzeile reicht hier auch.",
      explanation: "Mit dem Plan, weiteren internen Daten und einer vollständig verfügbaren, richtig zugeordneten Trio-Logzeile lassen sich dieselben 96 Fragen beantworten. Für diese Aufgabe allein ist das ganze Horizon-Protokoll nicht nötig."
    },
    routine: {
      select: row => !row.truth.some(answer => ["error", "uncertainDelivery"].includes(answer)),
      note: "32 Läufe ohne Treiberfehler, einschließlich Pausen und manueller Sperren. Die Antworten stammen aus der Auswertung aller 48 Fälle.",
      title: "Kein Unterschied bei diesen Fragen.",
      explanation: "Bei allen 32 Verläufen ohne Treiberfehler waren die Aufruffragen schon im Statusmodell eindeutig. Das schließt auch einen erfolgreichen Loop ohne neuen Auftrag ein."
    },
    double: {
      select: row => row.plan === "both" && row.truth.some(answer => ["error", "uncertainDelivery"].includes(answer)),
      note: "8 Fälle mit zwei geplanten Aufrufen und einem Treiberfehler. Die Antworten stammen aus der Auswertung aller 48 Fälle.",
      title: "Hier fehlt der Ort des Fehlers.",
      explanation: "Zwei mögliche Aufrufe, aber nur ein gemeinsamer Fehler. Auch mit dem Plan bleibt offen, welcher Schritt erreicht wurde. Die korrekt zugeordnete Basal-Logzeile oder die direkte Beobachtung lösen diese Mehrdeutigkeit im Raster."
    },
    connected: {
      note: "56 Läufe ohne Vorlauf aus H5. 14 berechnete Release-Szenarien und 42 gezielt injizierte Fehler. Der Fehleranteil ist durch den Testaufbau vorgegeben.",
      title: "Das Muster bleibt im verbundenen Versuch bestehen.",
      explanation: "Hier gelangt das Ergebnis des ursprünglichen Swift-Algorithmus direkt in den untersuchten App-Pfad. Auch hier liegen die vollständige Logauswertung und Horizon gleichauf. Mit 14 weiteren Vorläufen wurden insgesamt 70 Eingaben je Fassung geprüft."
    }
  };

  function drawChart(announce = true) {
    const key = byId("group").value;
    const filter = filters[key];
    const all = key === "connected" ? data.connected : data.primary;
    const subset = filter.select ? data.cases.filter(filter.select) : null;
    const lines = [];
    let wrong = 0;
    ["status", "extended", "extendedWithLog", "horizon"].forEach((method, index) => {
      let { correct, questions, unknown, wrong: errors } = all[method];
      if (subset) {
        const responses = subset.flatMap(row => row[method]
          .map((answer, column) => answer === null ? "unknown" : answer === row.truth[column] ? "correct" : "wrong"));
        correct = responses.filter(v => v === "correct").length;
        questions = responses.length;
        unknown = responses.filter(v => v === "unknown").length;
        errors = questions - correct - unknown;
      }
      wrong += errors;
      const row = byId("chart").children[index];
      const progress = row.querySelector("progress");
      row.querySelector("strong").replaceChildren(correct + " ", make("small", "von " + questions));
      progress.max = questions;
      progress.value = correct;
      progress.setAttribute("aria-valuetext", correct + " richtig, " + unknown + " offen, " + errors + " falsch");
      lines.push(progress.getAttribute("aria-label") + " " + correct + " von " + questions);
    });
    text("wrong-count", wrong + " falsche Antworten");
    text("chart-note", filter.note);
    text("finding-title", filter.title);
    text("finding", filter.explanation);
    if (announce) text("chart-live", lines.join(". ") + ". " + filter.title);
  }
  byId("group").addEventListener("change", () => drawChart());
  drawChart(false);

  function memory() {
    const n = Number(byId("history-count").value);
    const retained = data.recovery.retainedFailures[n - 1];
    const max = data.recovery.starts.length - 1;
    const blocks = [make("span", "", retained ? "past" : "evicted")];
    for (let index = 1; index <= data.recovery.followUps; index++) {
      blocks.push(make("span", "", index <= n ? "known" : ""));
    }
    byId("timeline").replaceChildren(...blocks);
    text("history-value", n);
    text("retained-count", retained + " von " + max);
    text("retained-text", retained
      ? "Die vier früheren Fehler sind in ihren jeweiligen Verläufen einzeln sichtbar."
      : "Der erste Eintrag ist aus jedem Verlauf verschwunden. Das Protokoll weist auf die Kürzung hin.");
  }
  byId("history-count").addEventListener("input", memory);
  memory();

  function ringText() {
    const lang = byId("ring-lang").value;
    const running = byId("ring-running").checked;
    const cause = byId("ring-event").value;
    const pair = data.rings[lang].find(r => r.running === running && r.cause === cause);
    const changed = byId("ring-controls").querySelector("input[type=radio]:checked").value === "horizon";
    const status = (seconds, notice) => {
      if (notice) return "Mit Pumpenhinweis";
      if (cause === "highlight") return "Ohne Pumpenhinweis";
      return seconds === null ? "Glukosewert fehlt" : "Glukosewert " + seconds + " Sekunden alt";
    };
    text("ring-first", "Grün · " + status(pair.first, false));
    text("ring-second", "Rot · " + status(pair.second, cause === "highlight"));
    const wording = changed ? pair.changed : pair.common;
    for (const id of ["ring-original", "ring-contrast"]) byId(id).lang = lang.replace("_", "-");
    text("ring-original", pair.common);
    if (changed) {
      const [before, after] = wording.split(pair.notice);
      byId("ring-contrast").replaceChildren(before, make("mark", pair.notice), after);
    } else {
      text("ring-contrast", wording);
    }
    text("ring-result", wording === pair.common ? "Zwei Farben, derselbe Text" : "Der Zusatz macht den Unterschied sichtbar");
    const common = "Die Pumpe hat in beiden Fällen vor " + pair.pump + " Sekunden gemeldet. ";
    const condition = cause === "highlight" ? "Auch das Glukosealter bleibt gleich."
      : cause === "missing" ? "Die letzte Gerätekommunikation kann also aktuell sein, obwohl der Glukosewert fehlt."
      : "Erst über zwölf Minuten gilt die Glukosemessung für diesen Ring als veraltet.";
    text("ring-explanation", common + condition + (running ? " Während der Berechnung ersetzt der Fortschritt die Zeitangabe." : ""));
  }
  byId("ring-controls").addEventListener("change", ringText);
  addEventListener("pageshow", ringText);
  ringText();
})();
