"use strict";
(function () {
  var q = new URLSearchParams(location.search);
  var hospital = q.get("hospital") || "", token = q.get("token") || "";
  var cards = {}, lastSeq = null, conn = null;
  var RANK = { P1: 0, P2: 1, UNKNOWN: 2, P3: 3 };

  function $(id) { return document.getElementById(id); }

  function card(a, cancelled) {
    var transfer = a.transfer_flag === true ? "yes" : (a.transfer_flag === false ? "no" : "not stated");
    var kids = [
      CC.el("div", { class: "row" }, [CC.levelBadge(a.level), a.crew_priority ? CC.priorityBadge(a.crew_priority) : "",
        CC.el("span", { class: "badge sim", text: "simulated" }),
        cancelled ? CC.el("span", { class: "badge", text: "CANCELLED: no longer the pre-alert target" }) : ""]),
      CC.el("div", { class: "big", text: a.eta_from_scene_min == null ? "Drive time from scene: not available"
        : "Drive time from scene to this hospital: about " + Math.round(a.eta_from_scene_min) + " min" }),
      CC.el("div", { class: "hint", text: "free-flow estimate, not live traffic" }),
      CC.el("div", { text: "Mechanism flags: " + (a.mechanism && a.mechanism.length ? a.mechanism.join(", ") : "none given") }),
      CC.el("div", { text: "Possible transfer to another hospital: " + transfer }),
      CC.el("div", { class: "hint", text: "Incident " + a.incident_id + " - sent " + CC.time(a.sent_at) }),
    ];
    return CC.el("article", { class: "card" + (cancelled ? " cancelled" : ""), "aria-label": "Pre-alert " + a.incident_id }, kids);
  }

  function render() {
    var box = $("cards");
    box.textContent = "";
    var ids = Object.keys(cards).sort(function (x, y) {
      var a = cards[x], b = cards[y];
      if (a.cancelled !== b.cancelled) return a.cancelled ? 1 : -1;
      return (RANK[a.data.level] - RANK[b.data.level]) || String(a.data.sent_at).localeCompare(String(b.data.sent_at));
    });
    if (!ids.length) box.appendChild(CC.el("p", { class: "note", text: "No pre-alerts. Nothing is expected at this hospital." }));
    ids.forEach(function (id) { box.appendChild(card(cards[id].data, cards[id].cancelled)); });
  }

  function onMessage(msg) {
    if (msg.type === "hb") {
      if (lastSeq != null && msg.seq > lastSeq) conn.reconnect();
      return;
    }
    if (msg.type === "hello") return;
    if (msg.type === "snapshot") {
      cards = {};
      (msg.payload.prealerts || []).forEach(function (a) { cards[a.incident_id] = { data: a, cancelled: false }; });
      lastSeq = msg.seq;
      render();
      return;
    }
    if (lastSeq != null && msg.seq <= lastSeq) return;
    if (lastSeq != null && msg.seq !== lastSeq + 1) { conn.reconnect(); return; }
    lastSeq = msg.seq;
    if (msg.type === "prealert.stage1") cards[msg.payload.incident_id] = { data: msg.payload, cancelled: false };
    if (msg.type === "prealert.cancelled" && cards[msg.payload.incident_id]) cards[msg.payload.incident_id].cancelled = true;
    render();
  }

  CC.loadConfig().then(function () {
    var h = CC.hospitals[hospital];
    $("title").textContent = "Pre-alerts for " + (h ? CC.hospitalLabel(hospital) : hospital || "(no hospital in link)");
  });
  render();
  setInterval(function () { CC.chips($("chips")); }, 1000);
  CC.chips($("chips"));
  conn = CC.connect("/ws/t3/hospital/" + encodeURIComponent(hospital) + "?token=" + encodeURIComponent(token), onMessage);
})();
