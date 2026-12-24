// Small helpers for the whole app. The floor plan and the SQL editor have their own files.
function csrf() { return document.querySelector('meta[name=csrf-token]').content; }
document.addEventListener('click', function (event) {
  var button = event.target.closest('[data-copy]');
  if (!button) return;
  var text = button.getAttribute('data-copy');
  var done = function () { lombik.toast('Copied', 'ok'); };
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done);
  else {
    var area = document.createElement('textarea');
    area.value = text;
    document.body.appendChild(area);
    area.select();
    if (document.execCommand('copy')) done();
    area.remove();
  }
});

// Light/dark button. Until someone presses it, the computer's own setting decides. The app keeps the choice.
document.addEventListener('click', function (event) {
  if (!event.target.closest('[data-theme-toggle]')) return;
  var root = document.documentElement, now = root.getAttribute('data-theme');
  if (!now) now = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  var theme = now === 'dark' ? 'light' : 'dark';
  root.setAttribute('data-theme', theme);
  fetch('/theme', { method: 'POST', headers: { 'X-CSRFToken': csrf() }, body: new URLSearchParams({ theme: theme }) });
  // Charts and floor plans read their colours when they draw.
  document.querySelectorAll('bar-chart, line-chart, floor-plan').forEach(function (el) { if (el.draw) el.draw(); });
});

// The desktop window has no download list, so there the app puts files in the Downloads folder itself.
function saveCopy(url, options) {
  lombik.toast('Saving', 'info');
  options.headers = { 'X-Save-Copy': '1', 'X-CSRFToken': csrf(), 'Accept': 'application/json' };
  fetch(url, options).then(function (r) {
    return r.json().then(function (answer) { lombik.toast(answer.message || answer.error, r.ok ? 'ok' : 'error'); });
  }).catch(function () { lombik.toast('The file could not be saved.', 'error'); });
}
document.addEventListener('click', function (event) {
  var link = window.pywebview && event.target.closest('a[download]');
  if (!link) return;
  event.preventDefault();
  saveCopy(link.href, {});
});
document.addEventListener('submit', function (event) {
  if (!window.pywebview || !/\/sql\/csv$/.test(event.target.action)) return;
  event.preventDefault();
  saveCopy(event.target.action, { method: 'POST', body: new URLSearchParams(new FormData(event.target)) });
});

// Back button: the desktop window has no browser buttons. The app keeps its own trail of pages, because the
// browser's history can start with a blank page, and nobody should end up there.
var trail = {
  read: function () { try { return JSON.parse(sessionStorage.getItem('trail')) || []; } catch (e) { return []; } },
  write: function (pages) { try { sessionStorage.setItem('trail', JSON.stringify(pages.slice(-50))); } catch (e) { /* Back then goes to the first page */ } },
  here: function () { return location.pathname + location.search; },
  forward: function () { var t = this.read(); if (t[t.length - 1] !== this.here()) this.write(t.concat(this.here())); },
  back: function () { var t = this.read(); if (t[t.length - 2] === this.here()) this.write(t.slice(0, -1)); else this.forward(); }
};
(function () {
  var entry = performance.getEntriesByType && performance.getEntriesByType('navigation')[0];
  if (entry && entry.type === 'back_forward') trail.back(); else trail.forward();
})();
document.addEventListener('htmx:pushedIntoHistory', function () { trail.forward(); });
window.addEventListener('popstate', function () { trail.back(); });
window.addEventListener('pageshow', function (event) { if (event.persisted) trail.back(); });
document.addEventListener('click', function (event) {
  if (!event.target.closest('[data-back]')) return;
  if (trail.read().length > 1) history.back();
  else if (trail.here() !== '/') { trail.write([]); location.replace('/'); }
});

// A finished dataset takes the place of its "Making..." page, so Back skips that page.
document.addEventListener('job:done', function (event) {
  trail.write(trail.read().slice(0, -1));
  location.replace(event.detail.url);
});
