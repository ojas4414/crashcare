"use strict";
(function () {
  var el = CC.el;
  var S = {
    incidents: {}, ambulances: {}, selected: null, lastSeq: null, skew: 0, detail: null, proposal: null, proposalAt: 0,
    prealerts: {}, routes: [], routeCache: {}, token: 0, busy: false, msg: { text: "", err: false }, fresh: {}, resyncing: false,
    form: { reject: "FALSE_ALARM", crew: "", stabilise: false, hospital: "", capable: null, transferTo: "", overrideTo: "", overrideReason: "", sim: "" },
  };
  var map = null;
  var LEVEL_RANK = { P1: 0, P2: 1, UNKNOWN: 2, P3: 3 };
  var PRIORITY_RANK = { RED: 0, YELLOW: 1, GREEN: 3 };
  var STATUS_TEXT = {
    REPORTED: "Unconfirmed", CONFIRMED: "Confirmed, no ambulance yet", DISPATCHED: "Ambulance assigned", ON_SCENE: "On scene",
    TRANSPORTING: "Transporting", AT_HOSPITAL: "At first hospital", TRANSFER: "Transfer step", AT_CAPABLE: "At capable hospital",
    CLOSED: "Closed", REJECTED: "Rejected",
  };
  var NEEDS = { REPORTED: 1, CONFIRMED: 1 };
  var DONE = { CLOSED: 1, REJECTED: 1 };
  var PAST_TRANSPORT = { AT_HOSPITAL: 1, TRANSFER: 1, AT_CAPABLE: 1, CLOSED: 1 };
  var OVERRIDE_OK = { DISPATCHED: 1, ON_SCENE: 1, TRANSPORTING: 1 };
  var ADVANCING = ["DISPATCHED", "ON_SCENE", "TRANSPORTING", "AT_HOSPITAL", "TRANSFER", "AT_CAPABLE"];
  var OVERRIDE_TEXT = {
    CREW_REQUEST_STABILISE_FIRST: "Crew asked to stabilise first", ROAD_BLOCKED_OR_ETA_WRONG: "Road blocked or ETA wrong",
    HOSPITAL_CALLED_NOT_ACCEPTING: "Hospital called, not accepting", LOCAL_PROTOCOL: "Local protocol", OTHER: "Other",
  };
  var REJECT_TEXT = { FALSE_ALARM: "False alarm", DUPLICATE: "Duplicate", OTHER: "Other" };
  var TS_ROWS = [["t0", "Crash (t0)"], ["t_report", "Alert received"], ["t_confirm", "Confirmed"], ["t_dispatch", "Dispatched"],
    ["t_scene", "On scene"], ["t_depart", "Left scene"], ["t_hosp1", "At first hospital"], ["t_capable", "At capable hospital"]];

  function $(id) { return document.getElementById(id); }
  function serverNow() { return Date.now() - S.skew; }
  function waitSeconds(inc) { return (serverNow() - Date.parse(inc.ts.t_report)) / 1000; }
  function selectedIncident() { return S.incidents[S.selected] || null; }

  function rank(inc) {
    return inc.crew_priority ? PRIORITY_RANK[inc.crew_priority] : LEVEL_RANK[inc.level];
  }
  function byUrgency(a, b) {
    return (rank(a) - rank(b)) || String(a.ts.t_report).localeCompare(String(b.ts.t_report));
  }

  function badges(inc) {
    var out = [];
    if (inc.replayed) out.push(el("span", { class: "badge sim", text: "replayed" }));
    if (inc.synthetic) out.push(el("span", { class: "badge sim", text: "synthetic" }));
    return out;
  }

  function waitInfo(inc) {
    var s = waitSeconds(inc), t = CC.ago(s * 1000);
    if (s >= 120) return { cls: "red", text: "‼ OVERDUE: unconfirmed for " + t };
    if (s >= 60) return { cls: "amber", text: "⚠ unconfirmed for " + t + " (over 60 s)" };
    return { cls: "", text: "unconfirmed for " + t };
  }

  function updateWaits() {
    Object.keys(S.incidents).forEach(function (id) {
      var inc = S.incidents[id], row = document.querySelector('[data-wait="' + id + '"]');
      if (!row || inc.status !== "REPORTED") return;
      var w = waitInfo(inc), button = row.parentNode;
      row.textContent = w.text;
      button.classList.remove("amber", "red");
      if (w.cls) button.classList.add(w.cls);
    });
    document.querySelectorAll("[data-age]").forEach(function (n) {
      n.textContent = CC.ago(Date.now() - Number(n.getAttribute("data-age")));
    });
  }

  function renderQueue() {
    var active = document.activeElement, focus = active && active.getAttribute ? active.getAttribute("data-id") : null;
    var box = $("queue");
    box.textContent = "";
    var all = Object.keys(S.incidents).map(function (id) { return S.incidents[id]; });
    var groups = [
      ["Needs a decision", all.filter(function (i) { return NEEDS[i.status]; })],
      ["In progress", all.filter(function (i) { return !NEEDS[i.status] && !DONE[i.status]; })],
      ["Closed or rejected", all.filter(function (i) { return DONE[i.status]; })],
    ];
    if (!all.length) box.appendChild(el("p", { text: "No incidents. New alerts appear here." }));
    groups.forEach(function (g) {
      if (!g[1].length) return;
      box.appendChild(el("h3", { text: g[0] + " (" + g[1].length + ")" }));
      var ul = el("ul", { class: "queue" });
      g[1].sort(byUrgency).forEach(function (inc) {
        var sub = el("span", { class: "sub" }, [STATUS_TEXT[inc.status] + " "].concat(badges(inc)));
        var kids = [CC.levelBadge(inc.level), " " + inc.incident_id + " km " + (inc.location.km == null ? "?" : inc.location.km), sub];
        if (inc.crew_priority) kids.splice(1, 0, " ", CC.priorityBadge(inc.crew_priority));
        if (inc.status === "REPORTED") kids.push(el("span", { class: "sub", "data-wait": inc.incident_id }));
        var fresh = S.fresh[inc.incident_id] && Date.now() - S.fresh[inc.incident_id] < 2000 && inc.level === "P1";
        var button = el("button", {
          type: "button", class: "qrow" + (DONE[inc.status] ? " closed" : "") + (fresh ? " flash" : ""), "data-id": inc.incident_id,
          "aria-pressed": inc.incident_id === S.selected ? "true" : "false", onclick: function () { select(inc.incident_id); },
        }, kids);
        ul.appendChild(el("li", {}, [button]));
      });
      box.appendChild(ul);
    });
    updateWaits();
    if (focus) {
      var again = document.querySelector('[data-id="' + focus + '"]');
      if (again) again.focus();
    }
  }

  function select(id) {
    S.selected = id;
    S.proposal = null;
    S.detail = null;
    S.msg = { text: "", err: false };
    ["hospital", "transferTo", "overrideTo", "overrideReason", "crew"].forEach(function (k) { S.form[k] = ""; });
    S.form.capable = null;
    S.form.stabilise = false;
    renderQueue();
    renderDecision();
    renderTimeline();
    loadDetail();
  }

  function pickDefault() {
    if (S.selected && S.incidents[S.selected]) return;
    var open = Object.keys(S.incidents).map(function (id) { return S.incidents[id]; }).filter(function (i) { return !DONE[i.status]; });
    open.sort(function (a, b) { return (NEEDS[b.status] ? 1 : 0) - (NEEDS[a.status] ? 1 : 0) || byUrgency(a, b); });
    if (open.length) select(open[0].incident_id);
    else { S.selected = null; renderQueue(); renderDecision(); renderTimeline(); drawMap(); }
  }

  function loadDetail() {
    var id = S.selected, token = ++S.token;
    if (!id) return;
    Promise.all([CC.api("GET", "/t3/incidents/" + id), CC.api("GET", "/t3/incidents/" + id + "/proposal")]).then(function (res) {
      if (token !== S.token) return;
      S.detail = res[0].ok ? res[0].data : null;
      S.proposal = res[1].ok ? res[1].data : null;
      S.proposalAt = Date.now();
      if (S.proposal) CC.link.eta = S.proposal.eta_source;
      renderDecision();
      renderTimeline();
      loadRoutes(token);
    });
  }

  function loadRoutes(token) {
    var inc = selectedIncident(), p = S.proposal;
    if (!inc || !p || !p.scene_point_id) { S.routes = []; drawMap(); return; }
    var wanted = [[p.scene_point_id, p.recommended.hospital_id, "#0b3d91", 5, false]];
    if (p.nearest.hospital_id !== p.recommended.hospital_id) wanted.push([p.scene_point_id, p.nearest.hospital_id, "#555", 3, true]);
    var amb = inc.ambulance_id ? S.ambulances[inc.ambulance_id] : (p.ambulance && S.ambulances[p.ambulance.ambulance_id]);
    if (amb && amb.point_id && amb.point_id !== p.scene_point_id) wanted.push([amb.point_id, p.scene_point_id, "#000", 2, true]);
    Promise.all(wanted.map(function (w) {
      var key = w[0] + "|" + w[1];
      if (S.routeCache[key]) return S.routeCache[key];
      return CC.api("GET", "/t3/route?from=" + w[0] + "&to=" + w[1]).then(function (r) {
        if (r.ok) S.routeCache[key] = r.data;
        return r.ok ? r.data : null;
      });
    })).then(function (routes) {
      if (token !== S.token) return;
      S.routes = [];
      routes.forEach(function (r, i) {
        if (r) S.routes.push({ geometry: r.geometry, source: r.source, colour: wanted[i][2], width: wanted[i][3], dotted: wanted[i][4] });
      });
      drawMap();
    });
  }

  function drawMap() {
    if (!map) return;
    var inc = selectedIncident(), p = S.proposal;
    var state = { routes: S.routes, ambulances: Object.keys(S.ambulances).map(function (k) { return S.ambulances[k]; }) };
    if (inc && p) {
      state.scene = p.scene_point_id;
      state.nearest = p.nearest.hospital_id;
      state.recommended = p.recommended.hospital_id;
      state.prealert = (inc.assignment && inc.assignment.prealert_hospital_id) || p.prealert_hospital_id;
    }
    map.draw(state);
    var straight = S.routes.some(function (r) { return r.source === "straightline"; });
    $("mapnote").textContent = !S.routes.length ? "No route drawn." : (straight
      ? "ESTIMATE: at least one route is a straight line (no cached road geometry), drawn dashed."
      : "Routes are cached road geometry (free-flow estimate, not live traffic).");
  }

  function errorText(r) {
    if (r.status === 409) return "Not allowed now" + (r.data.status ? " (incident is " + r.data.status + ")" : "") + ": " + (r.data.error || "conflict") + ".";
    if (r.status === 404) return "Not found.";
    if (r.status === 422) return "Not accepted: " + (r.data.error || "invalid input") + ".";
    return "Error " + r.status + ".";
  }

  function send(path, body, done) {
    if (S.busy) return;
    S.busy = true;
    S.msg = { text: "Sending...", err: false };
    renderDecision();
    CC.api("POST", path, body).then(function (r) {
      S.busy = false;
      if (r.ok) {
        S.msg = { text: done + (r.data.already_applied ? " (already applied)" : ""), err: false };
        if (r.data.incident) S.incidents[r.data.incident.incident_id] = r.data.incident;
      } else S.msg = { text: errorText(r), err: true };
      renderQueue();
      loadDetail();
    }, function () {
      S.busy = false;
      S.msg = { text: "Server not reachable. Nothing was sent.", err: true };
      renderDecision();
    });
  }

  function button(label, primary, fn, disabled) {
    return el("button", { type: "button", class: primary ? "primary" : "", disabled: !!disabled || S.busy, onclick: fn, text: label });
  }

  function dropdown(options, value, onchange, label) {
    var s = el("select", { "aria-label": label, onchange: function () { onchange(s.value); } }, options.map(function (o) {
      return el("option", { value: o[0], selected: o[0] === value, text: o[1] });
    }));
    return s;
  }

  function hospitalOptions() {
    return CC.cfg.hospitals.map(function (h) { return [h.id, h.id + " " + h.name + " (" + h.tier_label + ")"]; });
  }

  function yesNo(v) { return v === "yes" ? "yes (assumed)" : (v === "no" ? "no (assumed)" : "unknown (treated as not designated)"); }

  function hospitalTable(p) {
    var n = p.nearest, r = p.recommended, hn = CC.hospitals[n.hospital_id], hr = CC.hospitals[r.hospital_id];
    function cells(h, x) {
      return [h.id + " " + h.name, h.tier_label, "about " + Math.round(x.eta_min) + " min (free-flow estimate)", h.assumed_capable ? "yes" : "no", yesNo(h.designated)];
    }
    var a = cells(hn, n), b = cells(hr, r), names = ["Hospital", "Tier", "Drive time from scene", "Assumed-capable", "PM-RAHAT designated"];
    var rows = names.map(function (name, i) {
      return el("tr", {}, [el("th", { scope: "row", text: name }), el("td", { text: a[i] }), el("td", { text: b[i] })]);
    });
    var diff = n.hospital_id === r.hospital_id ? "Same hospital: the nearest emergency department is the recommendation."
      : "Recommended is " + p.eta_diff_min.toFixed(1) + " min further than the nearest (free-flow estimate).";
    rows.push(el("tr", {}, [el("th", { scope: "row", text: "ETA difference" }), el("td", { colspan: 2, text: diff })]));
    return el("table", { class: "compare" }, [
      el("caption", { class: "hint", text: "Tiers are assumed. Not a rating of any hospital." }),
      el("thead", {}, [el("tr", {}, [el("th", { text: "" }), el("th", { scope: "col", text: "NEAREST emergency department" }), el("th", { scope: "col", text: "RECOMMENDED" })])]),
      el("tbody", {}, rows),
    ]);
  }

  function signed(x, earlier, later) {
    if (x === 0) return "no difference";
    return x == null ? "not comparable" : (x > 0 ? x.toFixed(1) + " min " + earlier : (-x).toFixed(1) + " min " + later);
  }

  function compareBlock(c) {
    if (!c) return el("p", { class: "hint", text: "No M2 / M3 comparison available." });
    function row(name, o) {
      return el("tr", {}, [el("th", { scope: "row", text: name }), el("td", { text: o.hospital_id }),
        el("td", { text: CC.minutes(o.m3_min) }), el("td", { text: o.m2_min == null ? "no capable hospital in data" : CC.minutes(o.m2_min) })]);
    }
    return el("div", {}, [
      el("table", { class: "compare" }, [
        el("caption", { class: "hint", text: "Simulated, demo. Assumed tiers. Not outcomes." }),
        el("thead", {}, [el("tr", {}, [el("th", { text: "Route option" }), el("th", { text: "First hospital" }),
          el("th", { text: "M3 to first hospital (simulated, demo)" }), el("th", { text: "M2 to capable hospital (simulated, demo)" })])]),
        el("tbody", {}, [row("Nearest, then transfer", c.nearest), row("Direct", c.direct)]),
      ]),
      el("div", { text: "M2: direct is " + signed(c.gain_m2_min, "earlier", "later") + ". M3: direct is " + signed(c.cost_m3_min == null ? null : -c.cost_m3_min, "earlier", "later") + "." }),
      el("div", { class: "hint", text: "Assumes " + c.assumptions.scene_min + " min on scene and a " + c.assumptions.refer_delay_min + " min inter-hospital transfer delay (ASSUMPTION)." }),
    ]);
  }

  function nextStep(inc) {
    var t = {
      REPORTED: "Next: confirm the alert, or reject it with a reason.",
      CONFIRMED: "Next: accept the proposed ambulance. Nothing is sent until you accept.",
      DISPATCHED: "Next: mark the ambulance on scene (demo steps).", ON_SCENE: "Next: set crew priority and depart.",
      TRANSPORTING: "Next: record the first hospital reached.",
      AT_HOSPITAL: inc.first_hospital_capable ? "Next: close the incident." : "Next: start the transfer to a capable hospital.",
      TRANSFER: "Next: record arrival at the capable hospital.", AT_CAPABLE: "Next: close the incident.",
      CLOSED: "This incident is closed.", REJECTED: "This incident was rejected.",
    }[inc.status];
    return el("p", { class: "hint", text: t });
  }

  function simInput() {
    var i = el("input", { type: "number", min: 0, step: "any", value: S.form.sim, "aria-label": "demo clock: simulated minutes",
      oninput: function () { S.form.sim = i.value; } });
    return el("label", {}, ["Demo clock: simulated minutes ", i, el("span", { class: "hint", text: " (empty = real time; timestamps then show simulated incident time)" })]);
  }

  function advance(action, extra, done) {
    var body = Object.assign({ action: action }, extra || {});
    if (S.form.sim !== "") body.sim_minutes = Number(S.form.sim);
    send("/t3/incidents/" + S.selected + "/advance", body, done);
  }

  function actions(inc, p) {
    var id = inc.incident_id, f = S.form, box = el("div", {});
    var rec = p ? p.recommended.hospital_id : "";
    if (inc.status === "REPORTED") {
      box.appendChild(el("div", { class: "row" }, [button("Confirm incident", true, function () { send("/t3/incidents/" + id + "/confirm", {}, "Confirmed."); })]));
      box.appendChild(el("div", { class: "hint", text: "Confirming marks the alert as real and computes the proposal. No ambulance is sent." }));
      box.appendChild(el("div", { class: "row" }, [
        dropdown(CC.cfg.reject_codes.map(function (c) { return [c, REJECT_TEXT[c] || c]; }), f.reject, function (v) { f.reject = v; }, "Reject reason"),
        button("Reject alert", false, function () { send("/t3/incidents/" + id + "/reject", { reason: f.reject }, "Rejected."); }),
      ]));
      box.appendChild(el("div", { class: "hint", text: "Rejecting removes the alert from the open queue with the chosen reason; the reason is logged." }));
    }
    if (inc.status === "CONFIRMED") {
      var amb = p && p.ambulance;
      box.appendChild(el("div", { class: "row" }, [button(amb ? "Accept assignment: " + amb.ambulance_id : "Accept assignment (no free ambulance)", true,
        function () { send("/t3/incidents/" + id + "/assignment/accept", { ambulance_id: amb.ambulance_id }, "Assignment accepted."); }, !amb)]));
      box.appendChild(el("div", { class: "hint", text: amb ? "Accepting assigns " + amb.ambulance_id + ", records the dispatch time and sends a simulated pre-alert to "
        + (p.prealert_hospital_id || "no hospital") + "." : "No free ambulance is known, so nothing can be assigned." }));
    }
    if (ADVANCING.indexOf(inc.status) >= 0) {
      box.appendChild(el("h3", { text: "Advance (demo steps)" }));
      box.appendChild(el("div", { class: "row" }, [simInput()]));
    }
    if (inc.status === "DISPATCHED") box.appendChild(el("div", { class: "row" }, [button("Ambulance on scene", true, function () { advance("scene", {}, "On scene."); })]));
    if (inc.status === "ON_SCENE") {
      box.appendChild(el("div", { class: "row" }, [
        dropdown([["", "Choose crew priority"]].concat(CC.cfg.crew_priorities.map(function (c) { return [c, CC.SYMBOL[c] + " " + c]; })), f.crew, function (v) { f.crew = v; renderDecision(); }, "Crew priority"),
        el("label", {}, [el("input", { type: "checkbox", checked: f.stabilise, onchange: function (e) { f.stabilise = e.target.checked; } }), " Stabilise first"]),
        button("Depart for hospital", true, function () { advance("depart", { crew_priority: f.crew, stabilise_first: f.stabilise }, "Departed. Recommendation recomputed."); }, !f.crew),
      ]));
    }
    if (inc.status === "TRANSPORTING") {
      var h = f.hospital || rec, cap = f.capable == null ? !!(CC.hospitals[h] && CC.hospitals[h].assumed_capable) : f.capable;
      box.appendChild(el("div", { class: "row" }, [
        dropdown(hospitalOptions(), h, function (v) { f.hospital = v; f.capable = null; renderDecision(); }, "First hospital reached"),
        el("label", {}, [el("input", { type: "checkbox", checked: cap, onchange: function (e) { f.capable = e.target.checked; } }), " It is a capable hospital"]),
        button("Arrived at hospital", true, function () { advance("hospital", { hospital_id: h, capable: cap }, "Arrived at hospital."); }),
      ]));
    }
    if (inc.status === "AT_HOSPITAL") {
      if (inc.first_hospital_capable) box.appendChild(el("div", { class: "row" }, [button("Close incident", true, function () { advance("close", {}, "Closed."); })]));
      else {
        var to = f.transferTo || (p && p.prealert_hospital_id) || rec;
        box.appendChild(el("div", { class: "row" }, [
          dropdown(hospitalOptions(), to, function (v) { f.transferTo = v; }, "Transfer to hospital"),
          button("Start transfer", true, function () { advance("transfer", { to_hospital_id: f.transferTo || to }, "Transfer step recorded."); }),
        ]));
      }
    }
    if (inc.status === "TRANSFER") box.appendChild(el("div", { class: "row" }, [button("Arrived at capable hospital", true, function () { advance("capable", {}, "Arrived at capable hospital."); })]));
    if (inc.status === "AT_CAPABLE") box.appendChild(el("div", { class: "row" }, [button("Close incident", true, function () { advance("close", {}, "Closed."); })]));
    if (OVERRIDE_OK[inc.status]) {
      var current = (inc.assignment && (inc.assignment.destination_hospital_id || (inc.assignment.recommended || {}).hospital_id)) || "";
      var ok = f.overrideTo && f.overrideTo !== current && f.overrideReason;
      box.appendChild(el("h3", { text: "Override destination" }));
      box.appendChild(el("div", { class: "row" }, [
        dropdown([["", "Choose hospital"]].concat(hospitalOptions()), f.overrideTo, function (v) { f.overrideTo = v; renderDecision(); }, "Override hospital"),
        dropdown([["", "Choose reason"]].concat(CC.cfg.override_codes.map(function (c) { return [c, OVERRIDE_TEXT[c] || c]; })), f.overrideReason, function (v) { f.overrideReason = v; renderDecision(); }, "Override reason"),
        button("Override", false, function () { send("/t3/incidents/" + id + "/assignment/override", { to_hospital_id: f.overrideTo, reason: f.overrideReason }, "Destination overridden."); }, !ok),
      ]));
      box.appendChild(el("div", { class: "hint", text: "Current destination: " + (current ? CC.hospitalLabel(current) : "none") + ". Overriding moves the pre-alert to the new hospital and logs the reason code." }));
    }
    return box;
  }

  function renderDecision() {
    var box = $("decision");
    box.textContent = "";
    var inc = selectedIncident();
    if (!inc) { box.appendChild(el("p", { text: "No incident selected." })); return; }
    var loc = inc.location;
    box.appendChild(el("div", { class: "row" }, [CC.levelBadge(inc.level), inc.crew_priority ? CC.priorityBadge(inc.crew_priority) : "", el("strong", { text: inc.incident_id }),
      el("span", { text: "km " + (loc.km == null ? "?" : loc.km) + " - " + STATUS_TEXT[inc.status] })].concat(badges(inc))));
    var detail = ["Source: " + inc.source + (inc.camera_id ? " (" + inc.camera_id + ")" : ""), "Mechanism: " + (inc.mechanism.length ? inc.mechanism.join(", ") : "none given"),
      "Casualties: " + (inc.casualty_count == null ? "not given" : inc.casualty_count)];
    box.appendChild(el("div", { class: "hint", text: detail.join(" | ") }));
    box.appendChild(nextStep(inc));
    var p = S.proposal;
    if (p) {
      box.appendChild(el("div", { class: "hint" }, ["Proposal " + (p.stage === "final" ? "(final priority)" : "(provisional, from alert level)") + " computed ",
        el("span", { "data-age": S.proposalAt }), " ago. ETA source: " + (p.eta_source === "straightline" ? "ESTIMATE (straight line)" : "precomputed matrix") + "."]));
      if (PAST_TRANSPORT[inc.status]) box.appendChild(el("p", { class: "note", text: "The patient has already moved on. This is the from-scene recommendation, recomputed with the latest crew priority, shown for reference only." }));
      box.appendChild(hospitalTable(p));
      box.appendChild(el("div", { class: "reason", role: "note", text: p.reason }));
      box.appendChild(compareBlock(p.compare));
      var pre = S.prealerts[inc.incident_id];
      box.appendChild(el("p", {}, [
        el("strong", { text: p.transfer_flag ? "⇄ TRANSFER FLAGGED. " : "No transfer expected. " }),
        "Pre-alert target: " + (p.prealert_hospital_id ? CC.hospitalLabel(p.prealert_hospital_id) : "none") + ". ",
        pre ? "Pre-alert sent to " + pre.hospital_id + " at " + CC.time(pre.sent_at) + " (simulated)." : "",
      ]));
      box.appendChild(el("p", { text: inc.ambulance_id ? "Ambulance assigned: " + inc.ambulance_id + "."
        : (p.ambulance ? "Proposed ambulance: " + p.ambulance.ambulance_id + ", about " + Math.round(p.ambulance.eta_to_scene_min) + " min to scene (free-flow estimate)."
          : "No free ambulance.") }));
    } else {
      box.appendChild(el("p", { class: "note", text: "No proposal available for this incident (no scene position or no ETA data)." }));
    }
    box.appendChild(actions(inc, p));
    box.appendChild(el("div", { class: "msg" + (S.msg.err ? " err" : ""), role: "status", text: S.msg.text }));
    updateWaits();
  }

  function renderTimeline() {
    var box = $("timeline");
    box.textContent = "";
    var inc = selectedIncident();
    if (!inc) { box.appendChild(el("p", { text: "Select an incident." })); return; }
    box.appendChild(el("div", { class: "row" }, badges(inc)));
    if (inc.simulated_motion) box.appendChild(el("p", { class: "hint", text: "Times after the first step use the demo clock: simulated incident time." }));
    var t0 = inc.ts.t0;
    var rows = TS_ROWS.filter(function (r) { return inc.ts[r[0]]; }).map(function (r) {
      var mins = r[0] === "t0" ? "" : " (+" + (((Date.parse(inc.ts[r[0]]) - Date.parse(t0)) / 60000).toFixed(1)) + " min)";
      return el("tr", {}, [el("th", { scope: "row", text: r[1] }), el("td", { text: CC.time(inc.ts[r[0]]) + mins })]);
    });
    box.appendChild(el("table", { class: "timeline" }, [el("tbody", {}, rows)]));
    var d = S.detail, tag = inc.simulated_motion ? " (simulated clock)" : "";
    if (d) {
      var m = [["M1 alert to dispatch", d.m1, inc.replayed ? " (demo timing, replayed)" : ""], ["M2 to capable hospital", d.m2, tag], ["M3 to first hospital", d.m3, tag]];
      box.appendChild(el("h3", { text: "Minutes" }));
      m.forEach(function (x) { box.appendChild(el("div", { text: x[0] + ": " + (x[1] == null ? "not yet" : x[1].toFixed(1) + " min") + x[2] })); });
      box.appendChild(el("h3", { text: "Events" }));
      var ev = d.timeline.slice(-10).map(function (e) {
        return el("tr", {}, [el("td", { text: CC.time(e.at) }), el("td", { text: e.kind + (e.to_status ? " → " + e.to_status : "") })]);
      });
      box.appendChild(el("table", { class: "timeline" }, [el("tbody", {}, ev)]));
    }
  }

  function exportLog() {
    var inc = selectedIncident();
    if (!inc) return;
    var p = S.proposal, d = S.detail, a = inc.assignment || {};
    var lines = [CC.cfg.banner, "", "Incident " + inc.incident_id, "Status: " + inc.status, "Alert level: " + inc.level + " (set by " + inc.level_set_by + ")",
      "Crew priority: " + (inc.crew_priority || "not set") + "; stabilise first: " + (inc.stabilise_first ? "yes" : "no"),
      "Source: " + inc.source + "; replayed: " + (inc.replayed ? "yes" : "no") + "; synthetic: " + (inc.synthetic ? "yes" : "no"),
      "Location: " + (inc.location.point_id || "no point") + ", km " + inc.location.km, "Mechanism flags: " + (inc.mechanism.join(", ") || "none"),
      "Ambulance: " + (inc.ambulance_id || "none")];
    if (p) {
      lines.push("Nearest emergency department: " + CC.hospitalLabel(p.nearest.hospital_id), "Recommended: " + CC.hospitalLabel(p.recommended.hospital_id),
        "Reason code: " + p.reason_code, "Reason: " + p.reason, "ETA source: " + p.eta_source + " (free-flow estimate)", "Transfer flagged: " + (p.transfer_flag ? "yes" : "no"));
      if (p.compare) lines.push("Simulated, demo: M3 nearest " + p.compare.nearest.m3_min + " min, M3 direct " + p.compare.direct.m3_min + " min, M2 nearest " + p.compare.nearest.m2_min + " min, M2 direct " + p.compare.direct.m2_min + " min");
    }
    if (a.prealert_hospital_id) lines.push("Pre-alert target: " + a.prealert_hospital_id + " (simulated)");
    lines.push("", "Timestamps" + (inc.simulated_motion ? " (after the first step: simulated incident time)" : "") + ":");
    TS_ROWS.forEach(function (r) { lines.push("  " + r[0] + ": " + (inc.ts[r[0]] || "-")); });
    if (d) lines.push("M1: " + d.m1 + " min; M2: " + d.m2 + " min; M3: " + d.m3 + " min");
    lines.push("", "Overrides:");
    inc.override_log.forEach(function (o) { lines.push("  " + o.at + " " + o.from + " -> " + o.to + " " + o.reason); });
    lines.push("", "Timeline:");
    ((d && d.timeline) || []).forEach(function (e) { lines.push("  " + e.at + " " + e.kind + " " + e.actor + " " + (e.from_status || "") + " -> " + (e.to_status || "")); });
    var url = URL.createObjectURL(new Blob([lines.join("\n") + "\n"], { type: "text/plain" }));
    var link = el("a", { href: url, download: inc.incident_id + "-log.txt" });
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function applySnapshot(payload, seq) {
    S.incidents = {};
    payload.incidents.forEach(function (i) { S.incidents[i.incident_id] = i; });
    S.ambulances = {};
    payload.ambulances.forEach(function (a) { S.ambulances[a.ambulance_id] = a; });
    S.lastSeq = seq;
    if (S.selected && !S.incidents[S.selected]) { S.selected = null; S.prealerts = {}; }
    renderQueue();
    if (S.selected) { renderDecision(); loadDetail(); } else pickDefault();
    drawMap();
  }

  function resync() {
    if (S.resyncing) return;
    S.resyncing = true;
    CC.api("GET", "/t3/snapshot").then(function (r) {
      S.resyncing = false;
      if (r.ok) applySnapshot(r.data, r.data.seq);
    }, function () { S.resyncing = false; });
  }

  function showNote(text) {
    var n = $("note");
    n.hidden = !text;
    n.textContent = text || "";
  }

  function onMessage(msg) {
    var t = msg.type, p = msg.payload;
    if (t === "hello") {
      S.skew = Date.now() - Date.parse(msg.ts);
      CC.link.eta = p.eta_source;
      return;
    }
    if (t === "snapshot") { applySnapshot(p, msg.seq); return; }
    if (t === "hb") { if (S.lastSeq != null && msg.seq > S.lastSeq) resync(); return; }
    if (S.lastSeq != null && msg.seq <= S.lastSeq) return;
    var gap = S.lastSeq != null && msg.seq !== S.lastSeq + 1;
    S.lastSeq = msg.seq;
    if (t === "incident.created" || t === "incident.updated") {
      if (t === "incident.created") S.fresh[p.incident_id] = Date.now();
      S.incidents[p.incident_id] = p;
      renderQueue();
      if (!S.selected) pickDefault();
      else if (p.incident_id === S.selected) loadDetail();
    } else if (t === "assignment.proposed" || t === "assignment.updated") {
      if (p.incident_id === S.selected) loadDetail();
    } else if (t === "ambulance.updated") {
      S.ambulances[p.ambulance_id] = p;
      drawMap();
    } else if (t === "prealert.status") {
      S.prealerts[p.incident_id] = p;
      if (p.incident_id === S.selected) renderDecision();
    } else if (t === "system.status") {
      CC.link.eta = p.eta_source;
      S.routeCache = {};
      showNote(p.eta_source === "straightline"
        ? "ETA source changed to straight-line ESTIMATE: drive times are rough and routes are straight lines."
        : "ETA source is back to the precomputed matrix.");
      loadDetail();
    }
    if (gap) resync();
  }

  function demoControls() {
    $("demo").hidden = false;
    function demoCase(n) {
      CC.api("POST", "/t3/demo/case/" + n).then(function (r) {
        if (r.ok) { S.incidents[r.data.incident.incident_id] = r.data.incident; select(r.data.incident.incident_id); }
        else { S.msg = { text: errorText(r), err: true }; renderDecision(); }
      });
    }
    $("case1").addEventListener("click", function () { demoCase(1); });
    $("case2").addEventListener("click", function () { demoCase(2); });
    $("reset").addEventListener("click", function () {
      S.prealerts = {};
      CC.api("POST", "/t3/demo/reset", {}).then(function () { showNote(""); });
    });
    var fault = $("fault");
    function faultLabel() {
      var on = CC.link.eta === "straightline";
      fault.setAttribute("aria-pressed", on ? "true" : "false");
      fault.textContent = "DEMO: fault injection (" + (on ? "ON: ETA matrix switched off" : "off") + ")";
    }
    fault.addEventListener("click", function () {
      CC.api("POST", "/t3/demo/fault", { matrix_off: CC.link.eta !== "straightline" }).then(function (r) {
        if (r.ok) { CC.link.eta = r.data.eta_source; faultLabel(); }
        else { S.msg = { text: errorText(r), err: true }; renderDecision(); }
      });
    });
    setInterval(faultLabel, 1000);
    faultLabel();
    var pick = $("hospitalPick");
    CC.cfg.hospitals.forEach(function (h) { pick.appendChild(el("option", { value: h.id, text: h.id + " " + h.name })); });
    $("openHospital").addEventListener("click", function () {
      CC.api("GET", "/t3/demo/tokens").then(function (r) {
        if (r.ok) window.open("hospital.html?hospital=" + encodeURIComponent(pick.value) + "&token=" + encodeURIComponent(r.data[pick.value]), "_blank");
      });
    });
  }

  CC.loadConfig().then(function (cfg) {
    map = new CC.Map($("map"), cfg);
    if (cfg.demo) demoControls();
    $("export").addEventListener("click", exportLog);
    renderQueue();
    renderDecision();
    renderTimeline();
    drawMap();
    CC.connect("/ws/t3", onMessage);
  });
  setInterval(function () { CC.chips($("chips")); updateWaits(); }, 1000);
  CC.chips($("chips"));
})();
