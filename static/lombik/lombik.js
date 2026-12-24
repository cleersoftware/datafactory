/*!
 * lombik.js: behaviour for server-rendered apps. No dependencies, no build step.
 *
 *   <top-menu>  <side-menu>  <menu-group>  <drop-down>
 *   sortable / draggable-free drag & drop, toasts, <dialog> helpers, CSRF for HTMX
 *
 * Every component styles itself through the --lk-* CSS variables in lombik.css,
 * so override those (or the classes) in your own CSS to make it look like yours.
 *
 * Icons: Lucide (ISC License, https://lucide.dev). Add your own with
 *   lombik.icons.rocket = '<path d="..."/>'
 */
(function () {
  'use strict';

  var lombik = (window.lombik = window.lombik || {});
  var hasPopover = typeof HTMLElement !== 'undefined' && HTMLElement.prototype.hasOwnProperty('popover');
  var uidCounter = 0;

  function uid(prefix) { return prefix + '-' + (++uidCounter); }
  function matches(query) { return window.matchMedia(query).matches; }
  function reducedMotion() { return matches('(prefers-reduced-motion: reduce)'); }
  function finePointer() { return matches('(hover: hover) and (pointer: fine)'); }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function emit(el, name, detail) {
    el.dispatchEvent(new CustomEvent(name, { bubbles: true, detail: detail || {} }));
  }
  function onReady(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn);
    else fn();
  }

  /* ------------------------------------------------------------------ icons */
  var ICONS = {
    "home": "<path d=\"M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8\"/> <path d=\"M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z\"/>",
    "dashboard": "<rect width=\"7\" height=\"9\" x=\"3\" y=\"3\" rx=\"1\"/> <rect width=\"7\" height=\"5\" x=\"14\" y=\"3\" rx=\"1\"/> <rect width=\"7\" height=\"9\" x=\"14\" y=\"12\" rx=\"1\"/> <rect width=\"7\" height=\"5\" x=\"3\" y=\"16\" rx=\"1\"/>",
    "grid": "<rect width=\"7\" height=\"7\" x=\"3\" y=\"3\" rx=\"1\"/> <rect width=\"7\" height=\"7\" x=\"14\" y=\"3\" rx=\"1\"/> <rect width=\"7\" height=\"7\" x=\"14\" y=\"14\" rx=\"1\"/> <rect width=\"7\" height=\"7\" x=\"3\" y=\"14\" rx=\"1\"/>",
    "list": "<path d=\"M3 5h.01\"/> <path d=\"M3 12h.01\"/> <path d=\"M3 19h.01\"/> <path d=\"M8 5h13\"/> <path d=\"M8 12h13\"/> <path d=\"M8 19h13\"/>",
    "users": "<path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\"/> <path d=\"M16 3.128a4 4 0 0 1 0 7.744\"/> <path d=\"M22 21v-2a4 4 0 0 0-3-3.87\"/> <circle cx=\"9\" cy=\"7\" r=\"4\"/>",
    "user": "<path d=\"M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2\"/> <circle cx=\"12\" cy=\"7\" r=\"4\"/>",
    "settings": "<path d=\"M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915\"/> <circle cx=\"12\" cy=\"12\" r=\"3\"/>",
    "folder": "<path d=\"M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z\"/>",
    "file": "<path d=\"M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z\"/> <path d=\"M14 2v5a1 1 0 0 0 1 1h5\"/> <path d=\"M10 9H8\"/> <path d=\"M16 13H8\"/> <path d=\"M16 17H8\"/>",
    "inbox": "<polyline points=\"22 12 16 12 14 15 10 15 8 12 2 12\"/> <path d=\"M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11\"/>",
    "mail": "<path d=\"m22 7-8.991 5.727a2 2 0 0 1-2.009 0L2 7\"/> <rect x=\"2\" y=\"4\" width=\"20\" height=\"16\" rx=\"2\"/>",
    "bell": "<path d=\"M10.268 21a2 2 0 0 0 3.464 0\"/> <path d=\"M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326\"/>",
    "search": "<path d=\"m21 21-4.34-4.34\"/> <circle cx=\"11\" cy=\"11\" r=\"8\"/>",
    "plus": "<path d=\"M5 12h14\"/> <path d=\"M12 5v14\"/>",
    "edit": "<path d=\"M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z\"/> <path d=\"m15 5 4 4\"/>",
    "trash": "<path d=\"M10 11v6\"/> <path d=\"M14 11v6\"/> <path d=\"M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6\"/> <path d=\"M3 6h18\"/> <path d=\"M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2\"/>",
    "logout": "<path d=\"m16 17 5-5-5-5\"/> <path d=\"M21 12H9\"/> <path d=\"M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4\"/>",
    "login": "<path d=\"m10 17 5-5-5-5\"/> <path d=\"M15 12H3\"/> <path d=\"M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4\"/>",
    "menu": "<path d=\"M4 5h16\"/> <path d=\"M4 12h16\"/> <path d=\"M4 19h16\"/>",
    "close": "<path d=\"M18 6 6 18\"/> <path d=\"m6 6 12 12\"/>",
    "chevron-down": "<path d=\"m6 9 6 6 6-6\"/>",
    "chevron-right": "<path d=\"m9 18 6-6-6-6\"/>",
    "chevron-left": "<path d=\"m15 18-6-6 6-6\"/>",
    "chart": "<path d=\"M3 3v16a2 2 0 0 0 2 2h16\"/> <path d=\"M18 17V9\"/> <path d=\"M13 17V5\"/> <path d=\"M8 17v-3\"/>",
    "calendar": "<path d=\"M8 2v3\"/> <path d=\"M16 2v3\"/> <rect x=\"3\" y=\"3\" width=\"18\" height=\"18\" rx=\"2\"/> <path d=\"M3 9h18\"/>",
    "clock": "<circle cx=\"12\" cy=\"12\" r=\"10\"/> <path d=\"M12 6v6l4 2\"/>",
    "star": "<path d=\"M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.12 2.12 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.12 2.12 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.12 2.12 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.12 2.12 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.12 2.12 0 0 0 1.597-1.16z\"/>",
    "heart": "<path d=\"M2 9.5a5.5 5.5 0 0 1 9.591-3.676.56.56 0 0 0 .818 0A5.49 5.49 0 0 1 22 9.5c0 2.29-1.5 4-3 5.5l-5.492 5.313a2 2 0 0 1-3 .019L5 15c-1.5-1.5-3-3.2-3-5.5\"/>",
    "check": "<path d=\"M20 6 9 17l-5-5\"/>",
    "info": "<circle cx=\"12\" cy=\"12\" r=\"10\"/> <path d=\"M12 16v-4\"/> <path d=\"M12 8h.01\"/>",
    "alert": "<path d=\"m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3\"/> <path d=\"M12 9v4\"/> <path d=\"M12 17h.01\"/>",
    "lock": "<rect width=\"18\" height=\"11\" x=\"3\" y=\"11\" rx=\"2\" ry=\"2\"/> <path d=\"M7 11V7a5 5 0 0 1 10 0v4\"/>",
    "key": "<path d=\"M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z\"/> <circle cx=\"16.5\" cy=\"7.5\" r=\".5\" fill=\"currentColor\"/>",
    "globe": "<circle cx=\"12\" cy=\"12\" r=\"10\"/> <path d=\"M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20\"/> <path d=\"M2 12h20\"/>",
    "cart": "<path d=\"m2.05 2.05 1.099-.028a1 1 0 0 1 1.008.815l2.69 14.347A1 1 0 0 0 7.83 18H18\"/> <path d=\"M4.563 5h16.435a1 1 0 0 1 .981 1.204l-1.026 6.226A2 2 0 0 1 18.962 14H6.25\"/> <circle cx=\"18\" cy=\"20\" r=\"2\"/> <circle cx=\"8\" cy=\"20\" r=\"2\"/>",
    "card": "<rect width=\"20\" height=\"14\" x=\"2\" y=\"5\" rx=\"2\"/> <line x1=\"2\" x2=\"22\" y1=\"10\" y2=\"10\"/> <path d=\"M6 14h2\"/>",
    "box": "<path d=\"M11 21.73a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73z\"/> <path d=\"M12 22V12\"/> <polyline points=\"3.29 7 12 12 20.71 7\"/> <path d=\"m7.5 4.27 9 5.15\"/>",
    "tag": "<path d=\"M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z\"/> <circle cx=\"7.5\" cy=\"7.5\" r=\".5\" fill=\"currentColor\"/>",
    "message": "<path d=\"M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z\"/>",
    "help": "<circle cx=\"12\" cy=\"12\" r=\"10\"/> <path d=\"M9 9.5a3 2.5 0 0 1 6 0c0 2-2 2-3 3.5\"/> <path d=\"M12 17h.01\"/>",
    "book": "<path d=\"M12 5v16\"/> <path d=\"M20.001 19A2 2 0 0 0 22 17V5a2 2 0 0 0-1.999-2L16 3.002A5 5 0 0 0 12 5a5 5 0 0 0-4-2H4a2 2 0 0 0-2 2v12a2 2 0 0 0 1.999 2H8a5 5 0 0 1 4 2 5 5 0 0 1 4-2z\"/>",
    "filter": "<path d=\"M10 20a1 1 0 0 0 .553.895l2 1A1 1 0 0 0 14 21v-7a2 2 0 0 1 .517-1.341L21.74 4.67A1 1 0 0 0 21 3H3a1 1 0 0 0-.742 1.67l7.225 7.989A2 2 0 0 1 10 14z\"/>",
    "download": "<path d=\"M12 15V3\"/> <path d=\"M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4\"/> <path d=\"m7 10 5 5 5-5\"/>",
    "upload": "<path d=\"M12 3v12\"/> <path d=\"m17 8-5-5-5 5\"/> <path d=\"M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4\"/>",
    "external": "<path d=\"M15 3h6v6\"/> <path d=\"M10 14 21 3\"/> <path d=\"M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6\"/>",
    "panel": "<rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\"/> <path d=\"M9 3v18\"/>",
    "grip": "<circle cx=\"9\" cy=\"12\" r=\"1\"/> <circle cx=\"9\" cy=\"5\" r=\"1\"/> <circle cx=\"9\" cy=\"19\" r=\"1\"/> <circle cx=\"15\" cy=\"12\" r=\"1\"/> <circle cx=\"15\" cy=\"5\" r=\"1\"/> <circle cx=\"15\" cy=\"19\" r=\"1\"/>",
    "moon": "<path d=\"M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401\"/>",
    "sun": "<circle cx=\"12\" cy=\"12\" r=\"4\"/> <path d=\"M12 2v2\"/> <path d=\"M12 20v2\"/> <path d=\"m4.93 4.93 1.41 1.41\"/> <path d=\"m17.66 17.66 1.41 1.41\"/> <path d=\"M2 12h2\"/> <path d=\"M20 12h2\"/> <path d=\"m6.34 17.66-1.41 1.41\"/> <path d=\"m19.07 4.93-1.41 1.41\"/>",
    "building": "<path d=\"M10 12h4\"/> <path d=\"M10 8h4\"/> <path d=\"M14 21v-3a2 2 0 0 0-4 0v3\"/> <path d=\"M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2\"/> <path d=\"M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16\"/>",
    "briefcase": "<path d=\"M16 20V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16\"/> <rect width=\"20\" height=\"14\" x=\"2\" y=\"6\" rx=\"2\"/>",
    "map": "<path d=\"M14.106 5.553a2 2 0 0 0 1.788 0l3.659-1.83A1 1 0 0 1 21 4.619v12.764a1 1 0 0 1-.553.894l-4.553 2.277a2 2 0 0 1-1.788 0l-4.212-2.106a2 2 0 0 0-1.788 0l-3.659 1.83A1 1 0 0 1 3 19.381V6.618a1 1 0 0 1 .553-.894l4.553-2.277a2 2 0 0 1 1.788 0z\"/> <path d=\"M15 5.764v15\"/> <path d=\"M9 3.236v15\"/>",
    "image": "<rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\" ry=\"2\"/> <circle cx=\"9\" cy=\"9\" r=\"2\"/> <path d=\"m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21\"/>",
    "link": "<path d=\"m11 6 1.5-1.5a5 5 0 0 1 8.415 3.51A5 5 0 0 1 19.5 11.5L18 13\"/> <path d=\"m13 18-1.5 1.5a5 5 0 0 1-8.415-3.51A5 5 0 0 1 4.5 12.5L6 11\"/> <path d=\"m9 15 6-6\"/>",
    "more": "<circle cx=\"12\" cy=\"12\" r=\"1\"/> <circle cx=\"19\" cy=\"12\" r=\"1\"/> <circle cx=\"5\" cy=\"12\" r=\"1\"/>",
    "activity": "<path d=\"M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2\"/>",
    "database": "<ellipse cx=\"12\" cy=\"5\" rx=\"9\" ry=\"3\"/> <path d=\"M3 5v14a9 3 0 0 0 18 0V5\"/> <path d=\"M3 12a9 3 0 0 0 18 0\"/>",
    "shield": "<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\"/>",
    "zap": "<path d=\"M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z\"/>",
  };

  lombik.icons = ICONS;

  function iconSvg(name) {
    var body = ICONS[name];
    if (!body) return null;
    var span = document.createElement('span');
    span.className = 'lk-icon';
    span.setAttribute('aria-hidden', 'true');
    span.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
      'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + body + '</svg>';
    return span;
  }
  lombik.icon = iconSvg;

  /* Give an element its icon (from the icon="" attribute) and wrap its text in .lk-label. */
  function decorate(el, opts) {
    if (el._lkDecorated) return;
    el._lkDecorated = true;
    var name = el.getAttribute('icon');
    var hasOwnIcon = el.querySelector(':scope > svg, :scope > img, :scope > .lk-icon');
    if (opts && opts.label) {
      var text = [];
      Array.prototype.slice.call(el.childNodes).forEach(function (node) {
        if (node.nodeType === 3 && node.textContent.trim()) text.push(node);
      });
      if (text.length) {
        var label = document.createElement('span');
        label.className = 'lk-label';
        text[0].parentNode.insertBefore(label, text[0]);
        text.forEach(function (node) { label.appendChild(node); });
        label.textContent = label.textContent.trim();
        if (!el.title && opts.title) el.title = label.textContent;
      }
    }
    if (name && !hasOwnIcon) {
      var svg = iconSvg(name);
      if (svg) el.insertBefore(svg, el.firstChild);
    } else if (!name && !hasOwnIcon && opts && opts.initial) {
      var label2 = el.querySelector('.lk-label');
      var letter = document.createElement('span');
      letter.className = 'lk-icon lk-initial';
      letter.setAttribute('aria-hidden', 'true');
      letter.textContent = label2 ? label2.textContent.trim().charAt(0).toUpperCase() : '•';
      el.insertBefore(letter, el.firstChild);
    }
  }

  function decorateIcons(root) {
    (root.querySelectorAll ? root.querySelectorAll('[icon]:not(menu-group)') : []).forEach(function (el) { decorate(el); });
    if (root.matches && root.matches('[icon]:not(menu-group)')) decorate(root);
  }

  /* ------------------------------------------------------- CSRF for HTMX */
  lombik.csrf = function () {
    var meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.content : '';
  };
  document.addEventListener('htmx:configRequest', function (e) {
    e.detail.headers['X-CSRFToken'] = lombik.csrf();
  });
  // Boosted navigation doesn't replace <head>; pick up a fresh token from full-page responses.
  document.addEventListener('htmx:afterRequest', function (e) {
    var xhr = e.detail.xhr;
    var match = xhr && typeof xhr.responseText === 'string' &&
      /<meta name="csrf-token" content="([^"]+)"/.exec(xhr.responseText.slice(0, 4000));
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (match && meta) meta.content = match[1];
  });

  /* ---------------------------------------------------------------- toasts */
  function toastHost() {
    var host = document.getElementById('toasts');
    if (!host) {
      host = document.createElement('div');
      host.id = 'toasts';
      host.className = 'lk-toasts';
      host.setAttribute('aria-live', 'polite');
      document.body.appendChild(host);
    }
    return host;
  }

  function armToast(el, ms) {
    if (el._lkArmed) return;
    el._lkArmed = true;
    var close = function () {
      if (el._lkClosing) return;
      el._lkClosing = true;
      el.classList.add('lk-out');
      setTimeout(function () { el.remove(); }, reducedMotion() ? 0 : 200);
    };
    el.addEventListener('click', close);
    var timer = setTimeout(close, ms || 5000);
    el.addEventListener('mouseenter', function () { clearTimeout(timer); });
    el.addEventListener('mouseleave', function () { timer = setTimeout(close, 2000); });
  }

  /* lombik.toast("Saved") or lombik.toast("Nope", "error") */
  lombik.toast = function (text, kind, ms) {
    var el = document.createElement('output');
    el.className = 'lk-toast';
    el.dataset.kind = kind || 'ok';
    el.textContent = text;
    toastHost().appendChild(el);
    armToast(el, ms);
    return el;
  };

  /* Server side: htmx(..., toast="Saved") sends HX-Trigger: {"toast": {...}} */
  document.addEventListener('toast', function (e) {
    var d = e.detail || {};
    if (d.text || d.value) lombik.toast(d.text || d.value, d.kind);
  });
  document.addEventListener('htmx:responseError', function (e) {
    var xhr = e.detail.xhr;
    if ((xhr.getResponseHeader('HX-Trigger') || '').indexOf('toast') !== -1) return;
    lombik.toast(xhr.status === 429 ? 'Too many requests. Slow down a little.' : 'Something went wrong (' + xhr.status + ').', 'error');
  });
  document.addEventListener('htmx:sendError', function () {
    lombik.toast('Network error. Check your connection.', 'error');
  });

  /* --------------------------------------------------------------- dialogs
     <button data-open="confirm">Open</button>
     <dialog id="confirm"> ... <button data-close>Close</button></dialog>
     <dialog data-autoopen> returned by HTMX opens itself. */
  document.addEventListener('click', function (e) {
    var opener = e.target.closest('[data-open]');
    if (opener) {
      var dialog = document.getElementById(opener.getAttribute('data-open'));
      if (dialog && dialog.showModal) { e.preventDefault(); dialog.showModal(); }
      return;
    }
    var closer = e.target.closest('[data-close]');
    if (closer && closer.closest('dialog')) { e.preventDefault(); closer.closest('dialog').close(); return; }
    if (e.target.tagName === 'DIALOG' && e.target.open) {
      var r = e.target.getBoundingClientRect();
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) e.target.close();
    }
  });

  /* ---------------------------------------------- init on load + HTMX swaps */
  function init(root) {
    decorateIcons(root);
    (root.querySelectorAll ? root.querySelectorAll('.lk-toast') : []).forEach(function (t) { armToast(t); });
    if (root.classList && root.classList.contains('lk-toast')) armToast(root);
    (root.querySelectorAll ? root.querySelectorAll('dialog[data-autoopen]') : []).forEach(function (d) {
      if (!d.open && d.showModal) d.showModal();
    });
    restoreFree(root);
  }
  document.addEventListener('htmx:load', function (e) { if (e.detail.elt !== document.body) init(e.detail.elt); });

  /* -------------------------------------------------------- active links */
  function markActive(root) {
    var here = location.pathname.replace(/\/+$/, '') || '/';
    var best = null, bestLength = -1;
    root.querySelectorAll('a[href]').forEach(function (a) {
      a.removeAttribute('aria-current');
      if (a.origin !== location.origin || a.closest('.lk-brand')) return;  // the logo is never "the current page"
      var path = a.pathname.replace(/\/+$/, '') || '/';
      var hit = path === here || (path !== '/' && here.indexOf(path + '/') === 0);
      if (hit && path.length > bestLength) { best = a; bestLength = path.length; }
    });
    root.querySelectorAll('menu-group.lk-has-active').forEach(function (g) { g.classList.remove('lk-has-active'); });
    if (best) {
      best.setAttribute('aria-current', 'page');
      var group = best.closest('menu-group');
      if (group) group.classList.add('lk-has-active');
    }
    return best;
  }
  function refreshMenus() {
    document.querySelectorAll('top-menu, side-menu').forEach(function (m) { if (m._lkReady) markActive(m); });
  }
  window.addEventListener('popstate', refreshMenus);
  document.addEventListener('htmx:pushedIntoHistory', refreshMenus);
  document.addEventListener('htmx:replacedInHistory', refreshMenus);

  /* scroll lock shared by drawers and sheets */
  var locks = 0;
  function lockScroll(on) {
    locks = Math.max(0, locks + (on ? 1 : -1));
    document.documentElement.classList.toggle('lk-scroll-locked', locks > 0);
  }

  /* ============================================================ <drop-down>
     <drop-down align="start|center|end" hover>
       <button>Options</button>          first child  = trigger
       <div> <a>..</a> <button>..</button> </div>   second child = panel
     </drop-down>
     Desktop: floats next to the trigger and flips/shifts to stay on screen.
     Phones: opens as a bottom sheet. Esc, outside click and item click close it. */
  var openDropdowns = new Set();

  class DropDown extends HTMLElement {
    connectedCallback() {
      if (this._lkReady) return;
      this._lkReady = true;
      var kids = Array.prototype.slice.call(this.children);
      this.trigger = kids[0];
      this.panel = kids[1];
      if (!this.trigger || !this.panel) return;
      var self = this;

      this.panel.classList.add('lk-panel');
      this.panel.id = this.panel.id || uid('lk-dropdown');
      if (!this.panel.hasAttribute('role')) this.panel.setAttribute('role', 'menu');
      if (hasPopover) this.panel.setAttribute('popover', 'manual');
      this.trigger.setAttribute('aria-haspopup', 'menu');
      this.trigger.setAttribute('aria-expanded', 'false');
      this.trigger.setAttribute('aria-controls', this.panel.id);
      decorate(this.trigger, { label: true });
      Array.prototype.slice.call(this.panel.querySelectorAll('a, button')).forEach(function (el) {
        decorate(el, { label: true });
      });

      this.trigger.addEventListener('click', function (e) { e.preventDefault(); e.stopPropagation(); self.toggle(); });
      this.trigger.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); self.open(); self.focusItem(e.key === 'ArrowDown' ? 0 : -1); }
      });
      this.panel.addEventListener('keydown', function (e) { self.onKey(e); });
      this.panel.addEventListener('click', function (e) {
        if (e.target.closest('a, button, [role="menuitem"]') && !e.target.closest('[data-keep-open]')) {
          setTimeout(function () { self.close(); }, 0);
        }
      });
      if (this.hasAttribute('hover')) {
        var timer;
        this.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') { clearTimeout(timer); self.open(); } });
        this.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') timer = setTimeout(function () { self.close(); }, 180); });
        this.panel.addEventListener('pointerenter', function () { clearTimeout(timer); });
        this.panel.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') timer = setTimeout(function () { self.close(); }, 180); });
      }
      this._onOutside = function (e) {
        if (self.trigger.contains(e.target)) return;
        var r = self.panel.getBoundingClientRect();
        var inside = self.panel.contains(e.target) && e.target !== self.panel ||
          (e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom);
        if (!inside) self.close();
      };
      this._onEsc = function (e) { if (e.key === 'Escape') { self.close(); self.trigger.focus(); } };
      this._onMove = function () {
        if (self._raf) return;
        self._raf = requestAnimationFrame(function () { self._raf = null; self.position(); });
      };
    }

    disconnectedCallback() { this.close(true); }

    get isOpen() { return this.classList.contains('lk-open'); }

    toggle() { this.isOpen ? this.close() : this.open(); }

    open() {
      if (this.isOpen || !this.panel) return;
      var self = this;
      openDropdowns.forEach(function (d) { if (d !== self && !d.contains(self)) d.close(); });
      openDropdowns.add(this);
      this.sheet = matches('(max-width: 640px)') && !this.hasAttribute('no-sheet');
      this.panel.classList.toggle('lk-sheet', this.sheet);
      this.panel.classList.remove('lk-closing');
      if (hasPopover) this.panel.showPopover();
      this.classList.add('lk-open');
      this.panel.classList.add('lk-shown');
      this.trigger.setAttribute('aria-expanded', 'true');
      if (this.sheet) lockScroll(true);
      else this.position();
      document.addEventListener('pointerdown', this._onOutside, true);
      document.addEventListener('keydown', this._onEsc);
      window.addEventListener('resize', this._onMove);
      window.addEventListener('scroll', this._onMove, true);
      emit(this, 'dropdown:open');
    }

    close(instant) {
      if (!this.isOpen) return;
      var panel = this.panel, self = this;
      openDropdowns.delete(this);
      this.classList.remove('lk-open');
      this.trigger.setAttribute('aria-expanded', 'false');
      if (this.sheet) lockScroll(false);
      document.removeEventListener('pointerdown', this._onOutside, true);
      document.removeEventListener('keydown', this._onEsc);
      window.removeEventListener('resize', this._onMove);
      window.removeEventListener('scroll', this._onMove, true);
      var hide = function () {
        if (self.isOpen) return;
        panel.classList.remove('lk-shown', 'lk-closing');
        if (hasPopover && panel.matches(':popover-open')) panel.hidePopover();
      };
      if (instant || reducedMotion()) hide();
      else { panel.classList.add('lk-closing'); setTimeout(hide, 140); }
      emit(this, 'dropdown:close');
    }

    position() {
      if (!this.isOpen || this.sheet) return;
      var panel = this.panel, margin = 8, gap = 6;
      var t = this.trigger.getBoundingClientRect();
      if (t.bottom < 0 || t.top > window.innerHeight) { this.close(true); return; }
      var vw = document.documentElement.clientWidth, vh = window.innerHeight;
      panel.style.maxHeight = '';
      var pw = panel.offsetWidth, ph = panel.offsetHeight;
      var below = vh - t.bottom - gap - margin, above = t.top - gap - margin;
      var up = ph > below && above > below;
      var top = up ? Math.max(margin, t.top - gap - ph) : t.bottom + gap;
      panel.style.maxHeight = Math.max(120, up ? above : below) + 'px';
      var align = this.getAttribute('align') || 'start';
      var left = align === 'end' ? t.right - pw : align === 'center' ? t.left + t.width / 2 - pw / 2 : t.left;
      left = clamp(left, margin, Math.max(margin, vw - pw - margin));
      panel.style.left = Math.round(left) + 'px';
      panel.style.top = Math.round(top) + 'px';
      panel.dataset.side = up ? 'top' : 'bottom';
      panel.style.transformOrigin = (align === 'end' ? 'right' : align === 'center' ? 'center' : 'left') + (up ? ' bottom' : ' top');
    }

    items() {
      return Array.prototype.slice.call(this.panel.querySelectorAll('a[href], button:not([disabled]), [role="menuitem"], input, select'))
        .filter(function (el) { return el.offsetParent !== null || el.getClientRects().length; });
    }

    focusItem(index) {
      var items = this.items();
      if (!items.length) return;
      var self = this;
      requestAnimationFrame(function () { items[(index + items.length) % items.length].focus(); self.position(); });
    }

    onKey(e) {
      var items = this.items(), i = items.indexOf(document.activeElement);
      if (e.key === 'ArrowDown') { e.preventDefault(); this.focusItem(i + 1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); this.focusItem(i - 1); }
      else if (e.key === 'Home') { e.preventDefault(); this.focusItem(0); }
      else if (e.key === 'End') { e.preventDefault(); this.focusItem(-1); }
      else if (e.key === 'Tab') this.close();
    }
  }

  /* =========================================================== <menu-group>
     <menu-group label="Settings" icon="settings" open> <a ...>...</a> </menu-group>
     Accordion in <side-menu> and on phones, flyout in a desktop <top-menu>. */
  class MenuGroup extends HTMLElement {
    connectedCallback() {
      if (this._lkReady) return;
      this._lkReady = true;
      var self = this;
      var toggle = document.createElement('button');
      toggle.type = 'button';
      toggle.className = 'lk-group-toggle';
      if (this.getAttribute('icon')) toggle.setAttribute('icon', this.getAttribute('icon'));
      toggle.textContent = this.getAttribute('label') || 'Menu';
      var panel = document.createElement('div');
      panel.className = 'lk-group-panel';
      panel.id = uid('lk-group');
      var inner = document.createElement('div');
      inner.className = 'lk-group-inner';
      while (this.firstChild) inner.appendChild(this.firstChild);
      panel.appendChild(inner);
      this.appendChild(toggle);
      this.appendChild(panel);
      decorate(toggle, { label: true, title: true, initial: !!this.closest('side-menu') });
      var chevron = iconSvg('chevron-down');
      chevron.classList.add('lk-chevron');
      toggle.appendChild(chevron);
      toggle.setAttribute('aria-controls', panel.id);
      this.toggleEl = toggle;
      this.sync();
      toggle.addEventListener('click', function (e) {
        e.preventDefault();
        e.stopPropagation();
        self.setOpen(!self.hasAttribute('open'));
      });
    }

    static get observedAttributes() { return ['open']; }
    attributeChangedCallback() { this.sync(); }

    sync() {
      if (this.toggleEl) this.toggleEl.setAttribute('aria-expanded', this.hasAttribute('open') ? 'true' : 'false');
    }

    setOpen(open) {
      var menu = this.closest('top-menu');
      if (open && menu && !menu.classList.contains('lk-mobile')) {
        menu.querySelectorAll('menu-group[open]').forEach(function (g) { g.removeAttribute('open'); });
      }
      this.toggleAttribute('open', open);
      if (open && menu && !menu.classList.contains('lk-mobile')) {
        var panel = this.querySelector('.lk-group-panel');
        panel.classList.remove('lk-flip');
        if (panel.getBoundingClientRect().right > document.documentElement.clientWidth - 8) panel.classList.add('lk-flip');
      }
    }
  }

  /* ============================================================= <top-menu>
     <top-menu brand="Acme" href="/" logo="/static/logo.svg" breakpoint="768" autohide>
       <a href="/" icon="home">Home</a>
       <menu-group label="More"> ... </menu-group>
       <a href="/login" end>Log in</a>            (end = pushed to the right)
     </top-menu>
     Turns into a hamburger panel on small screens, or when the links don't fit. */
  function buildBrand(host) {
    var custom = host.querySelector(':scope > [brand]');
    if (custom) { custom.classList.add('lk-brand'); return custom; }
    if (!host.getAttribute('brand') && !host.getAttribute('logo')) return null;
    var a = document.createElement('a');
    a.className = 'lk-brand';
    a.href = host.getAttribute('href') || '/';
    if (host.getAttribute('logo')) {
      var img = document.createElement('img');
      img.src = host.getAttribute('logo');
      img.alt = '';
      a.appendChild(img);
    } else if (host.getAttribute('brand') || host.getAttribute('mark')) {
      // No logo: a soft rounded square with the initial (mark="DP" to choose the letters).
      var mark = document.createElement('span');
      mark.className = 'lk-mark';
      mark.setAttribute('aria-hidden', 'true');
      mark.textContent = (host.getAttribute('mark') || host.getAttribute('brand').trim().charAt(0)).toUpperCase().slice(0, 2);
      a.appendChild(mark);
    }
    if (host.getAttribute('brand')) {
      var span = document.createElement('span');
      span.className = 'lk-label';
      span.textContent = host.getAttribute('brand');
      a.appendChild(span);
    }
    return a;
  }

  function burgerButton(label) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'lk-burger';
    b.setAttribute('aria-label', label || 'Menu');
    b.setAttribute('aria-expanded', 'false');
    b.appendChild(iconSvg('menu'));
    var x = iconSvg('close');
    x.classList.add('lk-burger-close');
    b.appendChild(x);
    return b;
  }

  function decorateMenuItems(root, opts) {
    Array.prototype.slice.call(root.querySelectorAll('a, button')).forEach(function (el) {
      if (el.closest('drop-down') && !el.matches('drop-down > :first-child')) return;
      if (el.classList.contains('lk-burger') || el.classList.contains('lk-side-collapse')) return;
      var o = opts;
      if (opts.initial && el.closest('.lk-group-inner, drop-down')) o = { label: opts.label, title: opts.title };
      decorate(el, o);
    });
  }

  class TopMenu extends HTMLElement {
    connectedCallback() {
      if (this._lkReady) return;
      this._lkReady = true;
      var self = this;
      var children = Array.prototype.slice.call(this.children);
      var brand = buildBrand(this);

      var bar = document.createElement('div');
      bar.className = 'lk-top-bar';
      var panel = document.createElement('div');
      panel.className = 'lk-top-panel';
      panel.id = uid('lk-top');
      var links = document.createElement('nav');
      links.className = 'lk-top-links';
      links.setAttribute('aria-label', 'Main');
      var end = document.createElement('div');
      end.className = 'lk-top-end';
      children.forEach(function (el) {
        if (el === brand) return;
        (el.hasAttribute('end') ? end : links).appendChild(el);
      });
      panel.appendChild(links);
      panel.appendChild(end);
      var burger = burgerButton();
      burger.setAttribute('aria-controls', panel.id);
      if (brand) bar.appendChild(brand);
      bar.appendChild(panel);
      bar.appendChild(burger);
      this.appendChild(bar);
      this.panel = panel;
      this.links = links;
      this.burger = burger;
      decorateMenuItems(panel, { label: true });

      burger.addEventListener('click', function () { self.setOpen(!self.classList.contains('lk-open')); });
      panel.addEventListener('click', function (e) {
        var a = e.target.closest('a[href]');
        if (a && self.classList.contains('lk-open')) self.setOpen(false);
        if (a && !self.classList.contains('lk-mobile')) {
          self.querySelectorAll('menu-group[open]').forEach(function (g) { g.removeAttribute('open'); });
        }
      });
      this.addEventListener('pointerover', function (e) {
        if (e.pointerType !== 'mouse' || self.classList.contains('lk-mobile')) return;
        var g = e.target.closest('menu-group');
        if (g && self.contains(g) && !g.hasAttribute('open') && self.querySelector('menu-group[open]')) g.setOpen(true);
      });
      this._outside = function (e) {
        if (!self.contains(e.target)) {
          self.querySelectorAll('menu-group[open]').forEach(function (g) { if (!self.classList.contains('lk-mobile')) g.removeAttribute('open'); });
          if (self.classList.contains('lk-open')) self.setOpen(false);
        }
      };
      this._esc = function (e) {
        if (e.key !== 'Escape') return;
        if (self.classList.contains('lk-open')) { self.setOpen(false); self.burger.focus(); }
        self.querySelectorAll('menu-group[open]').forEach(function (g) { if (!self.classList.contains('lk-mobile')) g.removeAttribute('open'); });
      };
      document.addEventListener('pointerdown', this._outside);
      document.addEventListener('keydown', this._esc);

      var bp = parseInt(this.getAttribute('breakpoint') || '768', 10);
      this.mq = window.matchMedia('(max-width: ' + (bp - 0.02) + 'px)');
      this._layout = function () { self.layout(); };
      this.mq.addEventListener('change', this._layout);
      if (window.ResizeObserver) {
        this.ro = new ResizeObserver(function () { self.layout(); });
        this.ro.observe(this);
      }
      this.layout();
      markActive(this);

      if (this.hasAttribute('autohide')) {
        var lastY = window.scrollY;
        this._scroll = function () {
          var y = window.scrollY;
          var hide = y > lastY && y > self.offsetHeight && !self.classList.contains('lk-open');
          self.classList.toggle('lk-hidden', hide);
          lastY = y;
        };
        window.addEventListener('scroll', this._scroll, { passive: true });
      }
    }

    disconnectedCallback() {
      document.removeEventListener('pointerdown', this._outside);
      document.removeEventListener('keydown', this._esc);
      if (this.mq) this.mq.removeEventListener('change', this._layout);
      if (this.ro) this.ro.disconnect();
      if (this._scroll) window.removeEventListener('scroll', this._scroll);
      if (this.classList.contains('lk-open')) lockScroll(false);
    }

    layout() {
      if (this._measuring) return;
      this._measuring = true;
      var wasMobile = this.classList.contains('lk-mobile');
      var mobile = this.mq.matches;
      if (!mobile) {
        this.querySelectorAll('menu-group[open]').forEach(function (g) { g.removeAttribute('open'); });
        // Measure the desktop layout: switch to the hamburger if the links don't fit.
        this.classList.remove('lk-mobile');
        mobile = this.panel.scrollWidth > this.panel.clientWidth + 1 ||
          this.links.scrollWidth > this.links.clientWidth + 1;
      }
      this.classList.toggle('lk-mobile', mobile);
      if (wasMobile && !mobile) this.setOpen(false);
      document.documentElement.style.setProperty('--lk-top-current', this.offsetHeight + 'px');
      var self = this;
      requestAnimationFrame(function () { self._measuring = false; });
    }

    setOpen(open) {
      var was = this.classList.contains('lk-open');
      if (was === open) return;
      this.classList.toggle('lk-open', open);
      this.burger.setAttribute('aria-expanded', open ? 'true' : 'false');
      lockScroll(open);
      if (open) {
        var active = this.querySelector('a[aria-current="page"]');
        var group = active && active.closest('menu-group');
        if (group) group.setAttribute('open', '');
      }
    }
  }

  /* ============================================================ <side-menu>
     <side-menu brand="Acme" href="/" logo="/static/logo.svg" breakpoint="900">
       <a href="/" icon="home">Dashboard</a>
       <menu-group label="Projects" icon="folder"> ... </menu-group>
       <a href="/settings" icon="settings" end>Settings</a>   (end = pinned to the bottom)
     </side-menu>
     Desktop: fixed sidebar that collapses to an icon rail (remembered).
     Phones: top bar with a hamburger that opens a swipeable drawer. */
  class SideMenu extends HTMLElement {
    connectedCallback() {
      if (this._lkReady) return;
      this._lkReady = true;
      var self = this;
      var root = document.documentElement;
      var children = Array.prototype.slice.call(this.children);
      var brand = buildBrand(this);
      var mobileBrand = brand ? brand.cloneNode(true) : null;

      var panel = document.createElement('aside');
      panel.className = 'lk-side-panel';
      panel.id = uid('lk-side');
      var head = document.createElement('div');
      head.className = 'lk-side-head';
      if (brand) head.appendChild(brand);
      var collapse = document.createElement('button');
      collapse.type = 'button';
      collapse.className = 'lk-side-collapse';
      collapse.setAttribute('aria-label', 'Collapse sidebar');
      collapse.appendChild(iconSvg('panel'));
      head.appendChild(collapse);

      var links = document.createElement('nav');
      links.className = 'lk-side-links';
      links.setAttribute('aria-label', 'Main');
      var end = document.createElement('div');
      end.className = 'lk-side-end';
      children.forEach(function (el) {
        if (el === brand) return;
        (el.hasAttribute('end') ? end : links).appendChild(el);
      });
      panel.appendChild(head);
      panel.appendChild(links);
      panel.appendChild(end);

      var bar = document.createElement('div');
      bar.className = 'lk-side-bar';
      var burger = burgerButton('Open menu');
      burger.setAttribute('aria-controls', panel.id);
      bar.appendChild(burger);
      if (mobileBrand) bar.appendChild(mobileBrand);

      var backdrop = document.createElement('div');
      backdrop.className = 'lk-side-backdrop';

      this.appendChild(bar);
      this.appendChild(backdrop);
      this.appendChild(panel);
      this.panel = panel;
      this.burger = burger;
      decorateMenuItems(links, { label: true, title: true, initial: true });
      decorateMenuItems(end, { label: true, title: true, initial: true });

      root.classList.add('lk-has-side');
      var key = 'lk-side-collapsed';
      try { this.toggleAttribute('collapsed', this.hasAttribute('collapsed') || localStorage.getItem(key) === '1'); } catch (e) { /* private mode */ }
      root.classList.toggle('lk-side-collapsed', this.hasAttribute('collapsed'));

      collapse.addEventListener('click', function () {
        if (self.classList.contains('lk-mobile')) { self.setOpen(false); return; }
        var collapsed = !self.hasAttribute('collapsed');
        self.toggleAttribute('collapsed', collapsed);
        root.classList.toggle('lk-side-collapsed', collapsed);
        collapse.setAttribute('aria-label', collapsed ? 'Expand sidebar' : 'Collapse sidebar');
        try { localStorage.setItem(key, collapsed ? '1' : '0'); } catch (e) { /* ignore */ }
      });
      burger.addEventListener('click', function () { self.setOpen(true); });
      backdrop.addEventListener('click', function () { self.setOpen(false); });
      panel.addEventListener('click', function (e) {
        if (e.target.closest('a[href]') && self.classList.contains('lk-open')) self.setOpen(false);
      });
      this._esc = function (e) { if (e.key === 'Escape' && self.classList.contains('lk-open')) { self.setOpen(false); self.burger.focus(); } };
      document.addEventListener('keydown', this._esc);

      // Swipe the drawer closed.
      var startX = null, dx = 0;
      panel.addEventListener('pointerdown', function (e) {
        if (!self.classList.contains('lk-open') || e.pointerType === 'mouse') return;
        startX = e.clientX; dx = 0;
      });
      panel.addEventListener('pointermove', function (e) {
        if (startX === null) return;
        dx = Math.min(0, e.clientX - startX);
        if (dx < -10) { panel.style.transition = 'none'; panel.style.transform = 'translateX(' + dx + 'px)'; }
      });
      var endSwipe = function () {
        if (startX === null) return;
        panel.style.transition = '';
        panel.style.transform = '';
        if (dx < -60) self.setOpen(false);
        startX = null;
      };
      panel.addEventListener('pointerup', endSwipe);
      panel.addEventListener('pointercancel', endSwipe);

      var bp = parseInt(this.getAttribute('breakpoint') || '900', 10);
      this.mq = window.matchMedia('(max-width: ' + (bp - 0.02) + 'px)');
      this._layout = function () {
        var mobile = self.mq.matches;
        self.classList.toggle('lk-mobile', mobile);
        root.classList.toggle('lk-side-mobile', mobile);
        if (!mobile) self.setOpen(false);
      };
      this.mq.addEventListener('change', this._layout);
      this._layout();

      var active = markActive(this);
      var group = active && active.closest('menu-group');
      if (group) group.setAttribute('open', '');
    }

    disconnectedCallback() {
      document.removeEventListener('keydown', this._esc);
      if (this.mq) this.mq.removeEventListener('change', this._layout);
      if (this.classList.contains('lk-open')) lockScroll(false);
      var root = document.documentElement;
      if (!document.querySelector('side-menu')) root.classList.remove('lk-has-side', 'lk-side-mobile', 'lk-side-collapsed');
    }

    setOpen(open) {
      if (this.classList.contains('lk-open') === open) return;
      this.classList.toggle('lk-open', open);
      this.burger.setAttribute('aria-expanded', open ? 'true' : 'false');
      lockScroll(open);
      if (open) {
        var first = this.panel.querySelector('a[aria-current="page"], a[href], button');
        if (first) first.focus({ preventScroll: true });
      }
    }
  }

  customElements.define('drop-down', DropDown);
  customElements.define('menu-group', MenuGroup);
  customElements.define('top-menu', TopMenu);
  customElements.define('side-menu', SideMenu);
  onReady(function () { init(document.body); });  // after the elements above are defined

  /* =========================================================== drag & drop
     Sortable lists (any element works as a list, its children are the items):

       <ul sortable>                        reorder
       <ul sortable="board">                same name = items can move between lists
       <ul sortable sortable-handle=".grip">  only start dragging from the handle
       <div sortable sortable-mode="swap">  swap with the target (grids, kanban slots)
       <li data-no-drag>                    this child stays put

     Free-floating elements:

       <div draggable-free save-as="note-1">   position remembered in localStorage

     When the order changes the list fires a bubbling `sorted` event, so HTMX can
     save it with no JavaScript at all:

       <form hx-post="/tasks/reorder" hx-trigger="sorted">
         <ul sortable>
           <li><input type="hidden" name="id" value="{{ task.id }}"> {{ task.title }}</li>
         </ul>
       </form>

     Events: drag:start, drag:end {item, from, to, oldIndex, newIndex, order}, sorted.
     Touch: press and hold to pick up (so normal scrolling still works).
     Keyboard: focus an item, Space to lift, arrows to move, Space to drop, Esc to cancel. */
  var FLIP_MS = 200;
  var pending = null;
  var drag = null;

  function isList(el) { return el && el.nodeType === 1 && el.hasAttribute('sortable'); }
  function itemsOf(list) {
    return Array.prototype.filter.call(list.children, function (c) {
      return !c.classList.contains('lk-drag-placeholder') && c.tagName !== 'TEMPLATE' && c.tagName !== 'SCRIPT';
    });
  }
  function itemId(el) {
    if (el.dataset.id) return el.dataset.id;
    if (el.id) return el.id;
    var input = el.querySelector('input[type="hidden"][name="id"]');
    return input ? input.value : null;
  }
  function orderOf(list) { return itemsOf(list).map(itemId).filter(function (v) { return v !== null; }); }
  function compatible(a, b) {
    if (a === b) return true;
    var name = a.getAttribute('sortable');
    return !!name && name === b.getAttribute('sortable');
  }
  function axisOf(list) {
    var cs = getComputedStyle(list);
    if (cs.display.indexOf('grid') !== -1) {
      return cs.gridTemplateColumns.split(' ').filter(Boolean).length > 1 ? 'grid' : 'y';
    }
    if (cs.display.indexOf('flex') !== -1) {
      if (cs.flexWrap !== 'nowrap' && cs.flexDirection.indexOf('row') === 0) return 'grid';
      return cs.flexDirection.indexOf('row') === 0 ? 'x' : 'y';
    }
    return 'y';
  }

  /* Animate siblings to their new place after a DOM change (FLIP). */
  function flip(nodes, change) {
    var before = new Map();
    nodes.forEach(function (n) { before.set(n, n.getBoundingClientRect()); });
    change();
    if (reducedMotion()) return;
    var moved = [];
    nodes.forEach(function (n) {
      if (!n.isConnected) return;
      var a = before.get(n), b = n.getBoundingClientRect();
      var dx = a.left - b.left, dy = a.top - b.top;
      if (!dx && !dy) return;
      n.style.transition = 'none';
      n.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
      moved.push(n);
    });
    if (!moved.length) return;
    document.body.offsetWidth; // apply the start positions before animating
    moved.forEach(function (n) {
      n._lkFlipping = true;
      n.style.transition = 'transform ' + FLIP_MS + 'ms cubic-bezier(.2,.9,.3,1)';
      n.style.transform = '';
      clearTimeout(n._lkFlipTimer);
      n._lkFlipTimer = setTimeout(function () { n.style.transition = ''; n._lkFlipping = false; }, FLIP_MS + 30);
    });
  }

  /* Where an element sits in the layout, ignoring an in-flight FLIP transform. */
  function layoutRect(el) {
    var r = el.getBoundingClientRect();
    var t = getComputedStyle(el).transform;
    if (!t || t === 'none' || !window.DOMMatrixReadOnly) return r;
    var m = new DOMMatrixReadOnly(t);
    return { left: r.left - m.m41, right: r.right - m.m41, top: r.top - m.m42, bottom: r.bottom - m.m42,
      width: r.width, height: r.height };
  }

  function findItem(target) {
    var el = target;
    while (el && el.parentElement && !isList(el.parentElement)) el = el.parentElement;
    return el && el.parentElement && isList(el.parentElement) ? el : null;
  }

  document.addEventListener('pointerdown', function (e) {
    if (drag || pending || e.button !== 0 || e.isPrimary === false) return;
    var free = e.target.closest('[draggable-free]');
    var item = free ? null : findItem(e.target);
    var el = free || item;
    if (!el || el.hasAttribute('data-no-drag')) return;
    var list = item ? item.parentElement : null;
    var handle = free ? free.getAttribute('drag-handle') : list.getAttribute('sortable-handle');
    if (handle && !e.target.closest(handle)) return;
    if (!handle && e.target.closest('input, textarea, select, button, a[href], label, [contenteditable], [data-no-drag]')) return;
    if (list && list.closest('[sortable-disabled]')) return;

    pending = { el: el, list: list, free: !!free, x: e.clientX, y: e.clientY, pointerId: e.pointerId,
      touch: e.pointerType !== 'mouse', lastX: e.clientX, lastY: e.clientY };
    if (pending.touch) {
      pending.timer = setTimeout(function () {
        if (!pending) return;
        if (navigator.vibrate) navigator.vibrate(8);
        begin(pending);
      }, 220);
    }
    document.addEventListener('pointermove', onPointerMove, { passive: false });
    document.addEventListener('pointerup', onPointerUp);
    document.addEventListener('pointercancel', onPointerCancel);
  });

  // Once a touch drag starts, stop the page from scrolling under the finger.
  document.addEventListener('touchmove', function (e) { if (drag && !drag.keyboard) e.preventDefault(); }, { passive: false });
  document.addEventListener('contextmenu', function (e) { if (pending || drag) e.preventDefault(); });
  document.addEventListener('selectstart', function (e) { if (pending || drag) e.preventDefault(); });
  document.addEventListener('dragstart', function (e) {
    if (e.target.closest && e.target.closest('[sortable] > *, [draggable-free]')) e.preventDefault();
  });

  function onPointerMove(e) {
    if (pending && !drag) {
      var dist = Math.hypot(e.clientX - pending.x, e.clientY - pending.y);
      pending.lastX = e.clientX;
      pending.lastY = e.clientY;
      if (pending.touch) {
        if (dist > 8) cancelPending(); // the finger is scrolling, not dragging
        return;
      }
      if (dist < 5) return;
      begin(pending);
    }
    if (!drag) return;
    e.preventDefault();
    drag.x = e.clientX;
    drag.y = e.clientY;
    drag.moved = true;
  }

  function onPointerUp() {
    if (drag && !drag.keyboard) drop(false);
    cancelPending();
  }
  function onPointerCancel() {
    if (drag && !drag.keyboard) drop(true);
    cancelPending();
  }
  function cancelPending() {
    if (pending && pending.timer) clearTimeout(pending.timer);
    pending = null;
    if (!drag) detachPointer();
  }
  function detachPointer() {
    document.removeEventListener('pointermove', onPointerMove);
    document.removeEventListener('pointerup', onPointerUp);
    document.removeEventListener('pointercancel', onPointerCancel);
  }

  function begin(p) {
    var el = p.el;
    var rect = el.getBoundingClientRect();
    var x = p.lastX, y = p.lastY;
    drag = {
      el: el, free: p.free, list: p.list, originList: p.list, originNext: el.nextSibling,
      originIndex: p.list ? itemsOf(p.list).indexOf(el) : -1,
      rect: rect, startX: p.x, startY: p.y, x: x, y: y, prevX: x,
      tilt: 0, scale: 1, velocity: 0, moved: false, cells: null
    };
    pending = null;
    document.documentElement.classList.add('lk-dragging-active');

    if (p.free) {
      drag.baseX = el._lkX || 0;
      drag.baseY = el._lkY || 0;
      el.classList.add('lk-dragging');
    } else {
      // Freeze table cell widths so a lifted <tr> keeps its shape.
      if (el.tagName === 'TR') {
        drag.cells = Array.prototype.map.call(el.children, function (cell) {
          var w = cell.getBoundingClientRect().width;
          var old = cell.style.width;
          cell.style.width = w + 'px';
          return [cell, old];
        });
      }
      var ph = document.createElement(el.tagName === 'TR' ? 'tr' : el.tagName === 'LI' ? 'li' : 'div');
      ph.className = 'lk-drag-placeholder';
      ph.setAttribute('aria-hidden', 'true');
      if (el.tagName === 'TR') {
        var td = document.createElement('td');
        td.colSpan = el.children.length || 1;
        ph.appendChild(td);
      }
      ph.style.height = rect.height + 'px';
      if (axisOf(p.list) !== 'y') ph.style.width = rect.width + 'px';
      p.list.insertBefore(ph, el);
      drag.placeholder = ph;

      el.classList.add('lk-dragging');
      Object.assign(el.style, {
        position: 'fixed', left: rect.left + 'px', top: rect.top + 'px',
        width: rect.width + 'px', height: rect.height + 'px', margin: '0',
        zIndex: '2147483000', pointerEvents: 'none', boxSizing: 'border-box', transition: 'none'
      });
      // Correct for transformed ancestors that move the fixed-position origin.
      var now = el.getBoundingClientRect();
      drag.fixX = rect.left - now.left;
      drag.fixY = rect.top - now.top;
    }
    emit(el, 'drag:start', { item: el, from: drag.list });
    drag.raf = requestAnimationFrame(frame);
  }

  function frame() {
    if (!drag || drag.dropping) return;
    var d = drag;
    var dx = d.x - d.startX, dy = d.y - d.startY;
    // Tilt follows horizontal speed and settles back when the pointer rests.
    var speed = d.x - d.prevX;
    d.prevX = d.x;
    d.velocity = d.velocity * 0.75 + speed * 0.25;
    var calm = reducedMotion();
    var targetTilt = calm ? 0 : clamp(d.velocity * 0.9, -12, 12);
    d.tilt += (targetTilt - d.tilt) * 0.18;
    d.scale += ((calm ? 1.01 : 1.045) - d.scale) * 0.22;
    applyTransform(d, dx, dy);
    if (!d.free) {
      if (d.moved) updateTarget();
      autoScroll();
    }
    d.raf = requestAnimationFrame(frame);
  }

  function applyTransform(d, dx, dy) {
    var el = d.el;
    var tx = d.free ? d.baseX + dx : dx + (d.fixX || 0);
    var ty = d.free ? d.baseY + dy : dy + (d.fixY || 0);
    el.style.transform = 'translate3d(' + tx + 'px,' + ty + 'px,0) rotate(' + d.tilt.toFixed(2) + 'deg) scale(' + d.scale.toFixed(3) + ')';
    el.style.setProperty('--lk-tilt', d.tilt.toFixed(2));
  }

  function updateTarget() {
    var d = drag;
    var under = document.elementFromPoint(d.x, d.y);
    if (!under) return;
    var list = under.closest('[sortable]');
    while (list && !compatible(d.originList, list)) list = list.parentElement && list.parentElement.closest('[sortable]');
    if (!list || list.closest('[sortable-disabled]')) return;
    var ph = d.placeholder;
    var siblings = itemsOf(list).filter(function (c) { return c !== d.el; });
    var lists = [list];
    if (ph.parentElement !== list) lists.push(ph.parentElement);
    var animated = [];
    lists.forEach(function (l) { itemsOf(l).forEach(function (c) { if (c !== d.el) animated.push(c); }); });

    if (list.getAttribute('sortable-mode') === 'swap') {
      var target = siblings.filter(function (c) { return c.contains(under) || c === under; })[0];
      if (!target || target.hasAttribute('data-no-drag') || target._lkFlipping) return;
      flip(animated, function () {
        var next = target.nextSibling === ph ? target : target.nextSibling;
        var parent = target.parentElement;
        ph.parentElement.insertBefore(target, ph);
        parent.insertBefore(ph, next);
      });
      return;
    }

    var axis = axisOf(list);
    var ref = null;
    for (var i = 0; i < siblings.length; i++) {
      var c = siblings[i];
      var r = layoutRect(c);
      var before = axis === 'x' ? d.x < r.left + r.width / 2
        : axis === 'y' ? d.y < r.top + r.height / 2
        : d.y < r.top || (d.y <= r.bottom && d.x < r.left + r.width / 2);
      if (before) { ref = c; break; }
    }
    if (ref === null) {
      // Keep fixed children (e.g. an "add" button) at the end of the list.
      var tail = siblings.filter(function (c) { return c.hasAttribute('data-no-drag'); });
      var last = tail[tail.length - 1];
      if (last && last === siblings[siblings.length - 1]) ref = tail[0];
    }
    if (ref && ref.hasAttribute('data-no-drag') && ref.previousElementSibling && ref.previousElementSibling.hasAttribute('data-no-drag')) return;
    if (ph.parentElement === list && (ph.nextElementSibling === ref || (ref === null && ph === list.lastElementChild))) return;
    if (ref && ref === ph.nextElementSibling) return;
    flip(animated, function () { list.insertBefore(ph, ref); });
  }

  function scrollParent(el) {
    for (var node = el; node && node !== document.body; node = node.parentElement) {
      var cs = getComputedStyle(node);
      if (/(auto|scroll)/.test(cs.overflowY + cs.overflowX) &&
        (node.scrollHeight > node.clientHeight || node.scrollWidth > node.clientWidth)) return node;
    }
    return null;
  }

  function autoScroll() {
    var d = drag, edge = 48, max = 18;
    var box = d.placeholder && scrollParent(d.placeholder.parentElement);
    var speed = function (pos, lo, hi) {
      if (pos < lo + edge) return -max * (1 - (pos - lo) / edge);
      if (pos > hi - edge) return max * (1 - (hi - pos) / edge);
      return 0;
    };
    if (box) {
      var r = box.getBoundingClientRect();
      box.scrollTop += speed(d.y, r.top, r.bottom);
      box.scrollLeft += speed(d.x, r.left, r.right);
    }
    var vy = speed(d.y, 0, window.innerHeight);
    if (vy) window.scrollBy(0, vy);
  }

  function drop(cancel) {
    var d = drag;
    if (!d || d.dropping) return;
    d.dropping = true;
    cancelAnimationFrame(d.raf);
    detachPointer();
    var el = d.el;
    var settle = reducedMotion() ? 0 : 220;

    // Swallow the click that follows a drag so links/handlers inside don't fire.
    if (d.moved) {
      var swallow = function (ev) { ev.stopPropagation(); ev.preventDefault(); };
      window.addEventListener('click', swallow, true);
      setTimeout(function () { window.removeEventListener('click', swallow, true); }, 0);
    }

    if (d.free) {
      var fx = d.baseX + (cancel ? 0 : d.x - d.startX);
      var fy = d.baseY + (cancel ? 0 : d.y - d.startY);
      el.style.transition = 'transform ' + settle + 'ms cubic-bezier(.2,.9,.3,1.25)';
      el.style.transform = 'translate3d(' + fx + 'px,' + fy + 'px,0)';
      el.classList.remove('lk-dragging');
      el.classList.add('lk-dropping');
      el._lkX = fx;
      el._lkY = fy;
      setTimeout(function () {
        el.style.transition = '';
        el.classList.remove('lk-dropping');
        el.style.removeProperty('--lk-tilt');
        saveFree(el, fx, fy);
        finish(d, false);
      }, settle);
      return;
    }

    var ph = d.placeholder;
    if (cancel) {
      if (d.originNext && d.originNext.parentNode === d.originList) d.originList.insertBefore(ph, d.originNext);
      else d.originList.appendChild(ph);
    }
    var target = ph.getBoundingClientRect();
    el.classList.remove('lk-dragging');
    el.classList.add('lk-dropping');
    el.style.transition = 'transform ' + settle + 'ms cubic-bezier(.2,.9,.3,1.2), box-shadow ' + settle + 'ms ease';
    el.style.transform = 'translate3d(' + (target.left - d.rect.left + (d.fixX || 0)) + 'px,' +
      (target.top - d.rect.top + (d.fixY || 0)) + 'px,0) rotate(0deg) scale(1)';
    setTimeout(function () {
      ['position', 'left', 'top', 'width', 'height', 'margin', 'zIndex', 'pointerEvents', 'boxSizing', 'transition', 'transform']
        .forEach(function (prop) { el.style[prop] = ''; });
      el.style.removeProperty('--lk-tilt');
      if (d.cells) d.cells.forEach(function (pair) { pair[0].style.width = pair[1]; });
      ph.parentElement.insertBefore(el, ph);
      ph.remove();
      el.classList.remove('lk-dropping');
      finish(d, !cancel);
    }, settle);
  }

  function finish(d, report) {
    var el = d.el;
    drag = null;
    document.documentElement.classList.remove('lk-dragging-active');
    var to = el.parentElement;
    var detail = { item: el, from: d.originList, to: d.free ? null : to,
      oldIndex: d.originIndex, newIndex: d.free ? -1 : itemsOf(to).indexOf(el),
      order: d.free ? [] : orderOf(to), x: el._lkX, y: el._lkY };
    if (d.free) {
      var xIn = el.querySelector('input[name="x"]'), yIn = el.querySelector('input[name="y"]');
      if (xIn) xIn.value = Math.round(el._lkX);
      if (yIn) yIn.value = Math.round(el._lkY);
    }
    emit(el, 'drag:end', detail);
    if (!report || d.free) return;
    if (to !== d.originList || detail.newIndex !== d.originIndex) {
      emit(to, 'sorted', detail);
      if (to !== d.originList) {
        emit(d.originList, 'sorted', Object.assign({}, detail, { order: orderOf(d.originList), removed: true }));
      }
    }
  }

  /* Keyboard dragging for sortable items. */
  document.addEventListener('keydown', function (e) {
    var item = e.target;
    if (!item.parentElement || !isList(item.parentElement)) return;
    var list = item.parentElement;
    var lifted = item.classList.contains('lk-grabbed');
    if (e.key === ' ' || (e.key === 'Enter' && lifted)) {
      e.preventDefault();
      if (!lifted) {
        item.classList.add('lk-grabbed');
        item.setAttribute('aria-grabbed', 'true');
        item._lkOrigin = { list: list, index: itemsOf(list).indexOf(item), next: item.nextSibling };
      } else {
        item.classList.remove('lk-grabbed');
        item.removeAttribute('aria-grabbed');
        var o = item._lkOrigin, idx = itemsOf(list).indexOf(item);
        var detail = { item: item, from: o.list, to: list, oldIndex: o.index, newIndex: idx, order: orderOf(list) };
        emit(item, 'drag:end', detail);
        if (idx !== o.index) emit(list, 'sorted', detail);
      }
      return;
    }
    if (!lifted) return;
    var siblings = itemsOf(list);
    var i = siblings.indexOf(item);
    if (e.key === 'Escape') {
      e.preventDefault();
      var origin = item._lkOrigin;
      flip(siblings, function () { origin.list.insertBefore(item, origin.next); });
      item.classList.remove('lk-grabbed');
      item.removeAttribute('aria-grabbed');
      item.focus();
      return;
    }
    var back = e.key === 'ArrowUp' || e.key === 'ArrowLeft';
    var fwd = e.key === 'ArrowDown' || e.key === 'ArrowRight';
    if (!back && !fwd) return;
    e.preventDefault();
    var other = siblings[back ? i - 1 : i + 1];
    if (!other || other.hasAttribute('data-no-drag')) return;
    flip(siblings, function () { list.insertBefore(item, back ? other : other.nextSibling); });
    item.focus();
  });

  /* Free elements: remember where they were dropped. */
  function saveFree(el, x, y) {
    var key = el.getAttribute('save-as');
    if (!key) return;
    try { localStorage.setItem('lk-free:' + key, JSON.stringify({ x: x, y: y })); } catch (e) { /* ignore */ }
  }
  function restoreFree(root) {
    if (!root.querySelectorAll) return;
    var els = Array.prototype.slice.call(root.querySelectorAll('[draggable-free]'));
    if (root.hasAttribute && root.hasAttribute('draggable-free')) els.push(root);
    els.forEach(function (el) {
      var x = parseFloat(el.getAttribute('x')), y = parseFloat(el.getAttribute('y'));
      var key = el.getAttribute('save-as');
      if (key) {
        try {
          var saved = JSON.parse(localStorage.getItem('lk-free:' + key) || 'null');
          if (saved) { x = saved.x; y = saved.y; }
        } catch (e) { /* ignore */ }
      }
      if (!isNaN(x) && !isNaN(y)) {
        el._lkX = x;
        el._lkY = y;
        el.style.transform = 'translate3d(' + x + 'px,' + y + 'px,0)';
      }
    });
  }
  lombik.resetFree = function (key) {
    try { localStorage.removeItem('lk-free:' + key); } catch (e) { /* ignore */ }
    var el = document.querySelector('[save-as="' + key + '"]');
    if (el) { el._lkX = 0; el._lkY = 0; el.style.transform = ''; }
  };
})();
