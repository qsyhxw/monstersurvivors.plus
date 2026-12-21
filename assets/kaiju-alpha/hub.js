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

  // Tier List filter + search + query-param preselect + anchor auto-unlock (08 F3 / 03 §8)
  var filterBtns = document.querySelectorAll('.ka-filter-btn');
  var searchInput = document.getElementById('ka-roster-search');
  var rows = document.querySelectorAll('[data-kaiju-row]');
  var countEl = document.getElementById('ka-filter-count');
  var emptyRow = document.getElementById('ka-empty-row');
  var currentFilter = 'all';

  function rowSearchText(row) {
    var cells = row.querySelectorAll('td');
    var parts = [];
    for (var i = 0; i < cells.length; i += 1) {
      parts.push((cells[i].textContent || '').trim());
    }
    return parts.join(' ').toLowerCase();
  }

  function applyFilter(filterKey, query) {
    currentFilter = filterKey || 'all';
    var q = (typeof query === 'string' ? query : (searchInput ? searchInput.value : '')).trim().toLowerCase();
    var visible = 0;

    filterBtns.forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-filter') === currentFilter ? 'true' : 'false');
    });

    rows.forEach(function (row) {
      var tags = (row.getAttribute('data-tags') || '').split(' ');
      var matchTag = currentFilter === 'all' || tags.indexOf(currentFilter) !== -1;
      var matchText = !q || rowSearchText(row).indexOf(q) !== -1;
      var show = matchTag && matchText;
      row.hidden = !show;
      if (show) visible += 1;
    });

    if (countEl) {
      countEl.textContent = 'Showing ' + visible + ' of ' + rows.length + ' kaiju';
    }
    if (emptyRow) {
      emptyRow.hidden = visible > 0;
    }
  }

  function unlockAnchorTarget(hash) {
    if (!hash || hash.charAt(0) !== '#') return;
    var target = document.getElementById(hash.slice(1));
    if (target && target.hidden) {
      if (searchInput) searchInput.value = '';
      applyFilter('all', '');
      if (typeof target.scrollIntoView === 'function') {
        target.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }
  }

  if (filterBtns.length && rows.length) {
    filterBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyFilter(btn.getAttribute('data-filter') || 'all');
      });
    });

    if (searchInput) {
      searchInput.addEventListener('input', function () {
        applyFilter(currentFilter, searchInput.value);
      });
    }

    document.querySelectorAll('.ka-tier-chip').forEach(function (chip) {
      chip.addEventListener('click', function () {
        unlockAnchorTarget(chip.getAttribute('href') || '');
      });
    });

    window.addEventListener('hashchange', function () {
      unlockAnchorTarget(window.location.hash);
    });

    // Support query-param preselection (?filter=tier-splus)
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

    applyFilter(initialFilter, '');
    if (window.location.hash) {
      unlockAnchorTarget(window.location.hash);
    }
  }
})();
