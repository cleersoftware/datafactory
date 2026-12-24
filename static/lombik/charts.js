/*!
 * lombik charts: <bar-chart>, <line-chart>, <donut-chart>. No dependencies.
 *
 * The data is just JSON: label -> value. Several series? Nest it.
 *
 *   <bar-chart data='{"Mon": 12, "Tue": 18, "Wed": 9}'></bar-chart>
 *   <line-chart data='{"Inbound": {"Mon": 4, "Tue": 7}, "Outbound": {"Mon": 6, "Tue": 3}}'></line-chart>
 *   <donut-chart data='{"Waiting": 5, "At dock": 3, "Departed": 12}'></donut-chart>
 *
 * From Jinja:   {{ chart("bar", per_day(Order)) }}
 * Live:         <bar-chart src="/stats/pallets" refresh="30"></bar-chart>   (JSON in the same shape)
 *
 * Attributes: height (px, default 240), unit ("pal", "%", "€"...), stacked (bars), no-legend.
 * Colours: --lk-chart-1 ... --lk-chart-6, plus --lk-fg, --lk-muted and --lk-line.
 */
(function () {
  'use strict';

  var SVG = 'http://www.w3.org/2000/svg';
  var reduced = function () { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; };

  function el(name, attrs, parent) {
    var node = document.createElementNS(SVG, name);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(node);
    return node;
  }

  /* Accepts {label: value}, {series: {label: value}}, [[label, value], ...] or [{label, value}]. */
  function normalise(raw) {
    if (Array.isArray(raw)) {
      var obj = {};
      raw.forEach(function (row) {
        if (Array.isArray(row)) obj[row[0]] = row[1];
        else if (row && typeof row === 'object') obj[row.label] = row.value;
      });
      raw = obj;
    }
    raw = raw || {};
    var keys = Object.keys(raw);
    var nested = keys.length && raw[keys[0]] !== null && typeof raw[keys[0]] === 'object';
    var series = nested ? keys.map(function (k) { return { name: k, data: raw[k] }; }) : [{ name: '', data: raw }];
    var labels = [];
    series.forEach(function (s) {
      Object.keys(s.data).forEach(function (l) { if (labels.indexOf(l) === -1) labels.push(l); });
    });
    series.forEach(function (s) {
      s.values = labels.map(function (l) { var v = Number(s.data[l]); return isFinite(v) ? v : 0; });
    });
    return { labels: labels, series: series };
  }

  /* A max and tick count with round steps (1, 2, 5 x 10^n). */
  function niceScale(peak) {
    if (!(peak > 0)) return { max: 1, ticks: 4 };
    var best = null;
    [4, 5, 3].forEach(function (ticks) {
      var raw = peak / ticks, exp = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / exp;
      var step = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * exp;
      var max = step * Math.ceil(peak / step - 1e-9);
      var n = Math.round(max / step);
      if (!best || max < best.max || (max === best.max && Math.abs(n - 4) < Math.abs(best.ticks - 4))) best = { max: max, ticks: n };
    });
    return best;
  }

  function fmt(v, unit) {
    var abs = Math.abs(v), out;
    if (abs >= 1e6) out = (v / 1e6).toFixed(abs >= 1e7 ? 0 : 1).replace(/\.0$/, '') + 'M';
    else if (abs >= 1e4) out = (v / 1e3).toFixed(abs >= 1e5 ? 0 : 1).replace(/\.0$/, '') + 'K';
    else out = Math.round(v * 100) / 100 + '';
    if (!unit) return out;
    return unit === '%' ? out + '%' : /^[€$£¥]$/.test(unit) ? unit + out : out + ' ' + unit;
  }

  function colour(host, i) {
    var cs = getComputedStyle(host);
    return cs.getPropertyValue('--lk-chart-' + ((i % 6) + 1)).trim() || ['#2563eb', '#16a34a', '#f59e0b', '#e11d48', '#7c3aed', '#0891b2'][i % 6];
  }

  function ease(t) { return 1 - Math.pow(1 - t, 3); }

  class Chart extends HTMLElement {
    static get observedAttributes() { return ['data', 'height', 'unit', 'stacked']; }

    connectedCallback() {
      if (this._ready) return;
      this._ready = true;
      var self = this;
      this.setAttribute('role', 'img');
      this.svg = el('svg', { width: '100%' }, this);
      this.legend = document.createElement('div');
      this.legend.className = 'lk-chart-legend';
      this.appendChild(this.legend);
      this.tip = document.createElement('div');
      this.tip.className = 'lk-chart-tip';
      this.appendChild(this.tip);
      this.progress = reduced() ? 1 : 0;
      if (window.ResizeObserver) {
        this.ro = new ResizeObserver(function () { self.draw(); });
        this.ro.observe(this);
      }
      // Animate in when it scrolls into view.
      if (window.IntersectionObserver && this.progress < 1) {
        this.io = new IntersectionObserver(function (entries) {
          if (entries.some(function (e) { return e.isIntersecting; })) { self.io.disconnect(); self.animate(); }
        }, { threshold: 0.2 });
        this.io.observe(this);
      } else {
        this.progress = 1;
      }
      this.load();
      var refresh = parseFloat(this.getAttribute('refresh'));
      if (this.getAttribute('src') && refresh > 0) this.timer = setInterval(function () { self.load(); }, refresh * 1000);
    }

    disconnectedCallback() {
      clearInterval(this.timer);
      if (this.ro) this.ro.disconnect();
      if (this.io) this.io.disconnect();
    }

    attributeChangedCallback() {
      if (this._ready && !this.getAttribute('src')) { this.parse(); this.draw(); }
    }

    load() {
      var self = this, src = this.getAttribute('src');
      if (!src) { this.parse(); this.draw(); return; }
      fetch(src, { headers: { Accept: 'application/json' }, credentials: 'same-origin' })
        .then(function (r) { return r.json(); })
        .then(function (json) { self.model = normalise(json); self.draw(); })
        .catch(function () { self.model = normalise({}); self.draw(); });
    }

    parse() {
      var raw = {};
      try { raw = JSON.parse(this.getAttribute('data') || '{}'); } catch (e) { raw = {}; }
      this.model = normalise(raw);
    }

    animate() {
      var self = this, start = performance.now(), duration = 900;
      var step = function (now) {
        self.progress = Math.min(1, (now - start) / duration);
        self.draw();
        if (self.progress < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    }

    size() {
      var w = Math.max(120, this.clientWidth || 300);
      var h = parseInt(this.getAttribute('height') || '240', 10);
      this.svg.setAttribute('viewBox', '0 0 ' + w + ' ' + h);
      this.svg.setAttribute('height', h);
      return { w: w, h: h };
    }

    clear() {
      while (this.svg.firstChild) this.svg.removeChild(this.svg.firstChild);
    }

    drawLegend() {
      var self = this, series = this.model.series;
      this.legend.innerHTML = '';
      if (series.length < 2 || this.hasAttribute('no-legend')) return;
      series.forEach(function (s, i) {
        var item = document.createElement('span');
        var dot = document.createElement('i');
        dot.style.background = colour(self, i);
        item.appendChild(dot);
        item.appendChild(document.createTextNode(s.name));
        self.legend.appendChild(item);
      });
    }

    showTip(x, y, html) {
      this.tip.innerHTML = html;
      this.tip.style.left = x + 'px';
      this.tip.style.top = y + 'px';
      this.tip.classList.add('lk-on');
    }

    hideTip() { this.tip.classList.remove('lk-on'); }

    empty(w, h) {
      var t = el('text', { x: w / 2, y: h / 2, 'text-anchor': 'middle', class: 'lk-chart-empty' }, this.svg);
      t.textContent = 'No data yet';
    }

    /* Shared axes for bar and line charts. Returns the plot area. */
    axes(w, h, scale) {
      var unit = this.getAttribute('unit') || '', max = scale.max, ticks = scale.ticks;
      var top = 12, bottom = 26, left = 8 + fmt(max, unit).length * 7, right = 8;
      var plot = { x: left, y: top, w: w - left - right, h: h - top - bottom };
      for (var i = 0; i <= ticks; i++) {
        var v = (max / ticks) * i;
        var y = plot.y + plot.h - (v / max) * plot.h;
        el('line', { x1: plot.x, x2: plot.x + plot.w, y1: y, y2: y, class: 'lk-chart-grid' }, this.svg);
        var label = el('text', { x: plot.x - 8, y: y + 4, 'text-anchor': 'end', class: 'lk-chart-axis' }, this.svg);
        label.textContent = fmt(v, unit);
      }
      return plot;
    }

    xLabels(plot, labels, at) {
      var every = Math.max(1, Math.ceil(labels.length / Math.max(1, Math.floor(plot.w / 56))));
      for (var i = 0; i < labels.length; i += every) {
        var t = el('text', { x: at(i), y: plot.y + plot.h + 18, 'text-anchor': 'middle', class: 'lk-chart-axis' }, this.svg);
        t.textContent = labels[i];
      }
    }
  }

  class BarChart extends Chart {
    draw() {
      if (!this.model) return;
      var self = this, m = this.model, s = this.size(), unit = this.getAttribute('unit') || '';
      var stacked = this.hasAttribute('stacked') && m.series.length > 1;
      this.clear();
      this.drawLegend();
      if (!m.labels.length) return this.empty(s.w, s.h);
      var totals = m.labels.map(function (_, i) { return m.series.reduce(function (a, se) { return a + se.values[i]; }, 0); });
      var peak = stacked ? Math.max.apply(null, totals) : Math.max.apply(null, m.series.map(function (se) { return Math.max.apply(null, se.values); }));
      var scale = niceScale(peak), max = scale.max;
      var plot = this.axes(s.w, s.h, scale);
      var band = plot.w / m.labels.length;
      var groups = stacked ? 1 : m.series.length;
      var barW = Math.min(44, (band * 0.64) / groups);
      var radius = Math.min(6, barW / 2);
      m.labels.forEach(function (label, i) {
        var base = plot.y + plot.h;
        // Bars grow one after another, left to right.
        var local = Math.max(0, Math.min(1, (self.progress * 1.6) - (i / m.labels.length) * 0.6));
        var p = ease(local);
        m.series.forEach(function (se, k) {
          var v = se.values[i];
          var hgt = (v / max) * plot.h * p;
          var x = stacked ? plot.x + band * i + (band - barW) / 2 : plot.x + band * i + (band - barW * groups) / 2 + barW * k;
          var y = base - hgt;
          var bar = el('path', {
            d: 'M' + x + ',' + (y + hgt) + ' V' + (y + Math.min(radius, hgt)) + ' Q' + x + ',' + y + ' ' + (x + Math.min(radius, hgt)) + ',' + y +
              ' H' + (x + barW - Math.min(radius, hgt)) + ' Q' + (x + barW) + ',' + y + ' ' + (x + barW) + ',' + (y + Math.min(radius, hgt)) +
              ' V' + (y + hgt) + ' Z',
            fill: colour(self, k), class: 'lk-chart-bar'
          }, self.svg);
          if (stacked) base -= hgt;
          bar.addEventListener('pointerenter', function () {
            self.showTip(x + barW / 2, y, (se.name ? se.name + ' · ' : '') + label + '<b>' + fmt(v, unit) + '</b>');
          });
          bar.addEventListener('pointerleave', function () { self.hideTip(); });
        });
      });
      this.xLabels(plot, m.labels, function (i) { return plot.x + band * i + band / 2; });
      this.setAttribute('aria-label', 'Bar chart: ' + m.labels.map(function (l, i) { return l + ' ' + totals[i]; }).join(', '));
    }
  }

  class LineChart extends Chart {
    draw() {
      if (!this.model) return;
      var self = this, m = this.model, s = this.size(), unit = this.getAttribute('unit') || '';
      this.clear();
      this.drawLegend();
      if (!m.labels.length) return this.empty(s.w, s.h);
      var scale = niceScale(Math.max.apply(null, m.series.map(function (se) { return Math.max.apply(null, se.values); })));
      var max = scale.max;
      var plot = this.axes(s.w, s.h, scale);
      var step = m.labels.length > 1 ? plot.w / (m.labels.length - 1) : 0;
      var X = function (i) { return plot.x + step * i; };
      var p = ease(this.progress);
      m.series.forEach(function (se, k) {
        var pts = se.values.map(function (v, i) { return [X(i), plot.y + plot.h - (v / max) * plot.h]; });
        var d = pts.map(function (pt, i) {
          if (!i) return 'M' + pt[0] + ',' + pt[1];
          var prev = pts[i - 1], cx = (prev[0] + pt[0]) / 2;
          return 'C' + cx + ',' + prev[1] + ' ' + cx + ',' + pt[1] + ' ' + pt[0] + ',' + pt[1];
        }).join(' ');
        var c = colour(self, k);
        var clip = 'lk-clip-' + Math.random().toString(36).slice(2);
        var defs = el('defs', {}, self.svg);
        el('rect', { x: 0, y: 0, width: plot.x + plot.w * p + 2, height: s.h }, el('clipPath', { id: clip }, defs));
        if (m.series.length === 1) {
          var grad = 'lk-grad-' + clip;
          var g = el('linearGradient', { id: grad, x1: 0, x2: 0, y1: 0, y2: 1 }, defs);
          el('stop', { offset: '0%', 'stop-color': c, 'stop-opacity': 0.22 }, g);
          el('stop', { offset: '100%', 'stop-color': c, 'stop-opacity': 0 }, g);
          el('path', { d: d + ' L' + X(pts.length - 1) + ',' + (plot.y + plot.h) + ' L' + plot.x + ',' + (plot.y + plot.h) + ' Z',
            fill: 'url(#' + grad + ')', 'clip-path': 'url(#' + clip + ')' }, self.svg);
        }
        el('path', { d: d, fill: 'none', stroke: c, 'stroke-width': 2.5, 'stroke-linecap': 'round', 'clip-path': 'url(#' + clip + ')', class: 'lk-chart-line' }, self.svg);
        pts.forEach(function (pt, i) {
          if (pt[0] > plot.x + plot.w * p + 1) return;
          var dot = el('circle', { cx: pt[0], cy: pt[1], r: 3.5, fill: 'var(--lk-bg, #fff)', stroke: c, 'stroke-width': 2, class: 'lk-chart-dot' }, self.svg);
          dot.addEventListener('pointerenter', function () {
            self.showTip(pt[0], pt[1], (se.name ? se.name + ' · ' : '') + m.labels[i] + '<b>' + fmt(se.values[i], unit) + '</b>');
          });
          dot.addEventListener('pointerleave', function () { self.hideTip(); });
        });
      });
      this.xLabels(plot, m.labels, X);
    }
  }

  class DonutChart extends Chart {
    draw() {
      if (!this.model) return;
      var self = this, m = this.model, s = this.size(), unit = this.getAttribute('unit') || '';
      this.clear();
      this.legend.innerHTML = '';
      var values = m.series[0] ? m.series[0].values : [];
      var total = values.reduce(function (a, b) { return a + b; }, 0);
      if (!total) return this.empty(s.w, s.h);
      var r = Math.min(s.h / 2 - 8, s.w / 4), cx = r + 8, cy = s.h / 2, thick = Math.max(14, r * 0.28);
      var angle = -Math.PI / 2, sweepAll = Math.PI * 2 * ease(this.progress);
      values.forEach(function (v, i) {
        var sweep = (v / total) * sweepAll;
        if (sweep <= 0) return;
        var gap = Math.min(0.02, sweep / 4);
        var a0 = angle + gap, a1 = angle + sweep - gap;
        var large = a1 - a0 > Math.PI ? 1 : 0;
        var ro = r, ri = r - thick;
        var path = el('path', {
          d: 'M' + (cx + ro * Math.cos(a0)) + ',' + (cy + ro * Math.sin(a0)) +
            ' A' + ro + ',' + ro + ' 0 ' + large + ' 1 ' + (cx + ro * Math.cos(a1)) + ',' + (cy + ro * Math.sin(a1)) +
            ' L' + (cx + ri * Math.cos(a1)) + ',' + (cy + ri * Math.sin(a1)) +
            ' A' + ri + ',' + ri + ' 0 ' + large + ' 0 ' + (cx + ri * Math.cos(a0)) + ',' + (cy + ri * Math.sin(a0)) + ' Z',
          fill: colour(self, i), class: 'lk-chart-slice'
        }, self.svg);
        path.addEventListener('pointerenter', function () {
          self.showTip(cx, cy - r, m.labels[i] + '<b>' + fmt(v, unit) + ' · ' + Math.round((v / total) * 100) + '%</b>');
        });
        path.addEventListener('pointerleave', function () { self.hideTip(); });
        angle += sweep;
      });
      var t = el('text', { x: cx, y: cy + 2, 'text-anchor': 'middle', class: 'lk-chart-total' }, this.svg);
      t.textContent = fmt(Math.round(total * ease(this.progress)), unit);
      var sub = el('text', { x: cx, y: cy + 20, 'text-anchor': 'middle', class: 'lk-chart-axis' }, this.svg);
      sub.textContent = 'total';
      // Labels to the right of the ring.
      var lx = cx + r + 24, rowH = Math.min(26, (s.h - 16) / values.length), ly = cy - (rowH * values.length) / 2 + rowH / 2;
      values.forEach(function (v, i) {
        el('rect', { x: lx, y: ly + i * rowH - 6, width: 10, height: 10, rx: 3, fill: colour(self, i) }, self.svg);
        var label = el('text', { x: lx + 18, y: ly + i * rowH + 3, class: 'lk-chart-label' }, self.svg);
        label.textContent = m.labels[i];
        var val = el('text', { x: s.w - 4, y: ly + i * rowH + 3, 'text-anchor': 'end', class: 'lk-chart-value' }, self.svg);
        val.textContent = fmt(v, unit);
      });
    }
  }

  customElements.define('bar-chart', BarChart);
  customElements.define('line-chart', LineChart);
  customElements.define('donut-chart', DonutChart);
})();
