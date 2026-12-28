(function () {
  "use strict";

  // 1. Mobile navigation toggle with Escape support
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

  // 2. Copy promo code button with strict clipboard + execCommand boolean fallback (never fakes Copied)
  var copyBtns = document.querySelectorAll("[data-copy-code]");
  copyBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var code = btn.getAttribute("data-copy-code") || "";
      if (!code) return;
      var old = btn.getAttribute("data-orig-label") || btn.textContent || "Copy";
      btn.setAttribute("data-orig-label", old);

      var flash = function (msg) {
        btn.textContent = msg;
        setTimeout(function () {
          btn.textContent = old;
        }, 1800);
      };

      var fallbackManual = function () {
        var row = btn.closest("tr");
        var codeEl = row ? row.querySelector("[data-code-text]") : null;
        if (codeEl && window.getSelection && document.createRange) {
          try {
            var sel = window.getSelection();
            var range = document.createRange();
            range.selectNodeContents(codeEl);
            sel.removeAllRanges();
            sel.addRange(range);
          } catch (_) {
            // Selection highlight is best-effort
          }
        }
        flash("Copy manually");
      };

      var tryExecCommand = function () {
        var ta = document.createElement("textarea");
        ta.value = code;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        var ok = false;
        try {
          ok = document.execCommand("copy") === true;
        } catch (_) {
          ok = false;
        }
        document.body.removeChild(ta);
        if (ok) {
          flash("Copied");
        } else {
          fallbackManual();
        }
      };

      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        try {
          navigator.clipboard.writeText(code).then(
            function () {
              flash("Copied");
            },
            function () {
              tryExecCommand();
            }
          );
        } catch (_) {
          tryExecCommand();
        }
      } else {
        tryExecCommand();
      }
    });
  });

  // Helper: safely set select value by iterating options (never interpolates URL params into CSS selectors)
  function setSelectSafe(selectEl, val) {
    if (!selectEl || !val) return false;
    for (var i = 0; i < selectEl.options.length; i += 1) {
      if (selectEl.options[i].value === val) {
        selectEl.value = val;
        return true;
      }
    }
    return false;
  }

  // 3. Roster interactive filter + sort (faction, mobility, search query, sort order, deep link ?titan= / ?faction= / ?mobility=)
  var searchEl = document.getElementById("ki-search");
  var factionEl = document.getElementById("ki-faction");
  var mobilityEl = document.getElementById("ki-mobility");
  var sortEl = document.getElementById("ki-sort");
  var resetEl = document.getElementById("ki-reset");
  var countEl = document.getElementById("ki-roster-count");
  var emptyEl = document.getElementById("ki-roster-empty");
  var gridEl = document.querySelector(".ki-roster-grid");
  var cards = Array.prototype.slice.call(document.querySelectorAll(".ki-titan-card"));
  var tierRank = { S: 0, A: 1, B: 2 };

  if (cards.length && countEl) {
    var total = cards.length;
    var activeSlug = "";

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
          var ta = Object.prototype.hasOwnProperty.call(tierRank, a.getAttribute("data-tier")) ? tierRank[a.getAttribute("data-tier")] : 9;
          var tb = Object.prototype.hasOwnProperty.call(tierRank, b.getAttribute("data-tier")) ? tierRank[b.getAttribute("data-tier")] : 9;
          if (ta !== tb) return ta - tb;
          return na.localeCompare(nb);
        });
        ordered.forEach(function (card) {
          gridEl.appendChild(card);
        });
      }

      var shown = 0;
      cards.forEach(function (card) {
        var slug = card.getAttribute("data-slug") || "";
        var hay = (card.getAttribute("data-search") || "").toLowerCase();
        var cf = card.getAttribute("data-faction") || "";
        var cm = card.getAttribute("data-mobility") || "";
        var slugOk = !activeSlug || slug === activeSlug;
        var ok = slugOk && (!q || hay.indexOf(q) !== -1) && (fac === "all" || cf === fac) && (mob === "all" || cm === mob);
        card.classList.toggle("is-hidden", !ok);
        if (ok) shown += 1;
      });
      countEl.textContent = "Showing " + shown + " of " + total + " verified playable entities";
      if (emptyEl) {
        emptyEl.hidden = shown > 0;
      }
    };

    if (searchEl) {
      searchEl.addEventListener("input", function () {
        activeSlug = "";
        applyFilter();
      });
    }
    if (factionEl) factionEl.addEventListener("change", applyFilter);
    if (mobilityEl) mobilityEl.addEventListener("change", applyFilter);
    if (sortEl) sortEl.addEventListener("change", applyFilter);
    if (resetEl) {
      resetEl.addEventListener("click", function () {
        activeSlug = "";
        if (searchEl) searchEl.value = "";
        if (factionEl) factionEl.value = "all";
        if (mobilityEl) mobilityEl.value = "all";
        if (sortEl) sortEl.value = "tier";
        applyFilter();
      });
    }

    // Safe query-param preselection (?faction=, ?mobility=, ?titan=)
    var params = new URLSearchParams(window.location.search);
    setSelectSafe(factionEl, params.get("faction"));
    setSelectSafe(mobilityEl, params.get("mobility"));
    var targetSlug = params.get("titan");
    if (targetSlug) {
      var targetCard = document.getElementById("profile-" + targetSlug);
      if (targetCard) {
        activeSlug = targetCard.getAttribute("data-slug") || targetSlug;
      }
    }

    var unlockHashTarget = function () {
      if (window.location.hash && window.location.hash.indexOf("#profile-") === 0) {
        var id = window.location.hash.slice(1);
        var el = document.getElementById(id);
        if (el && el.classList.contains("is-hidden")) {
          activeSlug = "";
          if (searchEl) searchEl.value = "";
          if (factionEl) factionEl.value = "all";
          if (mobilityEl) mobilityEl.value = "all";
          applyFilter();
          el.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      }
    };

    window.addEventListener("hashchange", unlockHashTarget);
    applyFilter();
    if (activeSlug) {
      var focused = document.getElementById("profile-" + activeSlug);
      if (focused) focused.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    unlockHashTarget();
  }

  // 4. Tier List mobility & faction filter tabs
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
          var fac = chip.getAttribute("data-faction") || "";
          var ok = mode === "all" || mob === mode || fac === mode;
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
