/* Full Metal Kaiju Hunters 2 Hub Interactive Controls
 * - Mobile menu toggle
 * - Strict clipboard copy with synchronous throw, Promise rejection & execCommand boolean guard
 * - F4 Jaegers Database filter, sort, exact data-slug ?jaeger= deep-link & hash anchor auto-unlock
 */
(function () {
  "use strict";

  // 1. Mobile navigation toggle
  var menuBtn = document.querySelector("[data-fm-menu-btn]");
  var nav = document.getElementById("fm-primary-nav");
  if (menuBtn && nav) {
    menuBtn.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      menuBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("is-open")) {
        nav.classList.remove("is-open");
        menuBtn.setAttribute("aria-expanded", "false");
        menuBtn.focus();
      }
    });
  }

  // 2. Strict clipboard copy fallback
  function selectNodeText(el) {
    if (!el || !window.getSelection || !document.createRange) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_err) {
      // ignore selection error
    }
  }

  function legacyCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try {
      ok = document.execCommand("copy") === true;
    } catch (_err) {
      ok = false;
    }
    document.body.removeChild(ta);
    return ok;
  }

  function setCopyFeedback(btn, codeEl, ok) {
    var orig = btn.getAttribute("data-orig-label") || "Copy";
    if (!ok) {
      selectNodeText(codeEl);
      btn.textContent = "Copy manually";
    } else {
      btn.textContent = "Copied";
    }
    window.setTimeout(function () {
      btn.textContent = orig;
    }, 2200);
  }

  document.querySelectorAll("[data-copy-code]").forEach(function (btn) {
    btn.setAttribute("data-orig-label", btn.textContent.trim() || "Copy");
    btn.addEventListener("click", function () {
      var code = btn.getAttribute("data-copy-code") || "";
      var row = btn.closest("tr");
      var codeEl = row ? row.querySelector("[data-code-text]") : null;
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        try {
          var p = navigator.clipboard.writeText(code);
          if (p && typeof p.then === "function") {
            p.then(function () {
              setCopyFeedback(btn, codeEl, true);
            }).catch(function () {
              setCopyFeedback(btn, codeEl, legacyCopy(code));
            });
            return;
          }
        } catch (_err) {
          // fall through
        }
      }
      setCopyFeedback(btn, codeEl, legacyCopy(code));
    });
  });

  // 3. F4 Jaegers Database filter, sort, ?jaeger= / ?power= deep-link & anchor unlock
  var table = document.getElementById("jaeger-table");
  if (table) {
    var tbody = table.querySelector("tbody");
    var searchInput = document.getElementById("fm-jaeger-search");
    var powerSelect = document.getElementById("fm-jaeger-power");
    var sortSelect = document.getElementById("fm-jaeger-sort");
    var resetBtn = document.getElementById("fm-jaeger-reset");
    var tierBtns = Array.prototype.slice.call(document.querySelectorAll("[data-fm-tier]"));
    var countEl = document.getElementById("fm-jaeger-count");
    var emptyRow = document.getElementById("fm-jaeger-empty");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var profileCards = Array.prototype.slice.call(document.querySelectorAll(".fm-profile-card[data-slug]"));

    var activeTier = "All";
    var exactSlug = "";

    function rowSearchText(tr) {
      var cells = Array.prototype.map.call(tr.cells, function (td) {
        return (td.textContent || "").trim();
      }).join(" ");
      var weapons = tr.getAttribute("data-weapons") || "";
      return (cells + " " + weapons).toLowerCase();
    }

    function updateTierChips() {
      tierBtns.forEach(function (b) {
        var isAct = b.getAttribute("data-fm-tier") === activeTier;
        b.classList.toggle("is-active", isAct);
        b.setAttribute("aria-pressed", isAct ? "true" : "false");
      });
    }

    function applyFilterAndSort() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var power = powerSelect ? powerSelect.value : "All";
      var mode = sortSelect ? sortSelect.value : "tier";

      var sorted = rows.slice().sort(function (a, b) {
        if (mode === "name") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (mode === "mark") {
          var ma = parseInt(a.getAttribute("data-mark-num") || "0", 10);
          var mb = parseInt(b.getAttribute("data-mark-num") || "0", 10);
          if (mb !== ma) return mb - ma;
          return parseInt(a.getAttribute("data-tier-rank") || "99", 10) - parseInt(b.getAttribute("data-tier-rank") || "99", 10);
        }
        return parseInt(a.getAttribute("data-tier-rank") || "99", 10) - parseInt(b.getAttribute("data-tier-rank") || "99", 10);
      });

      sorted.forEach(function (tr) {
        tbody.appendChild(tr);
      });
      if (emptyRow) tbody.appendChild(emptyRow);

      var visibleSlugs = {};
      var shown = 0;

      sorted.forEach(function (tr) {
        var slug = tr.getAttribute("data-slug") || "";
        var trTier = tr.getAttribute("data-tier") || "";
        var trPower = tr.getAttribute("data-power") || "";
        var tierOk = activeTier === "All" || trTier === activeTier;
        var powerOk = power === "All" || trPower === power;
        var slugOk = !exactSlug || slug === exactSlug;
        var textOk = !q || rowSearchText(tr).indexOf(q) !== -1;

        var show = tierOk && powerOk && slugOk && textOk;
        tr.hidden = !show;
        if (show) {
          shown += 1;
          visibleSlugs[slug] = true;
        }
      });

      profileCards.forEach(function (card) {
        var slug = card.getAttribute("data-slug") || "";
        card.hidden = !visibleSlugs[slug];
        card.classList.toggle("is-highlighted", !!exactSlug && slug === exactSlug);
      });

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        var label = "Showing " + shown + " of " + rows.length + " verified Jaegers";
        if (exactSlug && shown > 0) {
          label += " (focused entity filter active — click Reset to show all)";
        }
        countEl.textContent = label;
      }
    }

    function resetAllFilters() {
      activeTier = "All";
      exactSlug = "";
      if (searchInput) searchInput.value = "";
      if (powerSelect) powerSelect.value = "All";
      if (sortSelect) sortSelect.value = "tier";
      updateTierChips();
      applyFilterAndSort();
    }

    function unlockAnchorIfHidden(hash) {
      if (!hash || hash.charAt(0) !== "#") return;
      var id = hash.slice(1);
      if (!id) return;
      var target = document.getElementById(id);
      if (!target) return;
      if (target.hidden || (target.closest && target.closest("[hidden]"))) {
        resetAllFilters();
      }
      if (target.classList && target.classList.contains("fm-profile-card")) {
        profileCards.forEach(function (c) { c.classList.remove("is-highlighted"); });
        target.classList.add("is-highlighted");
      }
      window.requestAnimationFrame(function () {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }

    // Bind controls (changing compatible dropdown keeps exactSlug intact unless user types search or resets)
    if (searchInput) {
      searchInput.addEventListener("input", function () {
        exactSlug = "";
        applyFilterAndSort();
      });
    }
    if (powerSelect) {
      powerSelect.addEventListener("change", applyFilterAndSort);
    }
    if (sortSelect) {
      sortSelect.addEventListener("change", applyFilterAndSort);
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", resetAllFilters);
    }
    tierBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeTier = btn.getAttribute("data-fm-tier") || "All";
        updateTierChips();
        applyFilterAndSort();
      });
    });

    // Query params (?jaeger=striker-eureka, ?power=Nuclear, ?tier=S)
    try {
      var params = new URLSearchParams(window.location.search);
      var qJaeger = (params.get("jaeger") || params.get("entity") || "").trim().toLowerCase();
      var qPower = (params.get("power") || "").trim();
      var qTier = (params.get("tier") || "").trim().toUpperCase();
      if (qJaeger && rows.some(function (r) { return r.getAttribute("data-slug") === qJaeger; })) {
        exactSlug = qJaeger;
      }
      if (qPower && powerSelect) {
        for (var i = 0; i < powerSelect.options.length; i++) {
          if (powerSelect.options[i].value.toLowerCase() === qPower.toLowerCase()) {
            powerSelect.value = powerSelect.options[i].value;
            break;
          }
        }
      }
      if (qTier && ["S", "A", "B", "C"].indexOf(qTier) !== -1) {
        activeTier = qTier;
      }
    } catch (_err) {
      // ignore URLSearchParams errors
    }

    updateTierChips();
    applyFilterAndSort();

    if (window.location.hash) {
      unlockAnchorIfHidden(window.location.hash);
    }
    window.addEventListener("hashchange", function () {
      unlockAnchorIfHidden(window.location.hash);
    });
    document.addEventListener("click", function (e) {
      var a = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
      if (a) {
        unlockAnchorIfHidden(a.getAttribute("href"));
      }
    });
  }
})();
