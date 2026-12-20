/* ==========================================================================
   RateLadder — Freelance Hourly Rate Calculator
   Pure static JS: rate engine (window.FreelanceRateCalc) + UI wiring.
   Baseline: 2026-12-21 (IRS self-employment tax 15.3%, 2026 SS wage base $184,500)
   ========================================================================== */
(function () {
  'use strict';

  var CFG = window.FREELANCE_RATE_CONFIG || {};

  var POLICY = {
    updated: '2026-12-21',
    selfEmploymentTaxRate: 0.153,
    socialSecurityRate: 0.124,
    medicareRate: 0.029,
    socialSecurityWageBase2026: 184500,
    defaultCurrency: 'USD',
    currencies: {
      USD: '$', EUR: '€', GBP: '£', CAD: 'C$', AUD: 'A$', JPY: '¥'
    },
    presets: {
      starter: { currency: 'USD', target: 45000, expenses: 3000, tax: 22, hours: 20, weeks: 48, buffer: 10, checkRate: 50 },
      default: { currency: 'USD', target: 70000, expenses: 6000, tax: 25, hours: 25, weeks: 48, buffer: 15, checkRate: 100 },
      consultant: { currency: 'USD', target: 110000, expenses: 10000, tax: 30, hours: 22, weeks: 46, buffer: 20, checkRate: 150 }
    }
  };

  /* ------------------------------------------------------------------ *
   *  Utilities
   * ------------------------------------------------------------------ */
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  function numOf(v) {
    var n = Number(String(v == null ? '' : v).replace(/[^0-9.\-]/g, ''));
    return isFinite(n) ? n : 0;
  }
  function clampNum(v, min, max) {
    v = Number(v);
    if (!isFinite(v)) return min;
    return Math.max(min, Math.min(max, v));
  }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function money(n, symbol, decimals) {
    var d = decimals == null ? 0 : decimals;
    var v = Number(n) || 0;
    var neg = v < 0;
    v = Math.abs(v);
    var s = v.toFixed(d);
    var parts = s.split('.');
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return (neg ? '-' : '') + (symbol || '$') + parts.join('.');
  }
  function fmtNum(n, decimals) {
    var d = decimals == null ? 0 : decimals;
    var v = Number(n) || 0;
    var s = v.toFixed(d);
    var parts = s.split('.');
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return parts.join('.');
  }
  function pct(n) {
    return (Math.round((Number(n) || 0) * 100) / 100).toString() + '%';
  }

  /* ------------------------------------------------------------------ *
   *  Pure calculation engine (DOM-free)
   * ------------------------------------------------------------------ */
  function normalize(raw) {
    raw = raw || {};
    var currency = POLICY.currencies[raw.currency] ? raw.currency : 'USD';
    return {
      currency: currency,
      symbol: POLICY.currencies[currency],
      target: Math.max(0, numOf(raw.target)),
      expenses: Math.max(0, numOf(raw.expenses)),
      tax: clampNum(numOf(raw.tax), 0, 90),
      buffer: clampNum(numOf(raw.buffer), 0, 80),
      hours: clampNum(numOf(raw.hours), 0.5, 80),
      weeks: clampNum(numOf(raw.weeks), 1, 52)
    };
  }

  function calcRate(raw) {
    var n = normalize(raw);
    var taxRate = n.tax / 100;
    var buffer = n.buffer / 100;
    var annualHours = n.hours * n.weeks;
    var preTaxProfit = n.target / (1 - taxRate);
    var taxReserve = preTaxProfit - n.target;
    var subtotal = preTaxProfit + n.expenses;
    var revenueTarget = subtotal / (1 - buffer);
    var bufferAmount = revenueTarget - subtotal;
    var hourlyRaw = annualHours > 0 ? revenueTarget / annualHours : 0;
    var hourly = Math.ceil(hourlyRaw - 1e-9);
    var quoteRate = Math.ceil(hourlyRaw / 5 - 1e-9) * 5;
    if (quoteRate < hourly) quoteRate = hourly;
    var dayRate = Math.ceil(hourlyRaw * 8 - 1e-9);
    var monthlyRevenue = revenueTarget / 12;
    var weeklyRevenue = n.weeks > 0 ? revenueTarget / n.weeks : 0;
    return {
      currency: n.currency, symbol: n.symbol,
      target: n.target, expenses: n.expenses, taxRate: n.tax, bufferRate: n.buffer,
      hours: n.hours, weeks: n.weeks, annualHours: annualHours,
      preTaxProfit: preTaxProfit, taxReserve: taxReserve,
      revenueTarget: revenueTarget, bufferAmount: bufferAmount,
      hourlyRaw: hourlyRaw, hourly: hourly, quoteRate: quoteRate,
      dayRate: dayRate, monthlyRevenue: monthlyRevenue, weeklyRevenue: weeklyRevenue
    };
  }

  function calcTakeHome(raw) {
    var n = normalize(raw);
    var rate = Math.max(0, numOf(raw.rate));
    var annualHours = n.hours * n.weeks;
    var revenue = rate * annualHours;
    var taxableProfit = Math.max(0, revenue - n.expenses);
    var tax = taxableProfit * (n.tax / 100);
    var takeHome = taxableProfit - tax;
    return {
      rate: rate, annualHours: annualHours, revenue: revenue,
      expenses: n.expenses, taxableProfit: taxableProfit, tax: tax, takeHome: takeHome,
      monthlyTakeHome: takeHome / 12
    };
  }

  /* ------------------------------------------------------------------ *
   *  DOM wiring
   * ------------------------------------------------------------------ */
  function readForm() {
    var curSel = $('#currency');
    return {
      currency: curSel ? curSel.value : 'USD',
      target: $('#target-income') ? $('#target-income').value : 0,
      expenses: $('#expenses') ? $('#expenses').value : 0,
      tax: $('#tax-rate') ? $('#tax-rate').value : 0,
      buffer: $('#buffer') ? $('#buffer').value : 0,
      hours: $('#billable-hours') ? $('#billable-hours').value : 0,
      weeks: $('#weeks') ? $('#weeks').value : 0,
      rate: $('#check-rate') ? $('#check-rate').value : 0
    };
  }

  function lastCalc() { return calcRate(readForm()); }

  function render() {
    var raw = readForm();
    var r = calcRate(raw);
    var sym = r.symbol;

    $all('.unit-cur').forEach(function (el) { el.textContent = sym; });
    ['#cur-unit-1', '#cur-unit-2', '#cur-unit-3'].forEach(function (sel) {
      var el = $(sel); if (el) el.textContent = sym;
    });

    var rateEl = $('#rate-value');
    if (rateEl) {
      rateEl.setAttribute('data-rate', String(r.hourly));
      rateEl.innerHTML = esc(sym) + fmtNum(r.hourly) + '<span>/hr</span>';
    }
    var sub = $('#rate-sub');
    if (sub) {
      sub.textContent = 'Minimum whole-unit rate to take home ' + money(r.target, sym) + ' a year on ' + fmtNum(r.annualHours) + ' billable hours.';
    }

    var badges = [];
    badges.push('<span class="badge badge-violet">Quote-ready ' + money(r.quoteRate, sym) + '/hr</span>');
    badges.push('<span class="badge badge-mint">Day rate ' + money(r.dayRate, sym) + '</span>');
    badges.push('<span class="badge badge-sky">' + fmtNum(r.hours) + ' hrs/wk × ' + fmtNum(r.weeks) + ' wks</span>');
    if (r.taxRate >= 25) badges.push('<span class="badge badge-peach">Tax reserve ' + pct(r.taxRate / 100) + '</span>');
    var badgeEl = $('#result-badges');
    if (badgeEl) badgeEl.innerHTML = badges.join('');

    var rows = [
      ['Target take-home (after tax)', money(r.target, sym)],
      ['Tax reserve (' + fmtNum(r.taxRate, 1) + '% on profit)', money(r.taxReserve, sym)],
      ['Business expenses', money(r.expenses, sym)],
      ['Profit buffer (' + fmtNum(r.bufferRate, 1) + '%)', money(r.bufferAmount, sym)],
      ['Revenue target (pre-tax)', money(r.revenueTarget, sym)],
      ['Billable hours per year', fmtNum(r.annualHours) + ' hrs']
    ];
    var bd = $('#breakdown');
    if (bd) {
      bd.innerHTML = rows.map(function (row) {
        return '<div class="bd-row"><dt>' + esc(row[0]) + '</dt><dd>' + esc(row[1]) + '</dd></div>';
      }).join('') +
        '<div class="bd-row bd-row-total"><dt>Minimum hourly rate</dt><dd id="breakdown-rate">' + esc(money(r.hourly, sym)) + '/hr</dd></div>';
    }

    var grid = $('#result-grid');
    if (grid) {
      grid.innerHTML =
        '<div class="rg-item"><span>Monthly revenue target</span><strong>' + esc(money(r.monthlyRevenue, sym)) + '</strong></div>' +
        '<div class="rg-item"><span>Weekly revenue target</span><strong>' + esc(money(r.weeklyRevenue, sym)) + '</strong></div>' +
        '<div class="rg-item"><span>Day rate (8 hrs)</span><strong>' + esc(money(r.dayRate, sym)) + '</strong></div>' +
        '<div class="rg-item"><span>Quote-ready rate</span><strong>' + esc(money(r.quoteRate, sym)) + '/hr</strong></div>';
    }

    var note = $('#result-note');
    if (note) {
      note.innerHTML = 'Raw calculation: ' + esc(money(r.hourlyRaw, sym, 2)) + '/hr → minimum <strong>' + esc(money(r.hourly, sym)) + '/hr</strong>, quote-ready <strong>' + esc(money(r.quoteRate, sym)) + '/hr</strong>. Never quote below the minimum.';
    }

    var ex = $('#formula-example');
    if (ex) {
      ex.innerHTML = 'Example: (' + esc(money(r.target, sym)) + ' ÷ ' + (1 - r.taxRate / 100).toFixed(2) + ' + ' + esc(money(r.expenses, sym)) + ') ÷ ' + (1 - r.bufferRate / 100).toFixed(2) + ' ÷ (' + fmtNum(r.hours) + ' × ' + fmtNum(r.weeks) + ') = ' + esc(money(r.hourlyRaw, sym, 2)) + ' → <strong>' + esc(money(r.hourly, sym)) + '/hr</strong>';
    }

    /* reverse check */
    var t = calcTakeHome(raw);
    var rv = $('#reverse-takehome');
    if (rv) {
      rv.setAttribute('data-amount', String(Math.round(t.takeHome)));
      rv.textContent = money(t.takeHome, sym);
    }
    var rn = $('#reverse-note');
    if (rn) {
      if (t.rate <= 0) {
        rn.textContent = 'Enter an hourly rate to see the take-home.';
      } else if (t.takeHome < r.target) {
        rn.innerHTML = 'That is <strong>' + esc(money(r.target - t.takeHome, sym)) + '</strong> short of your target — below your minimum rate of ' + esc(money(r.hourly, sym)) + '/hr.';
      } else {
        rn.innerHTML = 'Revenue ' + esc(money(t.revenue, sym)) + ' − expenses ' + esc(money(t.expenses, sym)) + ' − tax ' + esc(money(t.tax, sym)) + ' = take-home. It clears your target by <strong>' + esc(money(t.takeHome - r.target, sym)) + '</strong>.';
      }
    }
  }

  function applyValues(v, updateHash) {
    if (!v) return;
    if ($('#currency') && v.currency != null && POLICY.currencies[v.currency]) $('#currency').value = v.currency;
    if ($('#target-income') && v.target != null) $('#target-income').value = v.target;
    if ($('#expenses') && v.expenses != null) $('#expenses').value = v.expenses;
    if ($('#tax-rate') && v.tax != null) $('#tax-rate').value = v.tax;
    if ($('#billable-hours') && v.hours != null) $('#billable-hours').value = v.hours;
    if ($('#weeks') && v.weeks != null) $('#weeks').value = v.weeks;
    if ($('#buffer') && v.buffer != null) $('#buffer').value = v.buffer;
    if ($('#check-rate') && v.checkRate != null) $('#check-rate').value = v.checkRate;
    render();
    if (updateHash !== false) setUrlHash();
  }

  function setUrlHash() {
    if (!history.replaceState) return;
    var raw = readForm();
    var r = calcRate(raw);
    var q = [
      'cur=' + encodeURIComponent(raw.currency),
      'income=' + encodeURIComponent(Math.round(r.target)),
      'exp=' + encodeURIComponent(Math.round(r.expenses)),
      'tax=' + encodeURIComponent(r.taxRate),
      'hours=' + encodeURIComponent(r.hours),
      'weeks=' + encodeURIComponent(r.weeks),
      'buffer=' + encodeURIComponent(r.bufferRate),
      'rate=' + encodeURIComponent(numOf(raw.rate))
    ].join('&');
    try { history.replaceState(null, '', '?' + q + location.hash); } catch (e) { /* ignore */ }
  }

  function readQuery() {
    var p = new URLSearchParams(location.search);
    if (!p.toString()) return null;
    var out = {};
    if (p.has('cur')) out.currency = p.get('cur');
    if (p.has('income')) out.target = p.get('income');
    if (p.has('exp')) out.expenses = p.get('exp');
    if (p.has('tax')) out.tax = p.get('tax');
    if (p.has('hours')) out.hours = p.get('hours');
    if (p.has('weeks')) out.weeks = p.get('weeks');
    if (p.has('buffer')) out.buffer = p.get('buffer');
    if (p.has('rate')) out.checkRate = p.get('rate');
    return out;
  }

  function toast(msg) {
    var el = $('#toast');
    if (!el) return;
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { el.hidden = true; }, 2200);
  }

  function copyText(text, doneMsg) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast(doneMsg); }, function () { fallbackCopy(text, doneMsg); });
    } else {
      fallbackCopy(text, doneMsg);
    }
  }
  function fallbackCopy(text, doneMsg) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      document.execCommand('copy'); document.body.removeChild(ta);
      toast(doneMsg);
    } catch (e) { toast('Copy failed — select the text manually.'); }
  }

  function summaryText() {
    var r = lastCalc();
    var sym = r.symbol;
    return [
      'My freelance rate — RateLadder',
      'Take-home target: ' + money(r.target, sym) + '/yr',
      'Tax rate: ' + fmtNum(r.taxRate, 1) + '% · Expenses: ' + money(r.expenses, sym) + ' · Buffer: ' + fmtNum(r.bufferRate, 1) + '%',
      'Billable hours: ' + fmtNum(r.hours) + '/wk × ' + fmtNum(r.weeks) + ' wks = ' + fmtNum(r.annualHours) + ' hrs/yr',
      'Revenue target: ' + money(r.revenueTarget, sym),
      'Minimum rate: ' + money(r.hourly, sym) + '/hr · Quote-ready: ' + money(r.quoteRate, sym) + '/hr · Day rate: ' + money(r.dayRate, sym)
    ].join('\n');
  }

  function renderPromo() {
    var slot = $('#promo-slot');
    if (!slot) return;
    var p = CFG.promoCard || {};
    var links = CFG.crossLink || {};
    var html = '';
    if (p.enabled && p.url) {
      slot.hidden = false;
      slot.setAttribute('data-slot-state', 'active');
      var bullets = Array.isArray(p.bullets) && p.bullets.length
        ? '<ul class="promo-bullets">' + p.bullets.map(function (b) { return '<li>' + esc(b) + '</li>'; }).join('') + '</ul>'
        : '';
      html +=
        '<aside class="promo-card" id="promo-card" aria-label="' + esc(p.title || 'Recommended product') + '">' +
          '<div class="promo-body">' +
            (p.kicker ? '<span class="promo-kicker">' + esc(p.kicker) + '</span>' : '') +
            '<h3 class="promo-title">' + esc(p.title || '') + '</h3>' +
            '<p class="promo-desc">' + esc(p.description || '') + '</p>' +
            bullets +
            (p.note ? '<p class="promo-note">' + esc(p.note) + '</p>' : '') +
          '</div>' +
          '<div class="promo-action">' +
            '<a class="btn btn-primary promo-cta" id="promo-cta" href="' + esc(p.url) + '" target="_blank" rel="' + esc(p.rel || 'noopener sponsored') + '">' + esc(p.ctaLabel || 'See details') + '</a>' +
          '</div>' +
        '</aside>';
    }
    if (links.enabled && links.url) {
      html += '<p class="cross-link"><a href="' + esc(links.url) + '" target="_blank" rel="noopener">' + esc(links.label || links.url) + ' →</a></p>';
    }
    if (!html) {
      slot.hidden = true;
      slot.setAttribute('data-slot-state', 'off');
      slot.innerHTML = '';
    } else {
      slot.hidden = false;
      slot.setAttribute('data-slot-state', 'active');
      slot.innerHTML = html;
    }
  }

  /* ------------------------------------------------------------------ *
   *  Init
   * ------------------------------------------------------------------ */
  function init() {
    if (!$('#calc-form')) return;

    var q = readQuery();
    if (q) applyValues(q, false);

    var form = $('#calc-form');
    form.addEventListener('submit', function (e) { e.preventDefault(); render(); setUrlHash(); });
    ['input', 'change'].forEach(function (evt) {
      form.addEventListener(evt, function () { render(); setUrlHash(); });
    });
    var check = $('#check-rate');
    if (check) check.addEventListener('input', function () { render(); setUrlHash(); });

    var reset = $('#calc-reset');
    if (reset) reset.addEventListener('click', function () { applyValues(POLICY.presets.default); });

    $all('.preset').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var key = btn.getAttribute('data-preset');
        $all('.preset').forEach(function (b) { b.setAttribute('aria-pressed', b === btn ? 'true' : 'false'); });
        applyValues(POLICY.presets[key]);
      });
    });

    $all('.chip-btn[data-target]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var el = $('#target-income');
        if (el) { el.value = btn.getAttribute('data-target'); render(); setUrlHash(); }
      });
    });

    var copyBtn = $('#copy-result');
    if (copyBtn) copyBtn.addEventListener('click', function () { copyText(summaryText(), 'Summary copied to clipboard.'); });
    var linkBtn = $('#copy-link');
    if (linkBtn) linkBtn.addEventListener('click', function () { copyText(location.href.split('#')[0] + location.search, 'Link copied to clipboard.'); });

    renderPromo();
    render();
  }

  window.FreelanceRateCalc = {
    POLICY: POLICY,
    normalize: normalize,
    calcRate: calcRate,
    calcTakeHome: calcTakeHome,
    money: money
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
