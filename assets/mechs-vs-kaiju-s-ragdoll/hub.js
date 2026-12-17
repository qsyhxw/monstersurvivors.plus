(function () {
  'use strict';

  // Mobile menu toggle
  var menuBtn = document.getElementById('mvkr-menu-btn');
  var nav = document.getElementById('mvkr-nav');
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

  // Copy code button with strict clipboard + execCommand fallback (08 F1 v3.39)
  function fallbackCopy(text, btn) {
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
      setCopyState(btn, 'copied', 'Copied');
    } else {
      selectCodePill(btn);
      setCopyState(btn, 'manual', 'Copy manually');
    }
  }

  function selectCodePill(btn) {
    var row = btn.closest('tr');
    if (!row) return;
    var pill = row.querySelector('.mvkr-code-pill');
    if (!pill || !window.getSelection) return;
    var range = document.createRange();
    range.selectNodeContents(pill);
    var sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
  }

  function setCopyState(btn, state, label) {
    btn.setAttribute('data-state', state);
    btn.textContent = label;
    window.setTimeout(function () {
      btn.removeAttribute('data-state');
      btn.textContent = 'Copy';
    }, 2200);
  }

  document.addEventListener('click', function (ev) {
    var btn = ev.target.closest('.mvkr-copy-btn');
    if (!btn) return;
    var code = btn.getAttribute('data-code') || '';
    if (!code) return;
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      try {
        var p = navigator.clipboard.writeText(code);
        if (p && typeof p.then === 'function') {
          p.then(function () {
            setCopyState(btn, 'copied', 'Copied');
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

  // Tier List filter + anchor auto-unlock (08 F3 / 03 §8)
  var filterBtns = document.querySelectorAll('.mvkr-filter-btn');
  var mechRows = document.querySelectorAll('[data-mech-row]');
  var countEl = document.getElementById('mvkr-filter-count');
  var emptyRow = document.getElementById('mvkr-empty-row');

  function applyFilter(filterKey) {
    var visible = 0;
    filterBtns.forEach(function (b) {
      b.setAttribute('aria-pressed', b.getAttribute('data-filter') === filterKey ? 'true' : 'false');
    });
    mechRows.forEach(function (row) {
      var tags = (row.getAttribute('data-tags') || '').split(' ');
      var show = filterKey === 'all' || tags.indexOf(filterKey) !== -1;
      row.hidden = !show;
      if (show) visible += 1;
    });
    if (countEl) {
      countEl.textContent = 'Showing ' + visible + ' of ' + mechRows.length + ' mechs';
    }
    if (emptyRow) {
      emptyRow.hidden = visible > 0;
    }
  }

  if (filterBtns.length && mechRows.length) {
    filterBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        applyFilter(btn.getAttribute('data-filter') || 'all');
      });
    });
    // Auto-unlock filtered rows when clicking an out-of-table Tier chip anchor
    document.querySelectorAll('.mvkr-tier-chip').forEach(function (chip) {
      chip.addEventListener('click', function () {
        var hash = chip.getAttribute('href') || '';
        if (hash.charAt(0) !== '#') return;
        var target = document.getElementById(hash.slice(1));
        if (target && target.hidden) {
          applyFilter('all');
        }
      });
    });
    applyFilter('all');
  }
})();
