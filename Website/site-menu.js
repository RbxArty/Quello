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
    en: { open: 'Open menu', close: 'Close menu', nav: 'NAVIGATION', docs: 'Documentation', dash: 'Dashboard', profile: 'Profile',
      quello: 'QUELLO', about: 'About the Creator', feedback: 'Feedback Center', discovery: 'Server Discovery', ach: 'Achievements', telegram: 'Telegram of the Creator',
      legal: 'LEGAL', terms: 'Terms of Service', privacy: 'Privacy Policy' },
    ru: { open: 'Открыть меню', close: 'Закрыть меню', nav: 'НАВИГАЦИЯ', docs: 'Документация', dash: 'Панель управления', profile: 'Профиль',
      quello: 'QUELLO', about: 'О создателе', feedback: 'Центр отзывов', discovery: 'Поиск серверов', ach: 'Достижения', telegram: 'Telegram создателя',
      legal: 'ПРАВОВАЯ ИНФОРМАЦИЯ', terms: 'Условия использования', privacy: 'Политика конфиденциальности' },
    de: { open: 'Menü öffnen', close: 'Menü schließen', nav: 'NAVIGATION', docs: 'Dokumentation', dash: 'Dashboard', profile: 'Profil',
      quello: 'QUELLO', about: 'Über den Ersteller', feedback: 'Feedback-Center', discovery: 'Server entdecken', ach: 'Erfolge', telegram: 'Telegram des Erstellers',
      legal: 'RECHTLICHES', terms: 'Nutzungsbedingungen', privacy: 'Datenschutzrichtlinie' },
    fr: { open: 'Ouvrir le menu', close: 'Fermer le menu', nav: 'NAVIGATION', docs: 'Documentation', dash: 'Tableau de bord', profile: 'Profil',
      quello: 'QUELLO', about: 'À propos du créateur', feedback: 'Centre de retours', discovery: 'Découverte de serveurs', ach: 'Succès', telegram: 'Telegram du créateur',
      legal: 'MENTIONS LÉGALES', terms: "Conditions d'utilisation", privacy: 'Politique de confidentialité' },
    it: { open: 'Apri il menu', close: 'Chiudi il menu', nav: 'NAVIGAZIONE', docs: 'Documentazione', dash: 'Dashboard', profile: 'Profilo',
      quello: 'QUELLO', about: 'Info sul creatore', feedback: 'Centro feedback', discovery: 'Scopri i server', ach: 'Traguardi', telegram: 'Telegram del creatore',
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

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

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
    // brand may sit inside a nested header container (e.g. .about-nav-inner):
    // insert relative to the brand's own parent, not the header element.
    brand.parentNode.insertBefore(wrap, brand);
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
        '<a class="qsm-link" href="index.html#home"><span class="qsm-icon" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg></span><span>' + esc(t.docs) + '</span></a>' +
        '<a class="qsm-link" href="' + (signedInNow ? 'dashboard.html' : 'login.html') + '"><span class="qsm-icon" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg></span><span>' + esc(t.dash) + '</span></a>' +
        '<a class="qsm-link" href="achievements.html"><span class="qsm-icon qi qi-user" aria-hidden="true"></span><span>' + esc(t.profile) + '</span></a>' +
        '<div class="side-divider"></div>' +
        '<div class="qsm-label">' + esc(t.quello) + '</div>' +
        '<a class="qsm-link" href="about.html"><span class="qsm-icon" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.9 5.7a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3z"/></svg></span><span>' + esc(t.about) + '</span></a>' +
        '<a class="qsm-link" href="feedback.html"><span class="qsm-icon" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/></svg></span><span>' + esc(t.feedback) + '</span></a>' +
        '<a class="qsm-link" href="server-discovery.html"><span class="qsm-icon" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg></span><span>' + esc(t.discovery) + '</span></a>' +
        '<a class="qsm-link" href="achievements.html"><span class="qsm-icon" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/></svg></span><span>' + esc(t.ach) + '</span></a>' +
        '<a class="qsm-link" href="https://t.me/+79871360335" target="_blank" rel="noopener noreferrer"><span class="qsm-icon" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m22 3-2.2 17.2a1.2 1.2 0 0 1-1.9.8L12 17.5l-3.4 3.3c-.7.7-1.9.3-2-.7L5.5 15 2.6 13c-1-.6-.8-2 .3-2.4L20 2.6c.9-.3 1.9.5 2 1.4Z"/><path d="m12 17.5 8-13.5"/></svg></span><span>' + esc(t.telegram) + '</span></a>' +
        '<div class="side-divider"></div>' +
        '<div class="qsm-label">' + esc(t.legal) + '</div>' +
        '<a class="qsm-link" href="terms.html"><span class="qsm-icon" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg></span><span>' + esc(t.terms) + '</span></a>' +
        '<a class="qsm-link" href="privacy.html"><span class="qsm-icon" aria-hidden="true"><svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg></span><span>' + esc(t.privacy) + '</span></a>' +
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
      var map = [['docs', 0], ['dash', 1], ['profile', 2], ['about', 3], ['feedback', 4], ['discovery', 5], ['ach', 6], ['terms', 7], ['privacy', 8]];
      var links = aside.querySelectorAll('.qsm-link span:last-child');
      map.forEach(function (pair) { if (links[pair[1]]) links[pair[1]].textContent = tt[pair[0]]; });
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build); else build();
})();
