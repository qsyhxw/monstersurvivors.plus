(function () {
  'use strict';

  // Mobile menu toggle
  var menuBtn = document.getElementById('ka-menu-btn');
  var nav = document.getElementById('ka-nav');
  if (menuBtn && nav) {
    menuBtn.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && nav.classList.contains('is-open')) {
        nav.classList.remove('is-open');
        menuBtn.setAttribute('aria-expanded', 'false');
        menuBtn.focus();
      }
    });
  }

  // Strict clipboard copy with synchronous throw, Promise reject, and execCommand fallback (08 F1)
  function selectCodePill(btn) {
    var row = btn.closest('tr');
    if (!row) return;
    var pill = row.querySelector('.ka-code-pill');
    if (!pill || !window.getSelection) return;
    var range = document.createRange();
    range.selectNodeContents(pill);
    var sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  }

  function setCopyState(btn, state, label) {
    var defaultLabel = btn.getAttribute('data-copy-label') || 'Copy';
    btn.setAttribute('data-state', state);
    btn.textContent = label;
    window.setTimeout(function () {
      btn.removeAttribute('data-state');
      btn.textContent = defaultLabel;
    }, 2200);
  }

  function fallbackCopy(text, btn) {
    var copiedLabel = btn.getAttribute('data-copied-label') || 'Copied';
    var manualLabel = btn.getAttribute('data-manual-label') || 'Copy manually';
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.left = '-9999px';
    document.body.appendChild(ta);
    ta.select();
    ta.setSelectionRange(0, text.length);
    var ok = false;
    try {
      ok = document.execCommand('copy') === true;
    } catch (e) {
      ok = false;
    }
    document.body.removeChild(ta);
    if (ok) {
      setCopyState(btn, 'copied', copiedLabel);
    } else {
      selectCodePill(btn);
      setCopyState(btn, 'manual', manualLabel);
    }
  }

  document.addEventListener('click', function (ev) {
    var btn = ev.target.closest('.ka-copy-btn');
    if (!btn) return;
    var code = btn.getAttribute('data-code') || '';
    if (!code) return;
    var copiedLabel = btn.getAttribute('data-copied-label') || 'Copied';
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        var p = navigator.clipboard.writeText(code);
        if (p && typeof p.then === 'function') {
          p.then(function () {
            setCopyState(btn, 'copied', copiedLabel);
          }, function () {
            fallbackCopy(code, btn);
          });
          return;
        }
      } catch (e) {
        fallbackCopy(code, btn);
        return;
      }
    }
    fallbackCopy(code, btn);
  });

  function rowSearchText(row) {
    var cells = row.querySelectorAll('td');
    var parts = [];
    for (var i = 0; i < cells.length; i += 1) {
      parts.push((cells[i].textContent || '').trim());
    }
    return parts.join(' ').toLowerCase();
  }

  function safeSelectOption(selectEl, value) {
    if (!selectEl || !value) return false;
    for (var i = 0; i < selectEl.options.length; i += 1) {
      if (selectEl.options[i].value === value) {
        selectEl.value = value;
        return true;
      }
    }
    return false;
  }

  // 1) Tier List filter + search + query-param preselect + anchor auto-unlock (08 F3 / 03 §8)
  var filterBtns = document.querySelectorAll('.ka-filter-btn');
  var searchInput = document.getElementById('ka-roster-search');
  var tierRows = document.querySelectorAll('[data-kaiju-row]');
  var countEl = document.getElementById('ka-filter-count');
  var emptyRow = document.getElementById('ka-empty-row');
  var currentFilter = 'all';

  function applyTierFilter(filterKey, query) {
    currentFilter = filterKey || 'all';
    var q = (typeof query === 'string' ? query : (searchInput ? searchInput.value : '')).trim().toLowerCase();
    var visible = 0;

    filterBtns.forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-filter') === currentFilter ? 'true' : 'false');
    });

    tierRows.forEach(function (row) {
      var tags = (row.getAttribute('data-tags') || '').split(' ');
      var matchTag = currentFilter === 'all' || tags.indexOf(currentFilter) !== -1;
      var matchText = !q || rowSearchText(row).indexOf(q) !== -1;
      var show = matchTag && matchText;
      row.hidden = !show;
      if (show) visible += 1;
    });

    if (countEl) {
      countEl.textContent = 'Showing ' + visible + ' of ' + tierRows.length + ' kaiju';
    }
    if (emptyRow) {
      emptyRow.hidden = visible > 0;
    }
  }

  function unlockTierAnchorTarget(hash) {
    if (!hash || hash.charAt(0) !== '#') return;
    var target = document.getElementById(hash.slice(1));
    if (target && target.hidden) {
      if (searchInput) searchInput.value = '';
      applyTierFilter('all', '');
      if (typeof target.scrollIntoView === 'function') {
        target.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }
  }

  if (filterBtns.length && tierRows.length) {
    filterBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyTierFilter(btn.getAttribute('data-filter') || 'all');
      });
    });

    if (searchInput) {
      searchInput.addEventListener('input', function () {
        applyTierFilter(currentFilter, searchInput.value);
      });
    }

    document.querySelectorAll('.ka-tier-chip').forEach(function (chip) {
      chip.addEventListener('click', function () {
        unlockTierAnchorTarget(chip.getAttribute('href') || '');
      });
    });

    window.addEventListener('hashchange', function () {
      unlockTierAnchorTarget(window.location.hash);
    });

    var initialFilter = 'all';
    try {
      var params = new URLSearchParams(window.location.search);
      var pf = params.get('filter');
      if (pf) {
        var valid = false;
        filterBtns.forEach(function (b) {
          if (b.getAttribute('data-filter') === pf) valid = true;
        });
        if (valid) initialFilter = pf;
      }
    } catch (e) {
      initialFilter = 'all';
    }

    applyTierFilter(initialFilter, '');
    if (window.location.hash) {
      unlockTierAnchorTarget(window.location.hash);
    }
  }

  // 2) F4 Full Roster Database: search + Era/Cost/Flight selects + sort + exact data-slug deep link + Reset (08 F4 v3.106)
  var dbTable = document.getElementById('ka-db-table');
  if (dbTable) {
    var dbBody = dbTable.querySelector('tbody');
    var dbSearch = document.getElementById('ka-db-search');
    var dbEra = document.getElementById('ka-db-era');
    var dbCost = document.getElementById('ka-db-cost');
    var dbFly = document.getElementById('ka-db-fly');
    var dbSort = document.getElementById('ka-db-sort');
    var dbReset = document.getElementById('ka-db-reset');
    var dbCount = document.getElementById('ka-db-count');
    var dbEmpty = document.getElementById('ka-db-empty');
    var dbRows = Array.prototype.slice.call(dbBody.querySelectorAll('tr[data-db-row]'));
    var activeSlug = '';

    function parseOptNum(el, attr) {
      var raw = el.getAttribute(attr);
      if (raw === null || raw === '') return null;
      var n = Number(raw);
      return isNaN(n) ? null : n;
    }

    function compareOptNum(a, b, attr, desc) {
      var na = parseOptNum(a, attr);
      var nb = parseOptNum(b, attr);
      if (na === null && nb === null) {
        return Number(a.getAttribute('data-order') || 0) - Number(b.getAttribute('data-order') || 0);
      }
      if (na === null) return 1;
      if (nb === null) return -1;
      if (na === nb) {
        return Number(a.getAttribute('data-order') || 0) - Number(b.getAttribute('data-order') || 0);
      }
      return desc ? (nb - na) : (na - nb);
    }

    function applyDb() {
      var q = dbSearch ? dbSearch.value.trim().toLowerCase() : '';
      var era = dbEra ? dbEra.value : 'all';
      var cost = dbCost ? dbCost.value : 'all';
      var fly = dbFly ? dbFly.value : 'all';
      var sortBy = dbSort ? dbSort.value : 'default';

      var sorted = dbRows.slice().sort(function (a, b) {
        if (sortBy === 'price-asc') {
          return compareOptNum(a, b, 'data-cost-num', false);
        }
        if (sortBy === 'price-desc') {
          return compareOptNum(a, b, 'data-cost-num', true);
        }
        if (sortBy === 'hp-desc') {
          return compareOptNum(a, b, 'data-hp-max', true);
        }
        if (sortBy === 'name-asc') {
          return (a.getAttribute('data-name') || '').localeCompare(b.getAttribute('data-name') || '');
        }
        return Number(a.getAttribute('data-order') || 0) - Number(b.getAttribute('data-order') || 0);
      });

      var visible = 0;
      sorted.forEach(function (row) {
        dbBody.appendChild(row);
        var matchSlug = !activeSlug || row.getAttribute('data-slug') === activeSlug;
        var matchEra = era === 'all' || row.getAttribute('data-era') === era;
        var matchCost = cost === 'all' || row.getAttribute('data-cost-type') === cost;
        var matchFly = fly === 'all' || row.getAttribute('data-fly') === fly;
        var matchText = !q || rowSearchText(row).indexOf(q) !== -1;
        var show = matchSlug && matchEra && matchCost && matchFly && matchText;
        row.hidden = !show;
        if (show) visible += 1;
      });
      if (dbEmpty) {
        dbBody.appendChild(dbEmpty);
        dbEmpty.hidden = visible > 0;
      }
      if (dbCount) {
        dbCount.textContent = 'Showing ' + visible + ' of ' + dbRows.length + ' entries';
      }
    }

    function resetDb() {
      activeSlug = '';
      if (dbSearch) dbSearch.value = '';
      if (dbEra) dbEra.value = 'all';
      if (dbCost) dbCost.value = 'all';
      if (dbFly) dbFly.value = 'all';
      if (dbSort) dbSort.value = 'default';
      applyDb();
    }

    function unlockDbAnchor(hash) {
      if (!hash || hash.charAt(0) !== '#') return;
      var t = document.getElementById(hash.slice(1));
      if (t && t.hidden) {
        resetDb();
        if (typeof t.scrollIntoView === 'function') {
          t.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
      }
    }

    if (dbSearch) {
      dbSearch.addEventListener('input', function () {
        activeSlug = '';
        applyDb();
      });
    }
    [dbEra, dbCost, dbFly].forEach(function (sel) {
      if (sel) {
        sel.addEventListener('change', function () {
          if (activeSlug) {
            activeSlug = '';
            if (dbSearch) dbSearch.value = '';
          }
          applyDb();
        });
      }
    });
    if (dbSort) {
      dbSort.addEventListener('change', applyDb);
    }
    if (dbReset) {
      dbReset.addEventListener('click', resetDb);
    }

    // Safe query-param preselection (?era=, ?cost=, ?fly=, ?sort=, ?kaiju=slug); exact slug takes precedence
    try {
      var dbParams = new URLSearchParams(window.location.search);
      safeSelectOption(dbSort, dbParams.get('sort'));
      var slugParam = (dbParams.get('kaiju') || '').trim().toLowerCase();
      var matchedRow = null;
      if (slugParam) {
        for (var j = 0; j < dbRows.length; j += 1) {
          if (dbRows[j].getAttribute('data-slug') === slugParam) {
            matchedRow = dbRows[j];
            break;
          }
        }
      }
      if (matchedRow) {
        activeSlug = slugParam;
        if (dbSearch) dbSearch.value = matchedRow.getAttribute('data-label') || slugParam;
      } else {
        safeSelectOption(dbEra, dbParams.get('era'));
        safeSelectOption(dbCost, dbParams.get('cost'));
        safeSelectOption(dbFly, dbParams.get('fly'));
      }
    } catch (e) {
      activeSlug = '';
    }

    applyDb();
    if (window.location.hash) {
      unlockDbAnchor(window.location.hash);
    }

    window.addEventListener('hashchange', function () {
      unlockDbAnchor(window.location.hash);
    });
  }
})();
