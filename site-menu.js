/* Copyright (c) 2026 Quello. All rights reserved. */
/* Quello — shared side-menu (burger button + slide-out drawer), site-wide.
   Why this exists: dashboard.html and index.html each build their own burger
   button + #sideMenu + overlay inline, with their own copy of the open/close
   JS. Every other page (about, terms, privacy, profile, feedback,
   server-discovery, global-leaderboard*) had no burger at all — the header
   was missing one of its required elements. Rather than hand-duplicating the
   dashboard/index markup onto 7+ files (and ending up with an 8th copy of the
   open/close logic), this single script:
     1) does nothing on pages that already have their own #sideMenu
        (dashboard.html, index.html keep exactly what they have today),
     2) on every other page, inserts a .menu-toggle button as the first item
        of the existing header, wrapped together with the existing brand
        link so the header's own flex layout (space-between: brand | actions)
        is preserved, and appends a shared .side-menu + .menu-overlay using
        the same CSS classes already defined in style.css (loaded everywhere).
   Reusing style.css's existing .menu-toggle / .side-menu / .menu-overlay /
   .menu-close rules means no visual drift from the dashboard/index version;
   only the link list itself (site-menu.css) is new, self-contained CSS so
   this never depends on auth.css being present on the page. */
(function () {
  'use strict';

  if (document.getElementById('sideMenu')) return; // dashboard.html / index.html already have their own

  var HEADERS = ['.q-account-header', '.about-nav', '.legal-nav', '.global-board-header', '.nav .nav-inner', '.nav-inner'];
  var BRANDS = ['.q-account-brand', '.about-brand', '.legal-brand', '.global-board-brand', '.brand'];

  var LANG_KEY = 'quello-site-language-v2';
  var TOKEN_KEY = 'quello-dash-token';

  var L = {
    en: { open: 'Open menu', close: 'Close menu', nav: 'NAVIGATION', docs: 'Documentation', dash: 'Dashboard',
      quello: 'QUELLO', about: 'About the Creator', feedback: 'Feedback Center', discovery: 'Server Discovery', ach: 'Achievements',
      legal: 'LEGAL', terms: 'Terms of Service', privacy: 'Privacy Policy' },
    ru: { open: 'Открыть меню', close: 'Закрыть меню', nav: 'НАВИГАЦИЯ', docs: 'Документация', dash: 'Панель управления',
      quello: 'QUELLO', about: 'О создателе', feedback: 'Центр отзывов', discovery: 'Поиск серверов', ach: 'Достижения',
      legal: 'ПРАВОВАЯ ИНФОРМАЦИЯ', terms: 'Условия использования', privacy: 'Политика конфиденциальности' },
    de: { open: 'Menü öffnen', close: 'Menü schließen', nav: 'NAVIGATION', docs: 'Dokumentation', dash: 'Dashboard',
      quello: 'QUELLO', about: 'Über den Ersteller', feedback: 'Feedback-Center', discovery: 'Server entdecken', ach: 'Erfolge',
      legal: 'RECHTLICHES', terms: 'Nutzungsbedingungen', privacy: 'Datenschutzrichtlinie' },
    fr: { open: 'Ouvrir le menu', close: 'Fermer le menu', nav: 'NAVIGATION', docs: 'Documentation', dash: 'Tableau de bord',
      quello: 'QUELLO', about: 'À propos du créateur', feedback: 'Centre de retours', discovery: 'Découverte de serveurs', ach: 'Succès',
      legal: 'MENTIONS LÉGALES', terms: "Conditions d'utilisation", privacy: 'Politique de confidentialité' },
    it: { open: 'Apri il menu', close: 'Chiudi il menu', nav: 'NAVIGAZIONE', docs: 'Documentazione', dash: 'Dashboard',
      quello: 'QUELLO', about: 'Info sul creatore', feedback: 'Centro feedback', discovery: 'Scopri i server', ach: 'Traguardi',
      legal: 'NOTE LEGALI', terms: 'Termini di servizio', privacy: 'Informativa sulla privacy' }
  };

  function lang() {
    try { var l = localStorage.getItem(LANG_KEY); if (l && L[l]) return l; } catch (e) { /* ignore */ }
    var d = (document.documentElement.lang || 'en').slice(0, 2);
    return L[d] ? d : 'en';
  }

  function signedIn() {
    try { return !!localStorage.getItem(TOKEN_KEY); } catch (e) { return false; }
  }

  function first(selectors) {
    for (var i = 0; i < selectors.length; i++) {
      var el = document.querySelector(selectors[i]);
      if (el) return el;
    }
    return null;
  }

  function esc(s) { var d = document.createElement('div'); d.textContent = String(s == null ? '' : s); return d.innerHTML; }

  function build() {
    var header = first(HEADERS);
    if (!header) return;
    var brand = header.querySelector(BRANDS.join(',')) || header.firstElementChild;
    if (!brand) return;

    var t = L[lang()];

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.id = 'menuToggle';
    btn.className = 'menu-toggle';
    btn.setAttribute('aria-controls', 'sideMenu');
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-label', t.open);
    btn.textContent = '☰';

    // Wrap burger + existing brand together so the header's own
    // space-between layout (brand-group | actions) is unaffected.
    var wrap = document.createElement('div');
    wrap.className = 'site-menu-brand-wrap';
    header.insertBefore(wrap, brand);
    wrap.appendChild(btn);
    wrap.appendChild(brand);

    var overlay = document.createElement('div');
    overlay.id = 'menuOverlay';
    overlay.className = 'menu-overlay';
    document.body.appendChild(overlay);

    var signedInNow = signedIn();
    var aside = document.createElement('aside');
    aside.id = 'sideMenu';
    aside.className = 'side-menu';
    aside.setAttribute('aria-hidden', 'true');
    aside.innerHTML =
      '<div class="side-menu-head">' +
        '<div class="side-brand"><img src="quello-avatar.webp" alt="Quello" width="34" height="34" decoding="async" loading="lazy"><strong>Quello</strong></div>' +
        '<button type="button" id="siteMenuClose" class="menu-close" aria-label="' + esc(t.close) + '">×</button>' +
      '</div>' +
      '<div class="side-menu-links qsm-links">' +
        '<div class="qsm-label">' + esc(t.nav) + '</div>' +
        '<a class="qsm-link" href="index.html#home"><span class="qsm-icon" aria-hidden="true">📖</span><span>' + esc(t.docs) + '</span></a>' +
        '<a class="qsm-link" href="' + (signedInNow ? 'dashboard.html' : 'login.html') + '"><span class="qsm-icon" aria-hidden="true">▣</span><span>' + esc(t.dash) + '</span></a>' +
        '<div class="side-divider"></div>' +
        '<div class="qsm-label">' + esc(t.quello) + '</div>' +
        '<a class="qsm-link" href="about.html"><span class="qsm-icon" aria-hidden="true">✦</span><span>' + esc(t.about) + '</span></a>' +
        '<a class="qsm-link" href="feedback.html"><span class="qsm-icon" aria-hidden="true">✉</span><span>' + esc(t.feedback) + '</span></a>' +
        '<a class="qsm-link" href="server-discovery.html"><span class="qsm-icon" aria-hidden="true">⌕</span><span>' + esc(t.discovery) + '</span></a>' +
        '<a class="qsm-link" href="achievements.html"><span class="qsm-icon" aria-hidden="true">🏆</span><span>' + esc(t.ach) + '</span></a>' +
        '<div class="side-divider"></div>' +
        '<div class="qsm-label">' + esc(t.legal) + '</div>' +
        '<a class="qsm-link" href="terms.html"><span class="qsm-icon" aria-hidden="true">§</span><span>' + esc(t.terms) + '</span></a>' +
        '<a class="qsm-link" href="privacy.html"><span class="qsm-icon" aria-hidden="true">🔒</span><span>' + esc(t.privacy) + '</span></a>' +
      '</div>';
    document.body.appendChild(aside);

    function setMenu(open) {
      aside.classList.toggle('open', open);
      overlay.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', String(open));
      aside.setAttribute('aria-hidden', String(!open));
      document.body.classList.toggle('menu-open', open);
    }
    btn.addEventListener('click', function () { setMenu(true); });
    aside.querySelector('#siteMenuClose').addEventListener('click', function () { setMenu(false); });
    overlay.addEventListener('click', function () { setMenu(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setMenu(false); });

    window.addEventListener('quello:languagechange', function () {
      var tt = L[lang()];
      btn.setAttribute('aria-label', tt.open);
      var labels = aside.querySelectorAll('.qsm-label');
      var keys = ['nav', 'quello', 'legal'];
      labels.forEach(function (el, i) { if (keys[i]) el.textContent = tt[keys[i]]; });
      var map = [['docs', 0], ['dash', 1], ['about', 2], ['feedback', 3], ['discovery', 4], ['ach', 5], ['terms', 6], ['privacy', 7]];
      var links = aside.querySelectorAll('.qsm-link span:last-child');
      map.forEach(function (pair) { if (links[pair[1]]) links[pair[1]].textContent = tt[pair[0]]; });
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build); else build();
})();
