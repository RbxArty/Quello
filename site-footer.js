/* Copyright (c) 2026 Quello. All rights reserved. */
/* Quello — shared page chrome: site footer + theme toggle everywhere.
   Why this exists: the footer with copyright/license details only existed on
   index.html and the legal pages, and the theme toggle was missing on
   about/terms/privacy. Rather than hand-copying markup onto every page,
   this single script (loaded on every page before </body>):
     1) injects a shared footer with copyright, license and legal links on
        pages that do not already have their own <footer>,
     2) appends the standard theme toggle to header action containers that
        lack one (theme-switch.js already wires #themeToggle site-wide).
   Self-contained styles so it never depends on page-specific CSS. */
(function () {
  'use strict';

  var L = {
    en: { rights: 'All rights reserved.', home: 'Home', terms: 'Terms of Service', privacy: 'Privacy Policy', license: 'License', twemoji: 'Emoji art: Twemoji © X/Twitter and contributors, CC BY 4.0.' },
    ru: { rights: 'Все права защищены.', home: 'Главная', terms: 'Условия использования', privacy: 'Конфиденциальность', license: 'Лицензия', twemoji: 'Эмодзи-графика: Twemoji © X/Twitter и участники, CC BY 4.0.' },
    de: { rights: 'Alle Rechte vorbehalten.', home: 'Startseite', terms: 'Nutzungsbedingungen', privacy: 'Datenschutz', license: 'Lizenz', twemoji: 'Emoji-Grafik: Twemoji © X/Twitter und Mitwirkende, CC BY 4.0.' },
    fr: { rights: 'Tous droits réservés.', home: 'Home', terms: "Conditions d'utilisation", privacy: 'Confidentialité', license: 'Licence', twemoji: 'Émojis : Twemoji © X/Twitter et contributeurs, CC BY 4.0.' },
    it: { rights: 'Tutti i diritti riservati.', home: 'Home', terms: 'Termini di servizio', privacy: 'Privacy', license: 'Licenza', twemoji: 'Emoji: Twemoji © X/Twitter e contributori, CC BY 4.0.' }
  };
  var LINKS = [
    
    { key: 'terms', href: 'terms.html', icon: 'm16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z M7 21h10 M12 3v18 M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2' },
    { key: 'privacy', href: 'privacy.html', icon: 'M3 11h18v11H3z M7 11V7a5 5 0 0 1 10 0v4' },
    { key: 'license', href: 'LICENSE', icon: 'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z M14 2v6h6 M16 13H8 M16 17H8 M10 9H8' }
  ];

  function lang() {
    try {
      var saved = localStorage.getItem('quello-site-language-v2');
      if (saved && L[saved]) return saved;
    } catch (e) { /* ignore */ }
    var d = (document.documentElement.lang || 'en').slice(0, 2);
    return L[d] ? d : 'en';
  }

  function svg(paths) {
    var ns = 'http://www.w3.org/2000/svg';
    var el = document.createElementNS(ns, 'svg');
    el.setAttribute('viewBox', '0 0 24 24');
    el.setAttribute('aria-hidden', 'true');
    el.setAttribute('fill', 'none');
    el.setAttribute('stroke', 'currentColor');
    el.setAttribute('stroke-width', '2');
    el.setAttribute('stroke-linecap', 'round');
    el.setAttribute('stroke-linejoin', 'round');
    paths.split(' M').forEach(function (segment, index) {
      var path = document.createElementNS(ns, 'path');
      path.setAttribute('d', index === 0 ? segment : 'M' + segment);
      el.appendChild(path);
    });
    return el;
  }

  /* ---- 1) shared footer (only where the page has none) ---- */
  function buildFooter() {
    var style = document.createElement('style');
    style.textContent =
      '.site-footer{border-top:1px solid var(--line);margin-top:56px;padding:26px 0 34px;color:var(--text-4);font-size:12px}' +
      '.site-footer-inner{display:flex;flex-wrap:wrap;gap:10px 22px;align-items:center;justify-content:space-between;width:min(1160px,calc(100% - 36px));margin:0 auto}' +
      '.site-footer-brand{display:inline-flex;align-items:center;gap:8px;color:var(--text-3);font-weight:700}' +
      '.site-footer-brand img{width:22px;height:22px;border-radius:50%;object-fit:contain}' +
      '.site-footer nav{display:flex;flex-wrap:wrap;gap:6px 16px}' +
      '.site-footer nav a{display:inline-flex;align-items:center;gap:6px;color:var(--text-3);text-decoration:none;font-weight:650}' +
      '.site-footer nav a:hover{color:var(--text-strong);text-decoration:underline}' +
      '.site-footer nav svg{width:15px;height:15px;flex:none}' +
      '.site-footer-credits{display:block;width:min(1160px,calc(100% - 36px));margin:13px auto 0;color:var(--text-4);font-size:11px;line-height:1.6}' +
      '@media(max-width:620px){.site-footer{margin-top:34px;padding:20px 0 26px}.site-footer-inner{flex-direction:column;align-items:flex-start}}' +
      // unified back buttons on every page
      '.quello-back-nav{margin:0 0 20px}' +
      'a.q-account-back,a.about-back,a.universe-back,a.global-board-back,.quello-back-nav a{display:inline-flex;align-items:center;gap:7px;min-height:40px;padding:9px 14px;border:1px solid var(--line-strong);border-radius:12px;background:var(--surface);color:var(--text);font:600 13px var(--font-ui,Arial,sans-serif);text-decoration:none;transition:transform .18s,border-color .18s,background .18s}' +
      'a.q-account-back:hover,a.about-back:hover,.quello-back-nav a:hover{transform:translateY(-2px);border-color:var(--accent);background:var(--surface-hover);text-decoration:none}' +
      // === global anti-stick layer: buttons never touch anything ===
      // 1) every known button-row container is a flex row with a guaranteed gap
      ':where(.btn-row,.creator-button-row,.creator-actions,.creator-toolbar,.header-tools,.q-account-actions,.about-nav-actions,.legal-nav-actions,.global-board-actions,.feedback-actions,.global-board-updated-row,.ach-share-row,.creator-force-leave .creator-button-row){display:flex;flex-wrap:wrap;gap:10px;align-items:center}' +
      // 2) vertical breathing room around every button (zero-specificity: real margins win)
      ':where(button):where([class]){margin-block:4px}' +
      // 3) horizontal breathing between adjacent buttons in plain block flow
      ':where(button + button){margin-inline-start:8px}' +
      // 4) stacked cards/boxes in the admin drawer and on account pages keep distance
      '.creator-console-content > * + *{margin-top:16px}' +
      '.creator-force-leave > * + *{margin-top:10px}' +
      '.creator-form-field{margin:0 0 12px}' +
      '.q-account-main > * + *{margin-top:14px}' +
      '.q-account-main .q-account-hero{margin-top:0}' +
      // anti-stick: button rows never touch each other or neighbouring cards
      '.btn-row,.creator-button-row,.creator-actions,.creator-toolbar,.creator-force-leave .creator-button-row{display:flex;flex-wrap:wrap;gap:9px;align-items:center}' +
      '.creator-form-field{margin:0 0 12px}' +
      '.creator-console-content > * + *{margin-top:16px}' +
      '.creator-force-leave > * + *{margin-top:10px}' +
      '.creator-force-leave .creator-form-field{margin-bottom:4px}' +
      '.q-account-main > * + *{margin-top:14px}' +
      '.quello-back-nav{margin:0 0 20px}' +
      // round Admin Panel button: the text glyph rode high — replace it with a perfectly centered SVG
      'body .creator-fab{display:inline-grid;place-items:center;padding:0}' +
      // the inline SVG icon comes from creator-console.js; the old text glyph must not paint twice
      'body .creator-fab::before{content:none!important}' +
      '.creator-fab .creator-fab-label{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}' +
      '.creator-fab svg{width:24px;height:24px;color:#fff;filter:drop-shadow(0 1px 6px rgba(255,255,255,.25))}' +
      // admin panel action rows never stick together
      '.creator-actions,.creator-toolbar{display:flex;flex-wrap:wrap;gap:9px;align-items:center}' +
      // header action containers never stick together
      '.about-nav-actions,.legal-nav-actions,.global-board-actions{display:flex;align-items:center;gap:9px}' +
      '.header-tools{display:flex;align-items:center;gap:9px}';
    document.head.appendChild(style);

    var t = L[lang()];
    var year = new Date().getFullYear();

    var footer = document.createElement('footer');
    footer.className = 'site-footer';
    var inner = document.createElement('div');
    inner.className = 'site-footer-inner';

    var brand = document.createElement('span');
    brand.className = 'site-footer-brand';
    var logo = document.createElement('img');
    logo.src = 'quello-avatar.webp';
    logo.alt = '';
    logo.width = 22;
    logo.height = 22;
    logo.loading = 'lazy';
    logo.decoding = 'async';
    var rights = document.createElement('span');
    rights.textContent = '© ' + year + ' Quello — ' + t.rights;
    brand.append(logo, rights);

    var nav = document.createElement('nav');
    nav.setAttribute('aria-label', 'Footer');
    var labels = {};
    for (var i = 0; i < LINKS.length; i++) {
      var link = document.createElement('a');
      link.href = LINKS[i].href;
      labels[LINKS[i].key] = link;
      link.appendChild(svg(LINKS[i].icon));
      link.appendChild(document.createTextNode(t[LINKS[i].key]));
      nav.appendChild(link);
    }
    inner.append(brand, nav);
    footer.appendChild(inner);

    var credits = document.createElement('small');
    credits.className = 'site-footer-credits';
    credits.textContent = t.twemoji;
    footer.appendChild(credits);

    document.body.appendChild(footer);

    window.addEventListener('quello:languagechange', function () {
      var tt = L[lang()];
      rights.textContent = '© ' + year + ' Quello — ' + tt.rights;
      for (var key in labels) {
        if (labels[key] && tt[key]) labels[key].lastChild.textContent = tt[key];
      }
      credits.textContent = tt.twemoji;
    });
  }

  /* ---- 2) theme toggle where the header lacks one ---- */
  var SVG_NS = 'http://www.w3.org/2000/svg';

  function makeNode(tag, attrs) {
    var node = document.createElementNS(SVG_NS, tag);
    for (var attr in attrs) node.setAttribute(attr, attrs[attr]);
    return node;
  }

  function ensureThemeToggle() {
    if (document.getElementById('themeToggle') || document.querySelector('.theme-toggle')) return;
    var actions = document.querySelector('.about-nav-actions, .legal-nav-actions, .global-board-actions, .header-tools, .q-account-actions');
    if (!actions) return;
    var button = document.createElement('button');
    button.type = 'button';
    button.id = 'themeToggle';
    button.className = 'theme-toggle';
    button.title = 'Theme';
    button.setAttribute('aria-label', 'Toggle light / dark theme');
    var moon = makeNode('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true', 'class': 'icon-moon' });
    moon.appendChild(makeNode('path', { d: 'M20.6 14.4A8.6 8.6 0 0 1 9.6 3.4a.7.7 0 0 0-.9-.9 9.9 9.9 0 1 0 12.8 12.8.7.7 0 0 0-.9-.9Z', fill: 'currentColor' }));
    var sun = makeNode('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true', 'class': 'icon-sun' });
    sun.appendChild(makeNode('circle', { cx: '12', cy: '12', r: '4.6', fill: 'currentColor' }));
    var rays = makeNode('g', { stroke: 'currentColor', 'stroke-linecap': 'round', 'stroke-width': '2', fill: 'none' });
    ['M12 2.5v2', 'M12 19.5v2', 'M2.5 12h2', 'M19.5 12h2', 'M5.3 5.3l1.4 1.4', 'M17.3 6.7l1.4 1.4', 'M5.3 18.7l1.4-1.4', 'M17.3 17.3l1.4-1.4'].forEach(function (d) {
      rays.appendChild(makeNode('path', { d: d }));
    });
    sun.appendChild(rays);
    button.append(moon, sun);
    actions.appendChild(button);
  }

  buildFooter();
  ensureThemeToggle();
})();
