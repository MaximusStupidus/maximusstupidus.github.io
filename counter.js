/*
 * Site visit counter — shared by every page.
 * Fetches the self-hosted Cloudflare Worker and renders:
 *   - the total count into .visits-count
 *   - a per-country flag breakdown (appended as .visit-flags)
 * Degrades gracefully: if the endpoint is down or returns no countries,
 * the total still shows and the .visits line stays hidden on failure.
 */
(function () {
  var ENDPOINT = "https://ojas-visit-counter.ojas-lucifer.workers.dev/";

  // Two-letter ISO country code -> flag emoji (regional indicators).
  function flag(cc) {
    if (!cc || cc.length !== 2 || cc === "XX") return "🏳️";
    return cc.toUpperCase().replace(/[A-Z]/g, function (ch) {
      return String.fromCodePoint(0x1f1e6 + ch.charCodeAt(0) - 65);
    });
  }

  fetch(ENDPOINT)
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var el = document.querySelector(".visits");
      if (!el) return;

      var c = el.querySelector(".visits-count");
      if (c) c.textContent = d.count;

      if (d.countries) {
        var entries = Object.keys(d.countries)
          .map(function (k) { return [k, d.countries[k]]; })
          .sort(function (a, b) { return b[1] - a[1]; })
          .slice(0, 15);
        if (entries.length) {
          var f = document.createElement("span");
          f.className = "visit-flags";
          f.style.display = "block";
          f.style.marginTop = "4px";
          f.style.fontSize = "14px";
          f.textContent = entries
            .map(function (e) { return flag(e[0]) + " " + e[1]; })
            .join(" "); // em-space between countries
          el.appendChild(f);
        }
      }
      el.hidden = false;
    })
    .catch(function () {});
})();
