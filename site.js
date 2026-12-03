/*
 * jainojas.com - the small amount of JavaScript on this site.
 *
 *  1. The plate. Ernst Chladni, 1787: sprinkle sand on a metal plate, bow its
 *     edge, and the sand runs away from the parts that shake and settles on
 *     the lines that stand still. For a square plate those lines are roughly
 *     the zeros of  cos(n pi x) cos(m pi y) - cos(m pi x) cos(n pi y).
 *     Each grain below does a random walk whose step shrinks as the plate
 *     under it gets quieter, so the grains pile up on the nodal lines.
 *  2. The lamp (light / dark).
 *  3. A few things that are not listed in the navigation.
 */
(function () {
  "use strict";
  var doc = document, root = doc.documentElement;
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function amp(x, y, m, n) {
    var P = Math.PI;
    return Math.cos(n * P * x) * Math.cos(m * P * y) - Math.cos(m * P * x) * Math.cos(n * P * y);
  }

  function Plate(canvas, grains) {
    this.c = canvas; this.g = canvas.getContext("2d");
    this.N = grains; this.x = new Float32Array(grains); this.y = new Float32Array(grains);
    this.m = 1; this.n = 2; this.left = 0; this.raf = 0; this.alpha = 0.72;
    for (var i = 0; i < grains; i++) { this.x[i] = Math.random(); this.y[i] = Math.random(); }
  }
  Plate.prototype.size = function () {
    var r = this.c.getBoundingClientRect(), d = Math.min(window.devicePixelRatio || 1, 2);
    this.w = Math.max(1, Math.round(r.width * d)); this.h = Math.max(1, Math.round(r.height * d));
    this.c.width = this.w; this.c.height = this.h; this.d = d;
  };
  Plate.prototype.step = function () {
    var x = this.x, y = this.y, m = this.m, n = this.n, k = 0.045;
    for (var i = 0; i < this.N; i++) {
      var a = Math.abs(amp(x[i], y[i], m, n)) * k + 0.0009;
      var nx = x[i] + (Math.random() * 2 - 1) * a, ny = y[i] + (Math.random() * 2 - 1) * a;
      x[i] = nx < 0 ? -nx : nx > 1 ? 2 - nx : nx;
      y[i] = ny < 0 ? -ny : ny > 1 ? 2 - ny : ny;
    }
  };
  Plate.prototype.draw = function () {
    var g = this.g, s = Math.max(1, Math.round(this.d));
    g.clearRect(0, 0, this.w, this.h);
    g.fillStyle = getComputedStyle(root).getPropertyValue("--link").trim() || "#1d3fae";
    g.globalAlpha = this.alpha;
    for (var i = 0; i < this.N; i++) g.fillRect((this.x[i] * (this.w - s)) | 0, (this.y[i] * (this.h - s)) | 0, s, s);
    g.globalAlpha = 1;
  };
  Plate.prototype.ring = function (m, n) {
    this.m = m; this.n = n;
    // A fresh note shakes every grain loose a little before it settles again.
    for (var i = 0; i < this.N; i++) {
      this.x[i] = Math.min(1, Math.max(0, this.x[i] + (Math.random() - 0.5) * 0.25));
      this.y[i] = Math.min(1, Math.max(0, this.y[i] + (Math.random() - 0.5) * 0.25));
    }
    if (still) { for (var k = 0; k < 260; k++) this.step(); this.draw(); return; }
    this.left = 230;
    if (!this.raf) this.tick();
  };
  Plate.prototype.tick = function () {
    var self = this;
    this.step(); this.step(); this.draw();
    this.left -= 1;
    this.raf = this.left > 0 ? requestAnimationFrame(function () { self.tick(); }) : 0;
  };

  function pickMode(not) {
    var m, n;
    do { m = 1 + ((Math.random() * 8) | 0); n = 1 + ((Math.random() * 8) | 0); }
    while (m === n || (not && m === not[0] && n === not[1]));
    return [m, n];
  }

  // ---- 1. the plate: the whole page is the plate, the sand lies behind the text ----
  var canvas = doc.querySelector("canvas.sand"), note = doc.querySelector(".note"), plate = null;
  var mini = note && note.querySelector("canvas"), last = null;
  // The button is the plate in miniature: it shows the figure for the mode now ringing.
  function say(m, n) {
    last = [m, n];
    if (note) note.title = "Sand on a vibrating plate, mode (" + m + ", " + n + "). Click for another.";
    if (!mini || !mini.getContext) return;
    var g = mini.getContext("2d"), s = mini.width, im = g.createImageData(s, s), P = Math.PI;
    var c = getComputedStyle(note).color.match(/[\d.]+/g) || [80, 80, 80];
    for (var y = 0; y < s; y++) for (var x = 0; x < s; x++) {
      var u = (x + 0.5) / s, v = (y + 0.5) / s;
      var f = Math.cos(n * P * u) * Math.cos(m * P * v) - Math.cos(m * P * u) * Math.cos(n * P * v);
      var a = Math.max(0, 1 - Math.abs(f) / 0.22), i = (y * s + x) * 4;
      im.data[i] = +c[0]; im.data[i + 1] = +c[1]; im.data[i + 2] = +c[2]; im.data[i + 3] = 255 * a;
    }
    g.putImageData(im, 0, 0);
  }
  function ring(m, n) { if (!plate) return; plate.ring(m, n); say(m, n); }
  if (canvas && canvas.getContext) {
    var want = (doc.body.getAttribute("data-mode") || "").split(",").map(Number);
    if (!(want[0] > 0 && want[1] > 0 && want[0] !== want[1])) want = pickMode();
    var area = window.innerWidth * window.innerHeight;
    plate = new Plate(canvas, Math.max(6000, Math.min(34000, Math.round(area / 48))));
    plate.alpha = 0.13;
    plate.size();
    ring(want[0], want[1]);
    var rang = false; try { rang = localStorage.getItem("rang") === "1"; } catch (e) {}
    if (note && !rang) { note.classList.add("fresh"); say(want[0], want[1]); }
    if (note) note.addEventListener("click", function () {
      var p = pickMode([plate.m, plate.n]);
      if (note.classList.contains("fresh")) { note.classList.remove("fresh"); try { localStorage.setItem("rang", "1"); } catch (e) {} }
      ring(p[0], p[1]);
    });
    var t = 0;
    window.addEventListener("resize", function () {
      clearTimeout(t); t = setTimeout(function () { plate.size(); plate.draw(); }, 150);
    });
  }

  // ---- 2. the lamp ----
  var lamp = doc.querySelector(".lamp");
  function isDark() {
    var t = root.getAttribute("data-theme");
    return t ? t === "dark" : !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
  }
  function label() { if (lamp) { lamp.classList.toggle("dark", isDark()); lamp.title = isDark() ? "Lights on" : "Lights off"; } }
  if (lamp) {
    label();
    lamp.addEventListener("click", function () {
      var next = isDark() ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
      label(); if (plate) plate.draw(); if (last) say(last[0], last[1]);
    });
  }

  // ---- 3. things not in the navigation ----
  function typing(e) {
    var t = e.target, tag = t && t.tagName;
    return e.metaKey || e.ctrlKey || e.altKey || tag === "INPUT" || tag === "TEXTAREA" || (t && t.isContentEditable);
  }

  // Type two different digits, like 4 then 7, to choose the mode yourself.
  var lastDigit = 0, lastAt = 0;
  // Up up down down left right left right b a.
  var code = ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"], at = 0;

  doc.addEventListener("keydown", function (e) {
    if (typing(e)) return;
    at = (e.key === code[at]) ? at + 1 : (e.key === code[0] ? 1 : 0);
    if (at === code.length) { at = 0; bigPlate(); return; }
    if (/^[1-9]$/.test(e.key)) {
      var d = +e.key, now = Date.now();
      if (lastDigit && now - lastAt < 1500 && d !== lastDigit) { ring(lastDigit, d); lastDigit = 0; }
      else { lastDigit = d; lastAt = now; }
    }
  });

  function bigPlate() {
    if (doc.querySelector(".bigplate")) return;
    var wrap = doc.createElement("div"); wrap.className = "bigplate";
    var c = doc.createElement("canvas"), p = doc.createElement("p");
    var mode = pickMode();
    p.textContent = "Mode (" + mode[0] + ", " + mode[1] + "). Click anywhere to put the sand away.";
    wrap.appendChild(c); wrap.appendChild(p); doc.body.appendChild(wrap);
    var big = new Plate(c, 26000); big.size(); big.ring(mode[0], mode[1]);
    function close() { big.left = 0; wrap.remove(); doc.removeEventListener("keydown", esc); }
    function esc(e) { if (e.key === "Escape") close(); }
    wrap.addEventListener("click", close); doc.addEventListener("keydown", esc);
  }

  if (window.console && console.log) {
    console.log(
      "%cHello. Since you opened the console, here is a puzzle.",
      "font: 600 15px Georgia, serif"
    );
    console.log(
      "A mathematician visits a friend in hospital and says the number of his taxi was a dull one.\n" +
      "The friend says no, it is the smallest number that is the sum of two cubes in two different ways.\n" +
      "What was the number? Put it after the slash: " + location.origin + "/<number>"
    );
  }

  // ---- links: outside links open in a new tab, and show a picture of the page on hover ----
  var outside = [].filter.call(doc.querySelectorAll('a[href^="http"]'), function (a) { return a.host !== location.host; });
  outside.forEach(function (a) { a.target = "_blank"; a.rel = (a.rel ? a.rel + " " : "") + "noopener"; });
  if (window.matchMedia && window.matchMedia("(hover: hover)").matches && window.fetch) {
    var shots = null, card = null, timer = 0;
    fetch("/previews.json").then(function (r) { return r.json(); }).then(function (j) { shots = j; }).catch(function () {});
    function hide() { clearTimeout(timer); if (card) card.hidden = true; }
    function show(a, src, caption) {
      if (!card) {
        card = doc.createElement("div"); card.className = "peek"; card.setAttribute("aria-hidden", "true");
        card.innerHTML = "<img alt=''><span></span>"; doc.body.appendChild(card);
      }
      var img = card.firstChild, r = a.getBoundingClientRect(), w = 360;
      img.hidden = !src; if (src) img.src = src;
      card.lastChild.textContent = caption;
      card.hidden = false;
      var left = Math.max(12, Math.min(r.left, window.innerWidth - w - 12));
      var below = r.bottom + 10, h = card.offsetHeight;
      card.style.left = left + "px";
      card.style.top = (below + h > window.innerHeight - 8 && r.top - h - 10 > 0 ? r.top - h - 10 : below) + "px";
    }
    outside.forEach(function (a) {
      if (!a.closest("main")) return;
      a.addEventListener("mouseenter", function () {
        clearTimeout(timer);
        timer = setTimeout(function () {
          var host = a.host.replace(/^www\./, "");
          if (shots && shots[a.href]) return show(a, shots[a.href], host);
          var m = a.href.match(/^https:\/\/en\.wikipedia\.org\/wiki\/([^#?]+)/);
          if (!m) return;
          fetch("https://en.wikipedia.org/api/rest_v1/page/summary/" + m[1]).then(function (r) { return r.json(); }).then(function (d) {
            if (a.matches(":hover")) show(a, d.thumbnail && d.thumbnail.source, d.extract || host);
          }).catch(function () {});
        }, 220);
      });
      a.addEventListener("mouseleave", hide);
    });
    window.addEventListener("scroll", hide, { passive: true });
  }

  // ---- mail: the address is worked out from the name, so it is never written down in the page ----
  var first = "ojas", last = "jain";
  var to = "mailto:" + first.slice(0, -1) + "y" + "." + last[0] + last.slice(-1) + "@" + "gmail.com";
  [].forEach.call(doc.querySelectorAll(".mail"), function (el) {
    var sub = el.getAttribute("data-subject");
    if (el.tagName === "FORM") el.action = to; else el.href = to + (sub ? "?subject=" + sub : "");
  });
})();
