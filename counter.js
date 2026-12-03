/*
 * Site visit counter, shared by every page.
 * Asks the self-hosted Cloudflare Worker (source in /counter) and writes a
 * sentence into .visits: how many visits, from how many countries, and how
 * many of the visitors were bots. A row of flags follows.
 * If the Worker is down the line simply stays hidden.
 */
(function () {
  var ENDPOINT = "https://ojas-visit-counter.ojas-lucifer.workers.dev/";

  function flag(cc) {
    if (!cc || cc.length !== 2 || cc === "XX" || cc === "T1") return "";
    return cc.toUpperCase().replace(/[A-Z]/g, function (ch) {
      return String.fromCodePoint(0x1f1e6 + ch.charCodeAt(0) - 65);
    });
  }
  function num(n) { return Number(n).toLocaleString("en-IN"); }

  fetch(ENDPOINT)
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var el = document.querySelector(".visits");
      if (!el || typeof d.count !== "number") return;

      var entries = Object.keys(d.countries || {})
        .map(function (k) { return [k, d.countries[k]]; })
        .filter(function (e) { return flag(e[0]); })
        .sort(function (a, b) { return b[1] - a[1]; });

      var text = num(d.count) + " visits";
      if (entries.length > 1) text += " from " + entries.length + " countries";
      text += ".";
      if (typeof d.bots === "number" && d.bots > 0) {
        text += " " + num(d.bots) + (d.bots === 1 ? " more was a bot." : " more were bots.");
      }
      el.textContent = text;

      if (entries.length) {
        var f = document.createElement("span");
        f.className = "visit-flags";
        f.textContent = entries.slice(0, 15)
          .map(function (e) { return flag(e[0]) + " " + e[1]; })
          .join("  ");
        el.appendChild(f);
      }
      el.hidden = false;
    })
    .catch(function () {});
})();
