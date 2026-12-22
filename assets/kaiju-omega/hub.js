/* Kaiju Omega Hub Interactive Controls (menu, strict copy fallback, roster filter & anchor unlock) */
(function () {
  "use strict";

  // 1. Mobile navigation toggle
  var menuBtn = document.querySelector("[data-ko-menu-btn]");
  var nav = document.getElementById("ko-primary-nav");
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

  // 2. Strict clipboard copy with synchronous throw, Promise rejection & execCommand boolean guard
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
          // fall through to legacy
        }
      }
      setCopyFeedback(btn, codeEl, legacyCopy(code));
    });
  });

  // 3. F4 Roster Database filter, sort, query param pre-select, and hash anchor unlock
  var table = document.getElementById("ko-roster-table");
  if (table) {
    var tbody = table.querySelector("tbody");
    var searchInput = document.getElementById("ko-roster-search");
    var sortSelect = document.getElementById("ko-roster-sort");
    var catBtns = Array.prototype.slice.call(document.querySelectorAll("[data-ko-cat]"));
    var countEl = document.getElementById("ko-roster-count");
    var emptyRow = document.getElementById("ko-roster-empty");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-kaiju-id]"));
    var profileCards = Array.prototype.slice.call(document.querySelectorAll(".ko-profile-card[data-kaiju-id]"));
    var activeCat = "All";

    function rowSearchText(tr) {
      return Array.prototype.map.call(tr.cells, function (td) {
        return (td.textContent || "").trim();
      }).join(" ").toLowerCase();
    }

    function applyFilterAndSort() {
      var q = searchInput ? searchInput.value.trim().toLowerCase() : "";
      var mode = sortSelect ? sortSelect.value : "featured";
      var visibleIds = {};
      var shown = 0;

      rows.forEach(function (tr) {
        var cat = tr.getAttribute("data-category") || "";
        var fly = tr.getAttribute("data-fly") === "true";
        var catOk =
          activeCat === "All" ||
          (activeCat === "Flyers" ? fly : cat === activeCat);
        var qOk = !q || rowSearchText(tr).indexOf(q) !== -1;
        var match = catOk && qOk;
        tr.hidden = !match;
        if (match) {
          shown += 1;
          visibleIds[tr.getAttribute("data-kaiju-id")] = true;
        }
      });

      var sorted = rows.slice().sort(function (a, b) {
        if (mode === "name-asc") {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (mode === "attacks-desc") {
          var da = parseInt(a.getAttribute("data-attacks") || "0", 10);
          var db = parseInt(b.getAttribute("data-attacks") || "0", 10);
          if (db !== da) return db - da;
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        if (mode === "hp-desc") {
          var ha = parseInt(a.getAttribute("data-hp") || "-1", 10);
          var hb = parseInt(b.getAttribute("data-hp") || "-1", 10);
          if (hb !== ha) return hb - ha;
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        }
        return parseInt(a.getAttribute("data-order") || "0", 10) - parseInt(b.getAttribute("data-order") || "0", 10);
      });

      sorted.forEach(function (tr) {
        tbody.appendChild(tr);
      });
      if (emptyRow) {
        tbody.appendChild(emptyRow);
        emptyRow.hidden = shown > 0;
      }

      profileCards.forEach(function (card) {
        card.hidden = !visibleIds[card.getAttribute("data-kaiju-id")];
      });

      if (countEl) {
        countEl.textContent = "Showing " + shown + " of " + rows.length + " verified kaiju";
      }
    }

    function setCategory(cat) {
      activeCat = cat;
      catBtns.forEach(function (btn) {
        var isMatch = (btn.getAttribute("data-ko-cat") || "") === cat;
        btn.setAttribute("aria-pressed", isMatch ? "true" : "false");
      });
      applyFilterAndSort();
    }

    catBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        setCategory(btn.getAttribute("data-ko-cat") || "All");
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", applyFilterAndSort);
    }
    if (sortSelect) {
      sortSelect.addEventListener("change", applyFilterAndSort);
    }

    function unlockTargetHash(hashStr) {
      if (!hashStr || hashStr.charAt(0) !== "#") return;
      var target = document.getElementById(hashStr.slice(1));
      if (!target) return;
      if (target.hidden) {
        if (searchInput) searchInput.value = "";
        setCategory("All");
      }
      window.setTimeout(function () {
        target.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 30);
    }

    // Check ?category= query parameter for hub shortcut links
    try {
      var params = new URLSearchParams(window.location.search);
      var qCat = params.get("category");
      if (qCat && catBtns.some(function (b) { return b.getAttribute("data-ko-cat") === qCat; })) {
        setCategory(qCat);
      } else {
        applyFilterAndSort();
      }
    } catch (_err) {
      applyFilterAndSort();
    }

    if (window.location.hash) {
      unlockTargetHash(window.location.hash);
    }
    window.addEventListener("hashchange", function () {
      unlockTargetHash(window.location.hash);
    });
    document.querySelectorAll('a[href^="#profile-"]').forEach(function (a) {
      a.addEventListener("click", function () {
        unlockTargetHash(a.getAttribute("href"));
      });
    });
  }
})();
