(function () {
  "use strict";

  /* 1. Mobile Navigation Toggle */
  var menuBtn = document.getElementById("sew-menu-btn");
  var mobileNav = document.getElementById("sew-mobile-nav");
  if (menuBtn && mobileNav) {
    menuBtn.addEventListener("click", function () {
      var expanded = menuBtn.getAttribute("aria-expanded") === "true";
      menuBtn.setAttribute("aria-expanded", String(!expanded));
      mobileNav.hidden = expanded;
    });
  }

  /* 2. Copy Code Buttons with Strict Fallback (v3.39 / v3.43) */
  function fallbackCopy(codeText) {
    try {
      var ta = document.createElement("textarea");
      ta.value = codeText;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.top = "-9999px";
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand("copy") === true;
      document.body.removeChild(ta);
      return ok;
    } catch (e) {
      return false;
    }
  }

  function selectCodeEl(codeEl) {
    if (!codeEl || !window.getSelection) return;
    try {
      var range = document.createRange();
      range.selectNodeContents(codeEl);
      var sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
    } catch (e) {
      /* ignore */
    }
  }

  function setBtnLabel(btn, text) {
    btn.textContent = text;
    window.setTimeout(function () {
      btn.textContent = btn.getAttribute("data-default-label") || "Copy";
    }, 2000);
  }

  document.addEventListener("click", function (ev) {
    var btn = ev.target && ev.target.closest ? ev.target.closest("[data-copy-code]") : null;
    if (!btn) return;
    var code = btn.getAttribute("data-copy-code") || "";
    if (!code) return;
    var row = btn.closest("tr, .sew-hero-code-chip");
    var codeEl = row ? row.querySelector("code") : null;

    var handleResult = function (ok) {
      if (ok) {
        setBtnLabel(btn, "Copied!");
      } else {
        selectCodeEl(codeEl);
        setBtnLabel(btn, "Copy manually");
      }
    };

    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      try {
        var p = navigator.clipboard.writeText(code);
        if (p && typeof p.then === "function") {
          p.then(
            function () { handleResult(true); },
            function () { handleResult(fallbackCopy(code)); }
          );
        } else {
          handleResult(fallbackCopy(code));
        }
      } catch (err) {
        handleResult(fallbackCopy(code));
      }
    } else {
      handleResult(fallbackCopy(code));
    }
  });

  /* 3. F4 Weapons & Buildings Filter + Safe URL Query Preselection (v3.40 / v3.60 / v3.106) */
  var gearTable = document.getElementById("sew-gear-table");
  if (gearTable) {
    var tbody = gearTable.querySelector("tbody");
    var rows = Array.prototype.slice.call(tbody.querySelectorAll("tr[data-slug]"));
    var searchIn = document.getElementById("sew-filter-search");
    var slotSel = document.getElementById("sew-filter-slot");
    var raritySel = document.getElementById("sew-filter-rarity");
    var sortSel = document.getElementById("sew-filter-sort");
    var resetBtn = document.getElementById("sew-filter-reset");
    var countEl = document.getElementById("sew-filter-count");
    var emptyRow = document.getElementById("sew-empty-row");
    var activeSlug = "";
    var defaultOrder = rows.slice();

    function applySort() {
      var mode = sortSel ? sortSel.value : "default";
      var ordered = defaultOrder.slice();
      if (mode === "name-asc") {
        ordered.sort(function (a, b) {
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        });
      } else if (mode === "cost-asc") {
        ordered.sort(function (a, b) {
          var ca = parseInt(a.getAttribute("data-cost") || "999999", 10);
          var cb = parseInt(b.getAttribute("data-cost") || "999999", 10);
          if (ca !== cb) return ca - cb;
          return (a.getAttribute("data-name") || "").localeCompare(b.getAttribute("data-name") || "");
        });
      }
      for (var s = 0; s < ordered.length; s++) {
        tbody.insertBefore(ordered[s], emptyRow || null);
      }
    }

    function setSelectSafe(selectEl, val) {
      if (!selectEl || !val) return false;
      var target = String(val).toLowerCase();
      for (var i = 0; i < selectEl.options.length; i++) {
        if (selectEl.options[i].value.toLowerCase() === target) {
          selectEl.value = selectEl.options[i].value;
          return true;
        }
      }
      selectEl.selectedIndex = 0;
      return false;
    }

    function applyFilter() {
      var q = searchIn ? searchIn.value.trim().toLowerCase() : "";
      var slotVal = slotSel ? slotSel.value : "all";
      var rarVal = raritySel ? raritySel.value : "all";
      var shown = 0;

      for (var i = 0; i < rows.length; i++) {
        var r = rows[i];
        var rSlug = r.getAttribute("data-slug") || "";
        var rSlot = r.getAttribute("data-slot") || "";
        var rRar = r.getAttribute("data-rarity") || "";
        var cells = r.querySelectorAll("td");
        var textParts = [];
        for (var c = 0; c < cells.length; c++) {
          textParts.push((cells[c].textContent || "").trim());
        }
        var hay = textParts.join(" ").toLowerCase();

        var okSlot = slotVal === "all" || rSlot === slotVal;
        var okRar = rarVal === "all" || rRar === rarVal;
        var okSearch = !q || hay.indexOf(q) !== -1;
        var okSlug = !activeSlug || rSlug === activeSlug;

        var visible = okSlot && okRar && okSearch && okSlug;
        r.hidden = !visible;
        if (visible) shown++;
      }

      if (emptyRow) emptyRow.hidden = shown > 0;
      if (countEl) {
        countEl.textContent = "Showing " + shown + " of " + rows.length + " verified weapons & buildings";
      }
    }

    function resetAllFilters() {
      activeSlug = "";
      if (searchIn) searchIn.value = "";
      if (slotSel) slotSel.selectedIndex = 0;
      if (raritySel) raritySel.selectedIndex = 0;
      if (sortSel) sortSel.selectedIndex = 0;
      applySort();
      applyFilter();
    }

    try {
      var params = new URLSearchParams(window.location.search);
      var qSlot = params.get("slot");
      var qRarity = params.get("rarity");
      var qEntity = params.get("item") || params.get("entity");
      if (qSlot) setSelectSafe(slotSel, qSlot);
      if (qRarity) setSelectSafe(raritySel, qRarity);
      if (qEntity) {
        var clean = qEntity.trim().toLowerCase();
        for (var k = 0; k < rows.length; k++) {
          if ((rows[k].getAttribute("data-slug") || "").toLowerCase() === clean) {
            activeSlug = rows[k].getAttribute("data-slug");
            break;
          }
        }
      }
    } catch (e) {
      /* ignore invalid URL search */
    }

    if (searchIn) {
      searchIn.addEventListener("input", function () {
        activeSlug = "";
        applyFilter();
      });
    }
    if (slotSel) slotSel.addEventListener("change", applyFilter);
    if (raritySel) raritySel.addEventListener("change", applyFilter);
    if (sortSel) sortSel.addEventListener("change", function () { applySort(); applyFilter(); });
    if (resetBtn) resetBtn.addEventListener("click", resetAllFilters);

    /* Anchor auto-unlock for deep links to table rows */
    function unlockAnchorRow(hashStr) {
      if (!hashStr || hashStr.charAt(0) !== "#") return;
      var target = document.getElementById(hashStr.slice(1));
      if (!target || !gearTable.contains(target)) return;
      if (target.hidden) resetAllFilters();
      for (var i = 0; i < rows.length; i++) rows[i].classList.remove("sew-row-highlight");
      target.classList.add("sew-row-highlight");
      target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    window.addEventListener("hashchange", function () { unlockAnchorRow(window.location.hash); });
    applySort();
    applyFilter();
    if (window.location.hash) unlockAnchorRow(window.location.hash);
  }

  /* 4. Integer-Exact Worms Loadout Budget Calculator (v3.56 / v3.89) */
  var calcForm = document.getElementById("sew-budget-calc");
  if (calcForm) {
    var curInput = document.getElementById("sew-calc-current");
    var codesChk = document.getElementById("sew-calc-codes");
    var targetChecks = Array.prototype.slice.call(calcForm.querySelectorAll("input[data-cost-worms]"));
    var outTotal = document.getElementById("sew-calc-total");
    var outHave = document.getElementById("sew-calc-have");
    var outNeed = document.getElementById("sew-calc-need");
    var outNote = document.getElementById("sew-calc-note");
    var codeBonus = parseInt(calcForm.getAttribute("data-code-worms") || "0", 10) || 0;

    function recalc() {
      var raw = curInput ? parseInt(curInput.value, 10) : 0;
      if (isNaN(raw) || raw < 0) raw = 0;
      if (raw > 10000000) raw = 10000000;
      var bonus = codesChk && codesChk.checked ? codeBonus : 0;
      var have = raw + bonus;

      var seen = {};
      var totalCost = 0;
      var picked = 0;
      var hasEstimated = false;
      for (var i = 0; i < targetChecks.length; i++) {
        var cb = targetChecks[i];
        if (!cb.checked) continue;
        var key = cb.getAttribute("data-item-key") || String(i);
        if (seen[key]) continue;
        seen[key] = true;
        var c = parseInt(cb.getAttribute("data-cost-worms") || "0", 10) || 0;
        totalCost += c;
        picked++;
        if (cb.getAttribute("data-reported") === "true") hasEstimated = true;
      }

      var need = totalCost > have ? totalCost - have : 0;
      var itemWord = picked === 1 ? "item" : "items";
      var estPrefix = hasEstimated && totalCost > 0 ? "~" : "";
      var estSuffix = hasEstimated && totalCost > 0 ? " est." : "";
      if (outTotal) outTotal.textContent = estPrefix + totalCost.toLocaleString("en-US") + " Worms" + estSuffix + " (" + picked + " " + itemWord + ")";
      if (outHave) outHave.textContent = have.toLocaleString("en-US") + " Worms";
      if (outNeed) {
        outNeed.textContent = need === 0
          ? "0 Worms remaining"
          : (hasEstimated ? "~" : "") + need.toLocaleString("en-US") + " Worms" + (hasEstimated ? " est." : "") + " remaining";
      }
      if (outNote) {
        var needTxt = (hasEstimated ? "~" : "") + need.toLocaleString("en-US");
        var estClause = hasEstimated ? " (includes community-reported Heal Pistol price)" : "";
        if (picked === 0) {
          outNote.textContent = "Select at least one priced item above to compute your Worms gap.";
        } else if (need === 0) {
          outNote.textContent = "You already have enough Worms for this shopping list" + estClause + ".";
        } else if (codeBonus > 0 && codesChk && !codesChk.checked) {
          outNote.textContent = "Check the active code bonus above (+" + codeBonus.toLocaleString("en-US") + " Worms) if you have not redeemed codes yet, or farm mid-map Surges to close the remaining " + needTxt + " Worms" + estClause + ".";
        } else if (codeBonus > 0 && codesChk && codesChk.checked) {
          outNote.textContent = "Your available total already includes the active code bonus. Farm mid-map Surges with Salt Thrower to close the remaining " + needTxt + " Worms" + estClause + ".";
        } else {
          outNote.textContent = "No active code bonus is currently listed. Farm mid-map Surges and claim the Shop Watch Ad ladder to close the remaining " + needTxt + " Worms" + estClause + ".";
        }
      }
    }

    calcForm.addEventListener("input", recalc);
    calcForm.addEventListener("change", recalc);
    recalc();
  }

  /* 5. Tier Chip Anchor Highlight on Worms & Bosses Page */
  document.addEventListener("click", function (ev) {
    var chip = ev.target && ev.target.closest ? ev.target.closest(".sew-tier-chip") : null;
    if (!chip) return;
    var href = chip.getAttribute("href") || "";
    if (href.charAt(0) !== "#") return;
    var target = document.getElementById(href.slice(1));
    if (!target) return;
    var all = document.querySelectorAll(".sew-row-highlight");
    for (var i = 0; i < all.length; i++) all[i].classList.remove("sew-row-highlight");
    target.classList.add("sew-row-highlight");
  });
})();
