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
