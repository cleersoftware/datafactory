/* <floor-plan>: the warehouse from above, plus a front view of one aisle.
   Data: {aisles: [...], cells: [[aisle, level, bin, blocked, fill, picks, code], ...]} */
(function () {
  'use strict';
  var AISLE = 0, LEVEL = 1, BIN = 2, BLOCKED = 3, FILL = 4, PICKS = 5, CODE = 6;

  function number(n) { return n.toLocaleString('en'); }

  customElements.define('floor-plan', class extends HTMLElement {
    connectedCallback() {
      if (this.ready) return;
      this.ready = true;
      var self = this;
      this.top = this.querySelector('canvas.top');
      this.front = this.querySelector('canvas.front');
      this.tip = this.querySelector('.map-tip');
      this.form = this.querySelector('form');
      this.form.addEventListener('submit', function (e) { e.preventDefault(); self.find(); });
      this.form.addEventListener('change', function (e) { if (e.target.name === 'find') self.find(); else self.draw(); });
      [this.top, this.front].forEach(function (canvas) {
        canvas.addEventListener('pointermove', function (e) { self.hover(canvas, e); });
        canvas.addEventListener('pointerleave', function () { self.tip.hidden = true; });
        canvas.addEventListener('click', function (e) {
          var cell = self.at(canvas, e);
          if (cell) { self.aisle = cell[AISLE]; self.open(cell[CODE]); }
        });
      });
      this.watch = new ResizeObserver(function () { if (self.data) self.draw(); });
      this.watch.observe(this);
      this.scheme = window.matchMedia('(prefers-color-scheme: dark)');
      this.redraw = function () { if (self.data) self.draw(); };
      this.scheme.addEventListener('change', this.redraw);
      fetch(this.getAttribute('src')).then(function (r) { if (!r.ok) throw r; return r.json(); }).then(function (data) {
        self.data = data;
        self.aisles = {};
        data.aisles.forEach(function (a, i) { a.index = i; a.cells = []; self.aisles[a.aisle] = a; });
        data.cells.forEach(function (c) { self.aisles[c[AISLE]].cells.push(c); });
        self.firstBin = Math.min.apply(null, data.aisles.map(function (a) { return a.first_bin; }));
        self.lastBin = Math.max.apply(null, data.aisles.map(function (a) { return a.last_bin; }));
        self.aisle = (data.aisles.find(function (a) { return a.is_open; }) || data.aisles[0]).aisle;
        self.draw();
      }).catch(function () { self.querySelector('.map-legend').textContent = 'The floor plan could not be loaded. Reload the page to try again.'; });
    }

    disconnectedCallback() {
      if (this.watch) this.watch.disconnect();
      if (this.scheme) this.scheme.removeEventListener('change', this.redraw);
    }

    find() {
      var code = this.form.elements.find.value.trim().toUpperCase(), short = code.match(/^(\d{1,3})-(\d{1,2})-(\d{1,4})$/);
      if (!code) return;
      if (short) code = short[1].padStart(3, '0') + '-' + short[2].padStart(2, '0') + '-' + short[3].padStart(4, '0');
      var cell = this.data && this.data.cells.find(function (c) { return c[CODE] === code; });
      if (cell) this.aisle = cell[AISLE];
      this.open(code);
    }

    open(code) {
      this.selected = code;
      this.draw();
      htmx.ajax('GET', this.getAttribute('location-url').replace('CODE', encodeURIComponent(code)), '#location');
    }

    colours() {
      var css = getComputedStyle(this), get = function (n) { return css.getPropertyValue(n).trim(); };
      return {
        zone: { SHELVING: get('--zone-shelving'), PALLET: get('--zone-pallet'), CHILLED: get('--zone-chilled'), HAZMAT: get('--zone-hazmat') },
        scale: [1, 2, 3, 4, 5].map(function (i) { return get('--scale-' + i); }),
        empty: get('--cell-empty'), blocked: get('--cell-blocked'), text: get('--text'), muted: get('--muted'), pick: get('--accent'), font: css.fontFamily
      };
    }

    /* One value for a drawn square. From above, a square can stand for a stack of levels. */
    value(cells) {
      var picks = 0, fill = 0, blocked = 0;
      cells.forEach(function (c) { picks += c[PICKS]; fill += c[FILL]; blocked += c[BLOCKED]; });
      return { picks: picks, fill: fill / cells.length, blocked: blocked / cells.length };
    }

    colour(v, zone, c) {
      var step;
      if (this.mode === 'zone') return v.blocked === 1 ? c.blocked : c.zone[zone];
      if (this.mode === 'blocked') return v.blocked ? c.blocked : c.empty;
      if (v.blocked === 1) return c.blocked;
      if (this.mode === 'picks') {
        if (!v.picks) return c.empty;
        step = this.steps.findIndex(function (s) { return v.picks <= s; });
        return c.scale[step < 0 ? 4 : step];
      }
      return v.fill < 1 ? c.empty : c.scale[Math.min(4, Math.floor(v.fill / 20))];
    }

    setup(canvas, width, height) {
      var ratio = window.devicePixelRatio || 1;
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      canvas.style.width = width + 'px';
      canvas.style.height = height + 'px';
      var ctx = canvas.getContext('2d');
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      ctx.clearRect(0, 0, width, height);
      return ctx;
    }

    draw() {
      if (!this.data) return;
      var self = this, c = this.colours(), level = Number(this.form.elements.level.value);
      this.mode = this.form.elements.mode.value;

      // Stacks: every bin as seen from above.
      var stacks = [];
      this.data.aisles.forEach(function (a) {
        var bins = {};
        a.cells.forEach(function (cell) { if (!level || cell[LEVEL] === level) (bins[cell[BIN]] = bins[cell[BIN]] || []).push(cell); });
        Object.keys(bins).forEach(function (b) { stacks.push({ aisle: a, bin: Number(b), cells: bins[b], v: self.value(bins[b]) }); });
      });
      // Five steps with about the same number of locations in each: picks are very unevenly spread.
      var busy = stacks.map(function (s) { return s.v.picks; }).filter(Boolean).sort(function (x, y) { return x - y; });
      this.steps = [.2, .4, .6, .8, 1].map(function (q) { return busy[Math.max(0, Math.ceil(busy.length * q) - 1)] || 0; });

      // From above: aisles side by side, dock at the bottom.
      var width = this.clientWidth, n = this.data.aisles.length, lane = Math.max(20, Math.min(110, width / n)), rows = Math.ceil(this.lastBin / 2);
      var rowH = Math.max(1.5, Math.min(12, 460 / rows)), height = rows * rowH + 34, box = Math.min(26, lane * .3), left = Math.max(0, (width - lane * n) / 2);
      var ctx = this.setup(this.top, Math.max(width, lane * n), height), gap = rowH > 4 ? 1 : 0;
      this.hits = [];
      stacks.forEach(function (s) {
        var x = left + s.aisle.index * lane + lane / 2 + (s.bin % 2 ? -box - lane * .08 : lane * .08), y = height - 28 - Math.ceil(s.bin / 2) * rowH;
        ctx.fillStyle = self.colour(s.v, s.aisle.zone, c);
        ctx.fillRect(x, y, box, rowH - gap);
        if (s.cells.some(function (k) { return k[CODE] === self.selected; })) { ctx.strokeStyle = c.pick; ctx.lineWidth = 2; ctx.strokeRect(x - 1, y - 1, box + 2, rowH + 1); }
        self.hits.push({ x: x, y: y, w: box, h: rowH, s: s });
      });
      ctx.textAlign = 'center';
      this.data.aisles.forEach(function (a) {
        ctx.fillStyle = a.aisle === self.aisle ? c.text : c.muted;
        ctx.font = (a.aisle === self.aisle ? '400 ' : '300 ') + (lane < 34 ? 10 : 12) + 'px ' + c.font;
        ctx.fillText(String(a.aisle).padStart(3, '0'), left + a.index * lane + lane / 2, height - 9);
      });

      // From the front: one aisle, level by level, left side above the right side.
      var a = this.aisles[this.aisle], cols = Math.ceil(a.last_bin / 2) - Math.ceil(a.first_bin / 2) + 1;
      var w = Math.max(7, Math.min(30, (width - 40) / cols)), h = 20, block = a.levels * h, total = block * 2 + 66;
      ctx = this.setup(this.front, Math.max(width, cols * w + 40), total);
      this.frontHits = [];
      ctx.textAlign = 'left';
      [1, 0].forEach(function (odd, k) {
        var y0 = 18 + k * (block + 26);
        ctx.fillStyle = c.muted; ctx.font = '300 12px ' + c.font;
        ctx.fillText(odd ? 'Left side, odd bins' : 'Right side, even bins', 34, y0 - 5);
        for (var l = 1; l <= a.levels; l++) ctx.fillText(String(l), 14, y0 + (a.levels - l) * h + 14);
      });
      a.cells.forEach(function (cell) {
        var odd = cell[BIN] % 2, y0 = 18 + (odd ? 0 : block + 26);
        var x = 34 + (Math.ceil(cell[BIN] / 2) - Math.ceil(a.first_bin / 2)) * w, y = y0 + (a.levels - cell[LEVEL]) * h, v = self.value([cell]);
        ctx.fillStyle = self.colour(v, a.zone, c);
        ctx.fillRect(x, y, w - 1, h - 2);
        if (cell[CODE] === self.selected) { ctx.strokeStyle = c.pick; ctx.lineWidth = 2; ctx.strokeRect(x, y, w - 1, h - 2); }
        self.frontHits.push({ x: x, y: y, w: w, h: h, cell: cell });
      });
      this.querySelector('.front-title').textContent = 'Aisle ' + String(a.aisle).padStart(3, '0') + ' from the front, bins ' + a.first_bin + ' to ' + a.last_bin + (a.is_open ? '' : ' (closed)');
      this.legend(c);
    }

    legend(c) {
      var box = this.querySelector('.map-legend'), items, self = this;
      if (this.mode === 'zone') items = Object.keys(c.zone).filter(function (z) { return self.data.aisles.some(function (a) { return a.zone === z; }); })
        .map(function (z) { return [c.zone[z], z.charAt(0) + z.slice(1).toLowerCase()]; });
      else if (this.mode === 'blocked') items = [[c.empty, 'In use or free']];
      else if (this.mode === 'fill') items = [[c.empty, 'Empty']].concat(c.scale.map(function (s, i) { return [s, i ? i * 20 + ' to ' + (i + 1) * 20 + '% full' : 'Up to 20% full']; }));
      else {
        var from = 1;
        items = [[c.empty, 'No picks']];
        this.steps.forEach(function (s, i) { if (s >= from) items.push([c.scale[i], number(from) + (s > from ? ' to ' + number(s) : '') + (i === 4 ? ' picks' : '')]); from = Math.max(from, s + 1); });
      }
      items.push([c.blocked, 'Blocked']);
      box.textContent = '';
      items.forEach(function (i) {
        var span = document.createElement('span'), dot = document.createElement('i');
        dot.style.background = i[0];
        span.appendChild(dot);
        span.appendChild(document.createTextNode(i[1]));
        box.appendChild(span);
      });
    }

    at(canvas, e) {
      var r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
      var hit = ((canvas === this.top ? this.hits : this.frontHits) || []).find(function (h) { return x >= h.x && x < h.x + h.w && y >= h.y && y < h.y + h.h; });
      return hit && (hit.cell || hit.s.cells[0]);
    }

    hover(canvas, e) {
      var cell = this.at(canvas, e), level = Number(this.form.elements.level.value);
      canvas.style.cursor = cell ? 'pointer' : '';
      this.tip.hidden = !cell;
      if (!cell) return;
      var stack = canvas === this.top && !level ? this.aisles[cell[AISLE]].cells.filter(function (c) { return c[BIN] === cell[BIN]; }) : [cell], v = this.value(stack);
      this.tip.textContent = (stack.length > 1 ? 'Aisle ' + cell[AISLE] + ', bin ' + cell[BIN] + ', ' + stack.length + ' levels' : cell[CODE]) + '\n' + number(v.picks) + ' picks, ' + Math.round(v.fill) + '% full' +
        (v.blocked ? '\n' + (v.blocked === 1 ? 'Blocked' : 'Partly blocked') : '');
      this.tip.style.left = Math.min(window.innerWidth - 200, e.clientX + 14) + 'px';
      this.tip.style.top = e.clientY + 14 + 'px';
    }
  });
})();
