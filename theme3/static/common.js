"use strict";
var CC = { link: { connected: false, last: 0, eta: "precomputed" }, cfg: null, hospitals: {} };

CC.el = function (tag, attrs, kids) {
  var node = document.createElement(tag);
  Object.keys(attrs || {}).forEach(function (k) {
    if (k === "text") node.textContent = attrs[k];
    else if (k.slice(0, 2) === "on") node.addEventListener(k.slice(2), attrs[k]);
    else if (attrs[k] === true) node.setAttribute(k, "");
    else if (attrs[k] !== false && attrs[k] != null) node.setAttribute(k, attrs[k]);
  });
  (kids || []).forEach(function (kid) {
    if (kid != null) node.appendChild(typeof kid === "string" ? document.createTextNode(kid) : kid);
  });
  return node;
};

CC.api = function (method, path, body) {
  var opts = { method: method, headers: {} };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  return fetch(path, opts).then(function (r) {
    return r.json().catch(function () { return {}; }).then(function (data) {
      return { ok: r.ok, status: r.status, data: data };
    });
  });
};

CC.loadConfig = function () {
  return CC.api("GET", "/t3/ui-config").then(function (r) {
    CC.cfg = r.data;
    CC.link.eta = r.data.eta_source;
    r.data.hospitals.forEach(function (h) { CC.hospitals[h.id] = h; });
    return r.data;
  });
};

CC.hospitalLabel = function (id) {
  var h = CC.hospitals[id];
  return h ? id + " " + h.name + " (" + h.tier_label + ")" : String(id);
};

CC.time = function (iso) {
  if (!iso) return "-";
  var d = new Date(iso);
  return isNaN(d) ? "-" : d.toLocaleTimeString([], { hour12: false });
};

CC.minutes = function (x) {
  return x == null ? "n/a" : x.toFixed(1) + " min";
};

CC.ago = function (ms) {
  var s = Math.max(0, Math.round(ms / 1000));
  return s < 60 ? s + " s" : Math.floor(s / 60) + " min " + (s % 60) + " s";
};

CC.SYMBOL = { P1: "■", P2: "▲", P3: "●", UNKNOWN: "?", RED: "■", YELLOW: "▲", GREEN: "●" };

CC.levelBadge = function (level) {
  return CC.el("span", { class: "lv lv-" + level, text: CC.SYMBOL[level] + " alert " + level });
};

CC.priorityBadge = function (colour) {
  return CC.el("span", { class: "lv pr-" + colour, text: CC.SYMBOL[colour] + " crew priority " + colour });
};

CC.chips = function (box) {
  var live = CC.link.connected && Date.now() - CC.link.last < 25000;
  var straight = CC.link.eta === "straightline";
  box.textContent = "";
  box.appendChild(CC.el("span", {
    class: "chip" + (straight ? " warn" : ""),
    text: straight ? "ETA SOURCE: ⚠ ESTIMATE (straight line)" : "ETA SOURCE: precomputed matrix",
  }));
  box.appendChild(CC.el("span", { class: "chip", text: "TIERS: ASSUMED" }));
  box.appendChild(CC.el("span", {
    class: "chip" + (live ? "" : " bad"),
    title: "WebSocket connected and a message or heartbeat within 25 s. Says nothing about whether the data is replayed.",
    text: live ? "CONNECTION: LIVE" : "CONNECTION: ⚠ STALE",
  }));
};

CC.connect = function (path, handler) {
  var delay = 1000, ws = null;
  function open() {
    var proto = location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(proto + "//" + location.host + path);
    ws.onmessage = function (e) {
      var msg;
      try { msg = JSON.parse(e.data); } catch (err) { return; }
      delay = 1000;
      CC.link.connected = true;
      CC.link.last = Date.now();
      handler(msg);
    };
    ws.onclose = function () {
      CC.link.connected = false;
      setTimeout(open, delay);
      delay = Math.min(delay * 2, 10000);
    };
    ws.onerror = function () { ws.close(); };
  }
  open();
  return { reconnect: function () { if (ws) ws.close(); } };
};
