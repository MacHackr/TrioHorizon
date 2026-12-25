"use strict";

(() => {
  const data = window.HorizonData;
  const byId = id => document.getElementById(id);
  const write = (id, value) => { byId(id).textContent = value; };
  if (!data) {
    document.querySelectorAll(".js-only").forEach(el => { el.hidden = true; });
    write("layer-copy", "Die interaktiven Daten fehlen. Der erste Vergleich zeigt Fall 48.");
    return;
  }
  const rows = data.cases;
  const query = new URLSearchParams(location.search);
  const requested = rows.findIndex((_, i) => String(i + 1) === query.get("fall"));
  const layerNames = {status: "status", extended: "erweitert", extendedWithLog: "protokoll"};
  const initialLayer = Object.keys(layerNames).find(key => layerNames[key] === query.get("sicht"));
  const plans = {
    idle: "Kein Auftrag geplant", basal: "Nur Basalrate geplant",
    bolus: "Nur Bolus geplant", both: "Basalrate und Bolus geplant"
  };
  const faults = {
    suspended: "Pause der Pumpe", manual: "Manuelle Basalrate aktiv",
    "bolus-error": "Fehler beim Bolusaufruf", "basal-error": "Fehler beim Basalaufruf",
    "bolus-uncertain": "Ungewissheit beim Bolus", "basal-uncertain": "Ungewissheit beim Basalaufruf"
  };
  const layers = {
    status: "Auf Basis des Statusmodells können Zeit, Fehler, Ring, Modus und auswählbare Berechnung für mehrere Verläufe gleich sein.",
    extended: "Zusätzlich sind der aktuelle Plan, eine mögliche Pumpenpause, die gespeicherten Zeilen und der Programmausgang bekannt.",
    extendedWithLog: "Hier ist außerdem für jeden einzelnen Lauf sicher bekannt, ob die Basal-Infozeile erzeugt wurde. Diese Annahme ist in der Praxis nicht garantiert."
  };
  const replies = {
    notCalled: "Kein Aufruf", returned: "Ohne Fehler", uncertainDelivery: "Ungewiss",
    error: "Fehler", null: "Offen"
  };
  const buttons = [];
  let active = 47;

  function name(row) {
    if (row.mode === "open") return "Nur Berechnung im offenen Loop";
    if (row.condition !== "ok") return faults[row.condition];
    return row.plan === "idle" ? "Kein automatischer Aufruf" : "Rückkehr ohne Fehler";
  }

  const context = row => row.prior ? "Mit vorherigem Erfolg" : "Ohne vorherigen Erfolg";

  function showPeers(matches, selected) {
    const controls = byId("peer-controls");
    const group = matches.join(", ");
    write("peer-numbers", group);
    byId("peer-numbers").hidden = matches.length > 1;
    controls.hidden = matches.length < 2;
    // Keep the focused control in place when switching within the same group.
    if (controls.dataset.members !== group) {
      controls.dataset.members = group;
      controls.replaceChildren();
      if (matches.length > 1) {
        for (const id of matches) {
          const button = document.createElement("button");
          button.type = "button";
          button.textContent = id;
          button.setAttribute("aria-label", "Fall " + id + " · " + name(rows[id - 1]));
          button.addEventListener("click", () => change(id - 1));
          controls.append(button);
        }
      }
    }
    for (const button of controls.children) {
      button.setAttribute("aria-pressed", String(Number(button.textContent) === selected));
    }
  }

  function change(index, announce = true) {
    active = index;
    const selected = rows[index];
    const layer = byId("layer").value;
    const matches = [];
    buttons.forEach((button, n) => {
      const row = rows[n];
      const same = selected.groups[layer] === row.groups[layer];
      if (same) matches.push(n + 1);
      const peer = same && n !== index;
      button.classList.toggle("peer", peer);
      button.setAttribute("aria-pressed", String(n === index));
      button.setAttribute("aria-label", ["Fall " + (n + 1), name(row), plans[row.plan], context(row),
        peer ? "ebenfalls möglich" : ""].filter(Boolean).join(", "));
      if (row.prior === selected.prior) button.tabIndex = n === index ? 0 : -1;
    });

    const inferred = selected[layer];
    const values = [inferred, selected.horizon, selected.truth];
    const count = matches.length;
    const ambiguity = inferred.filter(value => value === null).length;
    const hypothesis = {
      0: count === 1 ? "In diesem Raster bleibt ein einziger Fall. Beide Aufruffragen sind eindeutig."
        : "Mehrere Fälle passen, doch für beide Aufrufe stimmen ihre Antworten überein.",
      1: "Für einen der beiden Aufrufe sind unterschiedliche Antworten möglich.",
      2: "Beide Aufruffragen bleiben offen. Andere passende Fälle haben unterschiedliche Antworten."
    };
    write("layer-copy", layers[layer] + " Wähle eine Nummer, um die anderen passenden Fälle zu sehen.");
    write("case-id", "Fall " + (index + 1));
    write("case-context", context(selected));
    write("case-name", name(selected));
    write("case-plan", (selected.mode === "open" ? "Offener" : "Geschlossener") + " Loop · " + plans[selected.plan]);
    write("possible", count === 1 ? "1 möglicher Fall" : count + " mögliche Fälle");
    showPeers(matches, index + 1);
    const visibility = byId("layer").selectedOptions[0].label;
    write("layer-name", "Gewählte Daten · " + visibility);
    write("case-link", "Direktlink zu Fall " + (index + 1));
    byId("case-link").setAttribute("href", "labor.html?fall=" + (index + 1) + "&sicht=" + layerNames[layer] + "#fall");
    write("case-idea", hypothesis[ambiguity]);
    const cells = byId("answers").querySelectorAll("td");
    values.flat().forEach((value, i) => {
      cells[i].textContent = replies[value];
      cells[i].classList.toggle("unknown", value === null);
    });
    if (announce) {
      write("lab-live", "Fall " + (index + 1) + ". " + byId("possible").textContent +
        ". " + visibility + ". Basal " + replies[inferred[0]] + ". Bolus " + replies[inferred[1]] +
        ". Testtreiber. Basal " + replies[selected.truth[0]] + ". Bolus " + replies[selected.truth[1]] + ".");
    }
  }

  rows.forEach((row, i) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = String(i + 1).padStart(2, "0");
    button.tabIndex = i % 24 === 0 ? 0 : -1;
    button.title = name(row) + " · " + plans[row.plan];
    button.addEventListener("click", () => change(i));
    button.addEventListener("keydown", event => {
      const start = row.prior ? 24 : 0;
      const end = start + 23;
      const columns = getComputedStyle(button.parentElement).gridTemplateColumns.split(" ").length;
      const targets = {
        ArrowLeft: i - 1, ArrowRight: i + 1, ArrowUp: i - columns, ArrowDown: i + columns, Home: start, End: end
      };
      if (!Object.hasOwn(targets, event.key)) return;
      event.preventDefault();
      const next = Math.min(end, Math.max(start, targets[event.key]));
      change(next);
      buttons[next].focus();
    });
    byId(row.prior ? "prior" : "first").append(button);
    buttons.push(button);
  });
  byId("layer").addEventListener("change", () => change(active));
  byId("download").addEventListener("click", () => {
    const output = {
      reference: data.reference,
      description: "H1. Synthetic software observations only. Array order: basal, bolus. Null: indeterminate.",
      groupMeaning: "The same number within the same method denotes matching observed features in this matrix.",
      scores: data.primary,
      cases: rows
    };
    const file = new Blob([JSON.stringify(output, null, 2) + "\n"], { type: "application/json" });
    const target = document.createElement("a");
    target.href = URL.createObjectURL(file);
    target.download = "trio-horizon-h1.json";
    target.click();
    setTimeout(() => URL.revokeObjectURL(target.href), 5000);
  });
  if (requested >= 0) {
    active = requested;
    byId("layer").value = initialLayer || "status";
    byId("layer").dispatchEvent(new Event("input"));
  }
  change(active, false);

  const number = n => n.toLocaleString("de-DE");
  function showBacklog() {
    const value = Number(byId("batch").value);
    const row = data.backlog.find(r => r.batch === value);
    const compare = key => "Früher " + number(row.initial[key]) + " · jetzt " + number(row.coalesced[key]);
    write("peak", compare("peakQueued"));
    write("pending-count", compare("pendingSnapshots"));
    let message = "Die Ansicht kann alle Eingänge sofort verarbeiten. Es gibt keinen Rückstau.";
    if (value === 0) message = "Es bleibt eine einzige Übergabe am Ende. Die offenen Antworten sind dann schon eingetroffen.";
    if (value === 7) message = "Von " + number(row.initial.jobs) + " Übergaben bleiben " + number(row.coalesced.jobs) +
      ". Ein kurzer Wartezustand kann zwischen zwei Abholungen liegen.";
    write("batch-context", message);
  }
  byId("batch").addEventListener("change", showBacklog);
  showBacklog();

  const categories = {
    deliveryUncertain: "Abgabe ungewiss", occlusion: "Verschluss", commsTransient: "Kommunikationsfehler"
  };
  const levels = { critical: "kritisch", active: "aktiv" };
  function showAlert() {
    const stage = byId("alert-call").value;
    const initiated = byId("alert-start").value === "person";
    const fault = byId("alert-fault").value;
    const row = data.alerts.find(r => r.requested === initiated && r.condition === stage + "-" + fault);
    const direct = row.replies[stage === "basal" ? 0 : 1];
    write("alert-observation", data.demo.phrases[direct]);
    write("alert-request", row.request
      ? categories[row.request] + " · " + levels[row.level] : "Vorerst zurückgehalten");
    const explanations = {
      error: initiated
        ? "Bei einem von der Person gestarteten Loop reicht Trio diesen Fehler sofort weiter."
        : "Beim ersten Auftreten wartet die Automatik. Vergleiche denselben Fehler nach einem Start durch die Person.",
      uncertain: "Der Treiber meldet ausdrücklich ungewisse Abgabe. Beide Softwarewege greifen diese Information auf.",
      nested: "In einem Kommunikationsfehler steckt eine Meldung über ungewisse Abgabe. Trio erkennt sie im Fehlertext.",
      unack: "Im Fehlertext steht, dass der Empfang unbestätigt ist. Trio ordnet das als ungewisse Abgabe ein.",
      occluded: "Der Fehlertext nennt einen Verschluss. Die Aufrufantwort allein gibt darüber keine Auskunft."
    };
    write("alert-context", explanations[fault]);
  }
  for (const id of ["alert-call", "alert-start", "alert-fault"]) byId(id).addEventListener("change", showAlert);
  showAlert();

  const markerName = {
    basalReturned: "Basal ohne Fehlermeldung", bolusReturned: "Bolus ohne Fehlermeldung",
    basalFailed: "Fehler beim Basalaufruf", bolusFailed: "Fehler beim Bolusaufruf"
  };
  function showEvidence() {
    const dataset = byId("log-data").value;
    const sample = data.diagnostics[dataset];
    const mask = [...byId("log-controls").querySelectorAll('input:checked')]
      .reduce((n, opt) => n | Number(opt.value), 0);
    const result = sample[byId("log-layer").value][byId("log-model").value][mask];
    const total = sample.replies.length;
    const count = result.correct + " von " + total * 2;
    write("log-score", count);
    write("log-pairs", result.complete + " von " + total);
    const progress = byId("log-bar");
    progress.max = total * 2;
    progress.value = result.correct;
    progress.setAttribute("aria-valuetext", count + " Fragen eindeutig");
    byId("log-example").hidden = !result.pair;
    if (!result.pair) {
      write("log-comment", "Die gewählten Daten reichen im Testfeld für alle Aufruffragen aus.");
      return;
    }
    write("log-comment", "Diese beiden Läufe können gleich aussehen. Der Testtreiber hat Folgendes aufgezeichnet.");
    const example = (id, index) => {
      const [basal, bolus] = sample.replies[index - 1];
      write("log-" + id, dataset + " · Fall " + index);
      write("log-outcome-" + id, "Basal · " + replies[basal] + "\nBolus · " + replies[bolus]);
    };
    example("a", result.pair.first);
    example("b", result.pair.second);
    const received = result.pair.received.map(m => markerName[m]);
    write("log-received", received.length ? received.join(" → ") : "Keine sichtbare Meldung");
  }
  byId("log-controls").addEventListener("change", showEvidence);
  showEvidence();

  function showLoss() {
    const example = byId("loss").value;
    const [before, after] = data.omissions[example];
    const phrases = { ...replies, unknown: "Unbekannt", notCalled: "Kein Aufruf erfasst" };
    const pair = ([first, second]) => "Basal · " + phrases[first] + "\nBolus · " + phrases[second];
    const result = {
      control: "Beide Fassungen ordnen die Ungewissheit dem Bolusaufruf zu.",
      transition: "Zuvor landete die Ungewissheit beim falschen Aufruf. Jetzt bleibt ein unbestätigter Hinweis ohne Zuordnung.",
      first: "Zuvor fehlte der Basalaufruf. Jetzt bleiben beide Antworten offen, der unbestätigte Hinweis bleibt erhalten.",
      shared: "Beide Fassungen übersehen den Basalaufruf. Hier fehlt auch die Information, dass dieser Programmzweig durchlaufen wurde."
    };
    write("loss-before", pair(before));
    write("loss-after", pair(after));
    write("loss-result", result[example]);
  }
  byId("loss").addEventListener("change", showLoss);
  showLoss();

  function showPossibilities() {
    const active = [...byId("support-controls").querySelectorAll("input:checked")].map(el => el.value);
    const marks = [..."bBoOxy"].filter(mark => active.includes(mark)).join("");
    const word = "+" + marks + byId("support-end").value;
    const pairs = data.possibilities[word][byId("support-model").value];
    const answer = position => {
      if (!pairs.length) return "Widerspruch";
      const values = new Set(pairs.map(pair => pair[position]));
      return values.size === 1 ? replies[pairs[0][position]] : "Offen";
    };
    write("support-basal", answer(0));
    write("support-bolus", answer(1));
    const summary = pairs.length > 1 ? pairs.length + " mögliche Antwortpaare" : "Nur ein mögliches Antwortpaar";
    write("support-count", pairs.length ? summary :
      "Die letzte Rückkehr ohne Fehler und der Fehlerabschluss passen unter dieser Annahme nicht zusammen.");
    byId("support-list").replaceChildren(...pairs.map(([basal, bolus]) => {
      const item = document.createElement("li");
      item.textContent = "Basal · " + replies[basal] + " / Bolus · " + replies[bolus];
      return item;
    }));
  }
  byId("support-controls").addEventListener("change", showPossibilities);
  showPossibilities();

  function drawOutcomes(prefix, row) {
    let start = 0;
    for (const [id, size] of [["good", row.correct], ["open", row.unknown], ["wrong", row.wrong]]) {
      const rect = byId(prefix + "-" + id);
      rect.setAttribute("x", start * 1000 / row.questions);
      rect.setAttribute("width", size * 1000 / row.questions);
      start += size;
    }
    write(prefix + "-correct", number(row.correct) + " richtig");
    write(prefix + "-unknown", number(row.unknown) + " offen");
    write(prefix + "-errors", number(row.wrong) + " falsch");
  }

  function showCallback() {
    const group = byId("witness-group").value;
    const row = data.callbacks[byId("witness-data").value][group];
    const descriptions = {
      complete: "Alle Beobachtungen erreichen Horizon. Die Antwort stimmt in jedem Fall mit dem Testtreiber überein.",
      partial: "Jeder Aufruf ist noch an mindestens einer Stelle belegt. Bei Widersprüchen bleiben beide Antworten offen.",
      previous: "Früher konnte die Ungewissheit beim letzten sichtbaren Aufruf landen. In diesem Versuch passierte das " +
        number(row.wrongUncertainty) + " Mal.",
      hiddenCall: "Die zusätzliche Prüfung verhindert hier den falschen Fehlerort. Vollständig verdeckte Aufrufe können weiter fehlen.",
      absent: "Wir entfernen auch den Beleg aus dem Fehlerrückruf. Alle Antworten bleiben offen. Jede empfangene Ungewissheit bleibt als Hinweis erhalten.",
      swapped: "Wir vertauschen im Beleg die Aufrufart. Bei " + number(row.wrongUncertainty) +
        " Antworten landet eine ausdrückliche Ungewissheit am falschen Aufruf."
    };
    write("witness-total", number(row.questions) + " Fragen aus " + number(row.runs) + " Läufen");
    drawOutcomes("witness", row);
    write("witness-missed", number(row.falseNotCalled));
    write("witness-site", number(row.wrongErrorSite));
    write("witness-context", descriptions[group]);
  }
  byId("witness-controls").addEventListener("change", showCallback);
  showCallback();

  function showHandoff() {
    const first = byId("handoff-first").value;
    const same = byId("handoff-key").value === "same";
    const action = byId("handoff-action").value;
    const seconds = Number(byId("handoff").querySelector("input:checked").value);
    const row = data.notifications.find(r =>
      r.first === first && r.same === same && r.seconds === seconds && r.action === action);
    write("first-loop", "Erster Loop · " + (first === "basal" ? "Basalrate" : "Bolus"));
    write("second-loop", "Zweiter Loop · " + (first === "basal" ? "Bolus" : "Basalrate"));
    write("first-order", row.warnings ? "Auftrag mit Fehler" : "Auftrag erteilt");
    write("second-order", row.secondHeld ? "Kein neuer Auftrag" : "Neuer Auftrag");
    const total = row.adds === 1 ? "Ein Auftrag" : "Zwei Aufträge";
    const context = !row.same ? "Der zweite Alarm hat eine andere Kennung."
      : row.action === "new" ? "Der neue Manager hat keine gespeicherte Zeit."
      : row.action === "retract" ? "Der Rückzug hat die Zeitgrenze zurückgesetzt."
      : row.secondHeld ? "Für diese Kennung waren noch keine fünf Minuten vergangen."
      : "Für diese Kennung waren mindestens fünf Minuten vergangen.";
    write("handoff-result", total + " bei zwei Anforderungen. " + context);
  }
  byId("handoff").addEventListener("change", showHandoff);
  addEventListener("pageshow", showHandoff);
  showHandoff();

  function showBranches() {
    const series = byId("branch-data").value;
    const {hidden, corrupt} = data.loss.branches[series];
    write("branch-total", "Gleiche " + number(hidden.runs) + " Läufe mit je zwei Fragen");
    drawOutcomes("earlier", data.callbacks[series].hiddenCall);
    drawOutcomes("later", hidden);
    write("branch-false", "Getrennte Gegenprobe mit falscher Angabe zum Überspringen. In " +
      number(corrupt.wrongRuns) + " von " + number(corrupt.runs) +
      " Läufen schloss H14 fälschlich einen Aufruf aus.");
  }
  byId("branch-data").addEventListener("change", showBranches);
  addEventListener("pageshow", showBranches);
  showBranches();

  function showEnding() {
    const exit = byId("ending-exit").checked;
    const report = byId("ending-report").checked;
    const key = exit ? (report ? "intact" : "report") : (report ? "exit" : "both");
    const frame = data.demo.endings[key];
    const context = {
      intact: "Der Abschluss belegt die Zuordnung zum Bolus. Der spätere Bericht wiederholt die Ungewissheit.",
      report: "Der Abschluss belegt die Zuordnung zum Bolus. Welche Zeile Trio später markiert hat, bleibt offen.",
      exit: "Der Bericht bewahrt den Hinweis. Er allein zeigt nicht, zu welchem Aufruf die Ungewissheit gehört.",
      both: "Beide Meldungen fehlen. Der Testtreiber hat schon geantwortet. Für das Protokoll sieht es aus, als stünde die Antwort noch aus."
    };
    write("ending-headline", frame.headline);
    write("ending-basal", frame.replies[0]);
    write("ending-bolus", frame.replies[1]);
    write("ending-note", frame.caveat || "");
    byId("ending-note").hidden = !frame.caveat;
    write("ending-context", context[key]);

    const series = byId("ending-data").value;
    const row = data.loss.controls[series][key];
    const total = Object.values(row.uncertainty).reduce((a, b) => a + b, 0);
    const outcome = counts => counts.right ? number(counts.right) + " richtig zugeordnet"
      : counts.unassigned ? number(counts.unassigned) + " ohne Zuordnung erhalten"
      : number(counts.lost) + " verloren";
    write("ending-count", "In " + number(total) + " von " + number(row.runs) + " Läufen aus " +
      series + " meldete der Testtreiber ausdrücklich Ungewissheit. Was blieb von diesen Hinweisen?");
    write("ending-earlier", outcome(row.previousUncertainty));
    write("ending-later", outcome(row.uncertainty));
  }
  byId("ending").addEventListener("change", showEnding);
  addEventListener("pageshow", showEnding);
  showEnding();

  const timePoint = byId("time-point");
  const back = byId("time-back");
  const forward = byId("time-forward");
  const colors = {loopGreen: "grün", loopYellow: "gelb", loopRed: "rot", secondary: "grau"};
  const origins = {
    old: "Der Titel bezieht sich auf die frühere Berechnung von 08:56 Uhr.",
    new: "Der Titel bezieht sich auf die neue Berechnung von 08:59:59 Uhr.",
    null: "Keine als ausgeführt markierte Berechnung ist ausgewählt."
  };
  let lastView;
  function showClocks() {
    const id = Number(byId("time-case").value) + Number(byId("time-prior").value);
    const path = data.times[id];
    const seconds = Number(timePoint.value);
    const next = path.changes.findIndex(change => change.at > seconds);
    const index = (next < 0 ? path.changes.length : next) - 1;
    const current = path.changes[index];
    const previous = seconds > current.at ? index : index - 1;
    back.disabled = previous < 0 || path.changes.length === 1;
    forward.disabled = next < 0;
    if (!back.disabled) back.value = path.changes[previous].at;
    if (!forward.disabled) forward.value = path.changes[next].at;
    write("time-readout", seconds);
    timePoint.setAttribute("aria-valuetext", seconds + (seconds === 1 ? " Sekunde" : " Sekunden") + " seit Abschluss");
    // Keep the live region quiet within an interval. The Swift output is constant there.
    if (current === lastView) return;
    lastView = current;
    write("time-ring", current.label);
    write("time-title", current.title);
    write("time-color", "Ring · " + colors[current.color]);
    byId("time-color").dataset.color = current.color;
    write("time-origin", origins[path.visible]);
    write("time-error", path.error ? "Beim neueren Versuch wurde ein Fehler separat erfasst."
      : "Beim neueren Versuch wurde kein Fehler erfasst.");
    write("time-run", "H1 · Fall " + id);
    write("time-basal", data.demo.phrases[path.calls[0]]);
    write("time-bolus", data.demo.phrases[path.calls[1]]);
  }
  for (const button of [back, forward]) {
    button.addEventListener("click", () => {
      timePoint.value = button.value;
      showClocks();
      if (button.disabled) timePoint.focus({preventScroll: true});
    });
  }
  timePoint.addEventListener("input", showClocks);
  byId("time-case").addEventListener("change", showClocks);
  byId("time-prior").addEventListener("change", showClocks);
  if (Object.hasOwn(data.times, requested + 1)) {
    const prior = rows[requested].prior ? 24 : 0;
    byId("time-case").value = requested + 1 - prior;
    byId("time-prior").value = prior;
    for (const id of ["time-case", "time-prior"]) byId(id).dispatchEvent(new Event("input"));
  }
  addEventListener("pageshow", showClocks);
  showClocks();

  function showErrorSource() {
    const source = byId("error-example").querySelector("input:checked").value;
    const sent = Number(byId("error-send").value);
    const delay = Number(byId("error-delay").value);
    const pair = data.errors.times.find(t => t.sent === sent && t.delay === delay);
    const description = data.errors.details[source];
    write("error-before", pair.original);
    write("error-after", pair.updated);
    write("error-original", description);
    write("error-revised", description);
    write("error-origin", {
      loop: "Hier ist der Loop fehlgeschlagen. Die bisherige Überschrift passt. Der neue Text benennt die Quelle nicht mehr.",
      driver: "Hier kommt die Meldung separat vom Gerät. Der Text sieht genauso aus wie beim manuellen Aufruf.",
      manual: "Hier stammt der Fehler aus dem manuellen Vorgang. Der Text sieht genauso aus wie bei der separaten Gerätemeldung."
    }[source]);
    write("error-minute", !delay ? "Senden und Eintragen fallen im Beispiel zusammen."
      : pair.same ? "Der Status wird später aktualisiert. Die angezeigte Minute bleibt gleich."
      : "Beim Eintragen in den Status hat sich die Minute schon geändert.");
  }
  byId("error-example").addEventListener("change", showErrorSource);
  addEventListener("pageshow", showErrorSource);
  showErrorSource();

  function revealExperiment() {
    const target = byId(location.hash.slice(1));
    if (target?.matches(".experiments details")) target.open = true;
  }
  revealExperiment();
  addEventListener("hashchange", revealExperiment);
})();
