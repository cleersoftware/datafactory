/* <sql-editor>: a plain textarea with colours behind it, click-to-insert names and a query history.
   Works without this script too: the form just posts. */
(function () {
  'use strict';
  var WORDS = ('select from where group by order having limit offset join left inner outer cross full on using as and or not in is null like ' +
    'between exists case when then else end distinct union all except intersect with recursive over partition rows range asc desc cast ' +
    'preceding following unbounded current row filter values').split(' ');
  var TOKEN = /(--[^\n]*|\/\*[\s\S]*?(?:\*\/|$))|('(?:[^']|'')*'?)|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z_0-9]*)(?=(\s*\())?/g;

  function escape(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;'); }

  function paint(sql) {
    var out = '', at = 0, m;
    TOKEN.lastIndex = 0;
    while ((m = TOKEN.exec(sql))) {
      out += escape(sql.slice(at, m.index));
      var kind = m[1] ? 'c' : m[2] ? 's' : m[3] ? 'n' : WORDS.indexOf(m[4].toLowerCase()) > -1 ? 'k' : m[5] ? 'f' : '';
      out += kind ? '<i class="' + kind + '">' + escape(m[0]) + '</i>' : escape(m[0]);
      at = m.index + m[0].length;
    }
    return out + escape(sql.slice(at)) + '\n';
  }

  function load(key, fallback) { try { return JSON.parse(localStorage.getItem(key)) || fallback; } catch (e) { return fallback; } }
  function save(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* private window: no memory */ } }

  customElements.define('sql-editor', class extends HTMLElement {
    connectedCallback() {
      if (this.ready) return;
      this.ready = true;
      var self = this, area = this.querySelector('textarea[name=sql]'), code = this.querySelector('.editor code'), form = area.form;
      var draft = 'datafactory-draft-' + this.getAttribute('store');
      if (!this.hasAttribute('fresh')) area.value = load(draft, area.value);

      function refresh() {
        code.innerHTML = paint(area.value);
        area.style.height = 'auto';
        area.style.height = Math.min(520, area.scrollHeight + 2) + 'px';
        code.parentNode.scrollTop = area.scrollTop;
        code.parentNode.scrollLeft = area.scrollLeft;
      }
      function insert(text) {
        area.focus();
        if (!document.execCommand('insertText', false, text)) area.setRangeText(text, area.selectionStart, area.selectionEnd, 'end');
        refresh();
      }
      area.addEventListener('input', function () { refresh(); save(draft, area.value); });
      area.addEventListener('scroll', function () { code.parentNode.scrollTop = area.scrollTop; code.parentNode.scrollLeft = area.scrollLeft; });
      area.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); form.requestSubmit(); }
        // Tab indents while typing. Escape first, then Tab, leaves the editor with the keyboard.
        if (e.key === 'Escape') self.leaving = true;
        else if (e.key === 'Tab' && !e.shiftKey && !self.leaving) { e.preventDefault(); insert('  '); }
        else if (e.key !== 'Shift') self.leaving = false;
      });
      this.addEventListener('click', function (e) {
        var name = e.target.closest('[data-insert]');
        if (name) insert(name.getAttribute('data-insert'));
      });

      var list = this.querySelector('[data-history-list]') || document.querySelector('[data-history-list]');
      function history() {
        var all = load('datafactory-history', []);
        list.textContent = '';
        if (!all.length) { var none = document.createElement('p'); none.textContent = 'Queries you run show up here.'; list.appendChild(none); }
        all.forEach(function (sql) {
          var b = document.createElement('button');
          b.type = 'button';
          b.className = 'history-item';
          b.textContent = sql.replace(/\s+/g, ' ').slice(0, 90);
          b.addEventListener('click', function () { area.value = sql; save(draft, sql); refresh(); area.focus(); });
          list.appendChild(b);
        });
      }
      form.addEventListener('submit', function () {
        var sql = area.value.trim();
        if (sql) save('datafactory-history', [sql].concat(load('datafactory-history', []).filter(function (q) { return q !== sql; })).slice(0, 15));
        history();
      });
      history();
      refresh();
    }
  });
})();
