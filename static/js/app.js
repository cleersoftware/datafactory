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

// Settings > theme. The app keeps it, so the next page has the right colours straight away.
document.addEventListener('click', function (event) {
  var button = event.target.closest('[data-theme-choice]');
  if (!button) return;
  var theme = button.getAttribute('data-theme-choice'), root = document.documentElement;
  if (theme) root.setAttribute('data-theme', theme); else root.removeAttribute('data-theme');
fetch('/theme', { method: 'POST', headers: { 'X-CSRFToken': csrf() }, body: new URLSearchParams({ theme: theme }) });
  document.querySelectorAll('[data-theme-choice]').forEach(function (b) { b.setAttribute('aria-pressed', String(b === button)); });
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
