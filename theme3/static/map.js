"use strict";
CC.Map = function (svg, cfg) {
  var NS = svg.namespaceURI;
  var points = {};
  cfg.crash_points.forEach(function (p) { points[p[0]] = [p[1], p[2]]; });
  var all = cfg.crash_points.map(function (p) { return [p[1], p[2]]; })
    .concat(cfg.hospitals.map(function (h) { return [h.lat, h.lon]; }));
  var lats = all.map(function (p) { return p[0]; }), lons = all.map(function (p) { return p[1]; });
  var minLat = Math.min.apply(null, lats), maxLat = Math.max.apply(null, lats);
  var minLon = Math.min.apply(null, lons), maxLon = Math.max.apply(null, lons);
  var kx = Math.cos(((minLat + maxLat) / 2) * Math.PI / 180);
  var padX = 70, padY = 90, width = 1100;
  var scale = (width - 2 * padX) / ((maxLon - minLon) * kx);
  var height = (maxLat - minLat) * scale + 2 * padY;
  svg.setAttribute("viewBox", "0 0 " + width + " " + height);

  function xy(lat, lon) {
    return [padX + (lon - minLon) * kx * scale, padY + (maxLat - lat) * scale];
  }
  function mk(tag, attrs, text) {
    var n = document.createElementNS(NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, attrs[k]); });
    if (text != null) n.textContent = text;
    return n;
  }
  function pos(id) {
    var p = points[id] || (CC.hospitals[id] ? [CC.hospitals[id].lat, CC.hospitals[id].lon] : null);
    return p ? xy(p[0], p[1]) : null;
  }

  var base = mk("g"), dyn = mk("g");
  svg.appendChild(base);
  svg.appendChild(dyn);
  base.appendChild(mk("polyline", {
    points: cfg.crash_points.map(function (p) { return xy(p[1], p[2]).join(","); }).join(" "),
    fill: "none", stroke: "#666", "stroke-width": 5, "stroke-linecap": "round",
  }));
  [0, 50, 100, 149].forEach(function (km) {
    var id = "P" + ("00" + km).slice(-3), p = pos(id);
    if (!p) return;
    base.appendChild(mk("circle", { cx: p[0], cy: p[1], r: 4, fill: "#666" }));
    base.appendChild(mk("text", { x: p[0], y: p[1] + 22, "text-anchor": "middle", fill: "#333" }, "km " + km));
  });
  var offsets = [-34, 40, -62, 68];
  var order = cfg.hospitals.slice().sort(function (a, b) { return a.lon - b.lon || a.id.localeCompare(b.id); });
  var labelDy = {};
  order.forEach(function (h, i) {
    var p = pos(h.id), dy = offsets[i % 4];
    labelDy[h.id] = dy;
    base.appendChild(mk("line", { x1: p[0], y1: p[1], x2: p[0], y2: p[1] + dy - (dy < 0 ? -4 : 12), stroke: "#999" }));
    base.appendChild(mk("rect", {
      x: p[0] - 8, y: p[1] - 8, width: 16, height: 16, stroke: "#000", "stroke-width": 2.5,
      fill: h.assumed_capable ? "#000" : "#fff",
    }));
    base.appendChild(mk("text", { x: p[0], y: p[1] + dy, "text-anchor": "middle", "font-weight": 700, fill: "#000" }, h.id));
    base.appendChild(mk("text", { x: p[0], y: p[1] + dy + 14, "text-anchor": "middle", fill: "#000" }, h.tier_label));
  });

  function line(geometry, attrs) {
    var pts = geometry.map(function (g) { return xy(g[0], g[1]).join(","); }).join(" ");
    dyn.appendChild(mk("polyline", Object.assign({ points: pts, fill: "none", "stroke-linejoin": "round" }, attrs)));
  }

  this.draw = function (state) {
    dyn.textContent = "";
    (state.routes || []).forEach(function (r) {
      line(r.geometry, {
        stroke: r.colour, "stroke-width": r.width,
        "stroke-dasharray": r.source === "straightline" ? "10 7" : (r.dotted ? "2 6" : "none"),
      });
    });
    var tags = {};
    function tag(id, text) { (tags[id] = tags[id] || []).push(text); }
    if (state.nearest) tag(state.nearest, "NEAREST ED");
    if (state.recommended) tag(state.recommended, "RECOMMENDED");
    if (state.prealert) tag(state.prealert, "PRE-ALERT");
    Object.keys(tags).forEach(function (id) {
      var p = pos(id);
      if (!p) return;
      var up = labelDy[id] > 0;
      dyn.appendChild(mk("rect", {
        x: p[0] - 13, y: p[1] - 13, width: 26, height: 26, fill: "none", stroke: "#0b3d91", "stroke-width": 4,
        "stroke-dasharray": tags[id].indexOf("RECOMMENDED") < 0 ? "5 3" : "none",
      }));
      tags[id].forEach(function (t, i) {
        dyn.appendChild(mk("text", { x: p[0], y: p[1] + (up ? -24 - 14 * i : 36 + 14 * i), "text-anchor": "middle", fill: "#0b3d91", "font-weight": 700 }, t));
      });
    });
    (state.ambulances || []).forEach(function (a) {
      var p = pos(a.point_id);
      if (!p) return;
      var busy = a.state === "busy";
      dyn.appendChild(mk("polygon", {
        points: [p[0], p[1] - 10, p[0] - 9, p[1] + 7, p[0] + 9, p[1] + 7].join(","),
        fill: busy ? "#000" : "#fff", stroke: "#000", "stroke-width": 2.5,
      }));
      dyn.appendChild(mk("text", { x: p[0] + 12, y: p[1] + 5, fill: "#000" }, a.ambulance_id + (busy ? " busy" : " free")));
    });
    if (state.scene) {
      var s = pos(state.scene);
      if (s) {
        dyn.appendChild(mk("circle", { cx: s[0], cy: s[1], r: 11, fill: "#b00020", stroke: "#000", "stroke-width": 2.5 }));
        dyn.appendChild(mk("path", { d: "M" + (s[0] - 6) + "," + (s[1] - 6) + "L" + (s[0] + 6) + "," + (s[1] + 6) + "M" + (s[0] + 6) + "," + (s[1] - 6) + "L" + (s[0] - 6) + "," + (s[1] + 6), stroke: "#fff", "stroke-width": 3 }));
        dyn.appendChild(mk("text", { x: s[0], y: s[1] - 18, "text-anchor": "middle", "font-weight": 800, fill: "#b00020" }, "SCENE"));
      }
    }
  };
};
