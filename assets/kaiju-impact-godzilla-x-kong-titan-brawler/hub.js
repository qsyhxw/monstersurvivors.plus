(function () {
  "use strict";

  // 1. Mobile navigation toggle with Escape & outside-click support
  var navBtn = document.getElementById("ki-nav-toggle");
  var navEl = document.getElementById("ki-nav");
  if (navBtn && navEl) {
    navBtn.addEventListener("click", function () {
      var open = navEl.classList.toggle("is-open");
      navBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && navEl.classList.contains("is-open")) {
        navEl.classList.remove("is-open");
        navBtn.setAttribute("aria-expanded", "false");
        navBtn.focus();
      }
    });
  }

  // 2. Copy promo code button feedback
  var copyBtns = document.querySelectorAll("[data-copy-code]");
  copyBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var code = btn.getAttribute("data-copy-code") || "";
      if (!code) return;
      var done = function () {
        var old = btn.textContent;
        btn.textContent = "Copied";
        setTimeout(function () {
          btn.textContent = old;
        }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(code).then(done, done);
      } else {
        done();
      }
    });
  });

  // 3. Roster interactive filter + sort (faction, mobility, search query, sort order, deep link ?titan=)
  var searchEl = document.getElementById("ki-search");
  var factionEl = document.getElementById("ki-faction");
  var mobilityEl = document.getElementById("ki-mobility");
  var sortEl = document.getElementById("ki-sort");
  var resetEl = document.getElementById("ki-reset");
  var countEl = document.getElementById("ki-roster-count");
  var gridEl = document.querySelector(".ki-roster-grid");
  var cards = Array.prototype.slice.call(document.querySelectorAll(".ki-titan-card"));
  var tierRank = { S: 0, A: 1, B: 2 };

  if (cards.length && countEl) {
    var total = cards.length;
    var applyFilter = function () {
      var q = searchEl ? searchEl.value.trim().toLowerCase() : "";
      var fac = factionEl ? factionEl.value : "all";
      var mob = mobilityEl ? mobilityEl.value : "all";
      var sortMode = sortEl ? sortEl.value : "tier";

      if (gridEl) {
        var ordered = cards.slice().sort(function (a, b) {
          var na = (a.getAttribute("data-name") || "").toLowerCase();
          var nb = (b.getAttribute("data-name") || "").toLowerCase();
          if (sortMode === "name-asc") return na.localeCompare(nb);
          if (sortMode === "fliers-first") {
            var ma = a.getAttribute("data-mobility") === "Flier" ? 0 : 1;
            var mb = b.getAttribute("data-mobility") === "Flier" ? 0 : 1;
            if (ma !== mb) return ma - mb;
            return na.localeCompare(nb);
          }
          var ta = tierRank[a.getAttribute("data-tier")] ?? 9;
          var tb = tierRank[b.getAttribute("data-tier")] ?? 9;
          if (ta !== tb) return ta - tb;
          return na.localeCompare(nb);
        });
        ordered.forEach(function (card) {
          gridEl.appendChild(card);
        });
      }

      var shown = 0;
      cards.forEach(function (card) {
        var hay = (card.getAttribute("data-search") || "").toLowerCase();
        var cf = card.getAttribute("data-faction") || "";
        var cm = card.getAttribute("data-mobility") || "";
        var ok = (!q || hay.indexOf(q) !== -1) && (fac === "all" || cf === fac) && (mob === "all" || cm === mob);
        card.classList.toggle("is-hidden", !ok);
        if (ok) shown += 1;
      });
      countEl.textContent = "Showing " + shown + " of " + total + " verified Monsterverse entities";
    };

    if (searchEl) searchEl.addEventListener("input", applyFilter);
    if (factionEl) factionEl.addEventListener("change", applyFilter);
    if (mobilityEl) mobilityEl.addEventListener("change", applyFilter);
    if (sortEl) sortEl.addEventListener("change", applyFilter);
    if (resetEl) {
      resetEl.addEventListener("click", function () {
        if (searchEl) searchEl.value = "";
        if (factionEl) factionEl.value = "all";
        if (mobilityEl) mobilityEl.value = "all";
        if (sortEl) sortEl.value = "tier";
        applyFilter();
      });
    }

    // Unlock target card on deep hash or ?titan=
    var params = new URLSearchParams(window.location.search);
    var targetSlug = params.get("titan");
    if (targetSlug) {
      var targetCard = document.getElementById("profile-" + targetSlug);
      if (targetCard) {
        targetCard.classList.remove("is-hidden");
        targetCard.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    }
    window.addEventListener("hashchange", function () {
      if (window.location.hash && window.location.hash.indexOf("#profile-") === 0) {
        var el = document.querySelector(window.location.hash);
        if (el && el.classList.contains("is-hidden")) {
          if (searchEl) searchEl.value = "";
          if (factionEl) factionEl.value = "all";
          if (mobilityEl) mobilityEl.value = "all";
          applyFilter();
        }
      }
    });
    applyFilter();
  }

  // 4. Tier List mobility/role filter tabs
  var tierTabs = Array.prototype.slice.call(document.querySelectorAll(".ki-tier-tab"));
  var tierChips = Array.prototype.slice.call(document.querySelectorAll(".ki-tier-chip"));
  var tierStatus = document.getElementById("ki-tier-status");
  if (tierTabs.length && tierChips.length) {
    tierTabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        var mode = tab.getAttribute("data-tier-filter") || "all";
        tierTabs.forEach(function (t) {
          t.setAttribute("aria-pressed", t === tab ? "true" : "false");
        });
        var vis = 0;
        tierChips.forEach(function (chip) {
          var mob = chip.getAttribute("data-mobility") || "";
          var ok = mode === "all" || mob === mode;
          chip.classList.toggle("is-dimmed", !ok);
          if (ok) vis += 1;
        });
        if (tierStatus) {
          tierStatus.textContent = "Showing " + vis + " of " + tierChips.length + " ranked entities (" + tab.textContent + ")";
        }
      });
    });
  }
})();
