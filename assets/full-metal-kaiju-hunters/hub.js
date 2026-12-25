/* Full Metal Kaiju Hunters (FMKH 1) Hub Interactive Controls
 * - Mobile navigation toggle + Escape focus return
 * - Strict clipboard copy with sync throw, Promise rejection & execCommand boolean check
 * - F4 25-Jaeger Database filter, sort, exact data-slug ?jaeger= deep-link & anchor auto-unlock
 */
(function () {
  "use strict";

  // 1. Mobile navigation toggle
  var menuBtn = document.querySelector("[data-fmkh-menu-btn]");
  var nav = document.getElementById("fmkh-primary-nav");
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

  // 2. Strict clipboard copy fallback (08 F1)
  function selectNodeText(el) {
    if (!el || !window.getSelection || !document.createRange) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (_err) {
      // ignore selection failure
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
          // sync throw falls through to legacyCopy
        }
      }
      setCopyFeedback(btn, codeEl, legacyCopy(code));
    });
  });

  // 3. F4 Jaegers Database filter, sort, deep-links & anchor auto-unlock
  var table = document.getElementById("jaeger-table");
  if (table) {
    var tbody = table.querySelector("tbody");
    var searchInput = document.getElementById("fmkh-jaeger-search");
    var sourceSelect = document.getElementById("fmkh-jaeger-source");
    var powerSelect = document.getElementById("fmkh-jaeger-power");
    var sortSelect = document.getElementById("fmkh-jaeger-sort");
    var resetBtn = document.getElementById("fmkh-jaeger-reset");
    var tierBtns = Array.prototype.slice.call(document.querySelectorAll("[data-fmkh-tier]"));
    var countEl = document.getElementById("fmkh-jaeger-count");
    var emptyRow = document.getElementById("fmkh-jaeger-empty");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var profileCards = Array.prototype.slice.call(document.querySelectorAll(".fmkh-profile-card[data-slug]"));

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
        var isAct = b.getAttribute("data-fmkh-tier") === activeTier;
        b.classList.toggle("is-active", isAct);
        b.setAttribute("aria-pressed", isAct ? "true" : "false");
      });
    }

    function applyFilterAndSort() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var src = sourceSelect ? sourceSelect.value : "All";
      var pwr = powerSelect ? powerSelect.value : "All";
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
        var trSource = tr.getAttribute("data-source") || "";
        var trPower = tr.getAttribute("data-power") || "";
        var tierOk = activeTier === "All" || trTier === activeTier;
        var sourceOk = src === "All" || trSource === src;
        var powerOk = pwr === "All" || (pwr === "Nuclear" ? trPower.indexOf("Nuclear") !== -1 : trPower === pwr);
        var slugOk = !exactSlug || slug === exactSlug;
        var textOk = !q || rowSearchText(tr).indexOf(q) !== -1;

        var show = tierOk && sourceOk && powerOk && slugOk && textOk;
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
      if (sourceSelect) sourceSelect.value = "All";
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
      if (target.classList && target.classList.contains("fmkh-profile-card")) {
        profileCards.forEach(function (c) { c.classList.remove("is-highlighted"); });
        target.classList.add("is-highlighted");
      }
      window.requestAnimationFrame(function () {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        exactSlug = "";
        applyFilterAndSort();
      });
    }
    if (sourceSelect) sourceSelect.addEventListener("change", applyFilterAndSort);
    if (powerSelect) powerSelect.addEventListener("change", applyFilterAndSort);
    if (sortSelect) sortSelect.addEventListener("change", applyFilterAndSort);
    if (resetBtn) resetBtn.addEventListener("click", resetAllFilters);
    tierBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeTier = btn.getAttribute("data-fmkh-tier") || "All";
        updateTierChips();
        applyFilterAndSort();
      });
    });

    // Query params (?jaeger=ragnarok, ?source=Research+Lab, ?power=Nuclear, ?tier=S+)
    try {
      var params = new URLSearchParams(window.location.search);
      var qJaeger = (params.get("jaeger") || params.get("entity") || "").trim().toLowerCase();
      var qSource = (params.get("source") || "").trim();
      var qPower = (params.get("power") || "").trim();
      var qTier = (params.get("tier") || "").trim().toUpperCase();
      if (qJaeger && rows.some(function (r) { return r.getAttribute("data-slug") === qJaeger; })) {
        exactSlug = qJaeger;
      }
      if (qSource && sourceSelect) {
        for (var i = 0; i < sourceSelect.options.length; i++) {
          if (sourceSelect.options[i].value.toLowerCase() === qSource.toLowerCase()) {
            sourceSelect.value = sourceSelect.options[i].value;
            break;
          }
        }
      }
      if (qPower && powerSelect) {
        for (var j = 0; j < powerSelect.options.length; j++) {
          if (powerSelect.options[j].value.toLowerCase() === qPower.toLowerCase()) {
            powerSelect.value = powerSelect.options[j].value;
            break;
          }
        }
      }
      if (qTier && tierBtns.some(function (b) { return b.getAttribute("data-fmkh-tier") === qTier; })) {
        activeTier = qTier;
      }
    } catch (_err) {
      // ignore malformed URLSearchParams
    }

    updateTierChips();
    applyFilterAndSort();

    window.addEventListener("hashchange", function () {
      unlockAnchorIfHidden(window.location.hash);
    });
    if (window.location.hash) {
      unlockAnchorIfHidden(window.location.hash);
    }

    document.addEventListener("click", function (e) {
      var link = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
      if (link) {
        unlockAnchorIfHidden(link.getAttribute("href"));
      }
    });
  }
})();
