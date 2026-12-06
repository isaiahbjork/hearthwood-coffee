/* Static-preview cart: answers Shopify's AJAX cart endpoints from localStorage so the real theme.js runs unchanged
   on GitHub Pages. It mimics what the store's discounts would do (see SHOPIFY_SETUP.md):
   - automatic "Two-bag saving": 10% off one-time coffee bags when the bag has 2 or more
   - automatic "15% off orders over $90"   - code WELCOME10 (10%) while it is held   - subscriptions 10% via the selling plan
   Not part of the Shopify theme (it is only copied into preview/assets). */
(function () {
  var CAT = window.HW_CATALOG || [];
  var base = (document.currentScript && document.currentScript.src || location.href).replace(/assets\/preview-cart\.js.*$/, '');
  var byVariant = {}, byHandle = {};
  CAT.forEach(function (p) { byHandle[p.handle] = p; p.variants.forEach(function (v) { byVariant[v.id] = { p: p, v: v }; }); });
  var KEY = 'hw-preview-cart';
  var COFFEE = ['Single Origin', 'Blend'];
  function load() { try { return JSON.parse(localStorage.getItem(KEY)); } catch (e) { return null; } }
  function save(s) { localStorage.setItem(KEY, JSON.stringify(s)); }
  var state = load();
  if (!state) {
    state = { lines: [], note: '', attributes: {}, codes: [] };
    if (/cart\.html$/.test(location.pathname)) { // a first visit straight to the cart page opens with two coffees in the bag
      var k = byHandle['kenya-nyeri-gatomboya'], g = byHandle['guatemala-huehuetenango'];
      if (k && g) state.lines = [{ id: k.variants[0].id, quantity: 1, selling_plan: 7001, properties: {} }, { id: g.variants[0].id, quantity: 1, selling_plan: null, properties: {} }];
    }
    save(state);
  }
  function lineKey(l) { return l.id + ':' + (l.selling_plan || 0) + (l.properties && l.properties._gift ? ':gift' : ''); }
  function build() {
    var oneTimeBags = 0;
    state.lines.forEach(function (l) { var x = byVariant[l.id]; if (x && COFFEE.indexOf(x.p.type) >= 0 && !l.selling_plan) oneTimeBags += l.quantity; });
    var items = state.lines.filter(function (l) { return byVariant[l.id]; }).map(function (l) {
      var x = byVariant[l.id], p = x.p, v = x.v, plan = l.selling_plan && p.plans.filter(function (pl) { return pl.id === l.selling_plan; })[0];
      var price = plan ? Math.round(v.price * 0.9) : v.price, orig = price * l.quantity, allocs = [];
      if (!plan && COFFEE.indexOf(p.type) >= 0 && oneTimeBags >= 2) allocs.push({ amount: Math.round(orig * 0.1), discount_application: { title: 'Two-bag saving' } });
      var off = allocs.reduce(function (a, d) { return a + d.amount; }, 0);
      return { key: lineKey(l), id: v.id, variant_id: v.id, product_id: p.id, handle: p.handle, url: base + 'products/' + p.handle + '.html', image: base + (v.image || p.image),
        product_title: p.title, variant_title: v.title === 'Default Title' ? null : v.title, variant_options: v.options,
        options_with_values: p.options.map(function (n, i) { return { name: n, value: v.options[i] }; }), product_type: p.type, quantity: l.quantity,
        price: price, original_price: price, original_line_price: orig, final_price: price - Math.round(off / l.quantity), final_line_price: orig - off,
        line_level_discount_allocations: allocs, properties: l.properties || {},
        selling_plan_allocation: plan ? { selling_plan: { id: plan.id, name: plan.name }, compare_at_price: v.price, price: price } : null };
    });
    var original = items.reduce(function (a, i) { return a + i.original_line_price; }, 0);
    var sub = items.reduce(function (a, i) { return a + i.final_line_price; }, 0);
    var apps = [];
    var tier = sub >= 9000 ? { title: '15% off orders over $90', pct: 15 } : null;
    var code = state.codes.indexOf('WELCOME10') >= 0 ? { title: 'WELCOME10', pct: 10 } : null;
    var best = tier && code ? (tier.pct >= code.pct ? tier : code) : (tier || code); // order discounts do not stack
    if (best) apps.push({ title: best.title, total_allocated_amount: Math.round(sub * best.pct / 100) });
    var cartOff = apps.reduce(function (a, d) { return a + d.total_allocated_amount; }, 0);
    return { token: 'preview', note: state.note || '', attributes: state.attributes || {}, original_total_price: original, items_subtotal_price: sub, total_price: sub - cartOff,
      total_discount: original - sub + cartOff, item_count: items.reduce(function (a, i) { return a + i.quantity; }, 0), items: items, currency: 'USD',
      cart_level_discount_applications: apps, discount_codes: state.codes.map(function (c) { return { code: c, applicable: true }; }) };
  }
  window.HW_INITIAL_CART = build();
  function reply(body, status) { return Promise.resolve(new Response(JSON.stringify(body), { status: status || 200, headers: { 'Content-Type': 'application/json' } })); }
  function find(id) { return state.lines.filter(function (l) { return lineKey(l) === id || String(l.id) === String(id); })[0]; }
  var real = window.fetch.bind(window);
  window.fetch = function (url, opts) {
    var u = String(url), body = opts && opts.body ? JSON.parse(opts.body) : {};
    if (/\/search\/suggest\.json/.test(u)) {
      var q = decodeURIComponent((/[?&]q=([^&]*)/.exec(u) || [])[1] || '').toLowerCase().trim();
      var hits = (window.HW_CATALOG || []).filter(function (p) {
        if (!q || /gift/i.test(p.type)) return false;
        var hay = [p.title, p.type, p.code, (p.notes || []).join(' '), (p.origin || '')].join(' ').toLowerCase();
        return q.split(/\s+/).every(function (w) { return hay.indexOf(w) >= 0; });
      }).slice(0, 6).map(function (p) {
        return { title: p.title, url: base + 'products/' + p.handle + '.html', image: base + p.image, type: p.type,
          price: (Math.min.apply(null, p.variants.map(function (v) { return v.price; })) / 100).toFixed(2),
          tags: [p.code ? 'Code: ' + p.code : '', p.colour ? 'Colour: ' + p.colour : ''].concat((p.notes || []).map(function (n) { return 'Note: ' + n; })).filter(Boolean) };
      });
      return reply({ resources: { results: { products: hits } } });
    }
    if (/(^|\/)cart(\.html)?\.js$/.test(u)) return reply(build());
    if (/\/cart\/add\.js$/.test(u)) {
      for (var i = 0; i < body.items.length; i++) {
        var it = body.items[i];
        if (!byVariant[it.id]) return reply({ status: 422, description: 'That item is not available.' }, 422);
        var l = { id: +it.id, quantity: it.quantity || 1, selling_plan: it.selling_plan || null, properties: it.properties || {} };
        var same = find(lineKey(l));
        if (same) same.quantity += l.quantity; else state.lines.push(l);
      }
      save(state); return reply({ items: body.items });
    }
    if (/\/cart\/change\.js$/.test(u)) {
      var line = find(body.id);
      if (!line) return reply({ status: 404, description: 'Line not found.' }, 404);
      if (body.selling_plan !== undefined) line.selling_plan = body.selling_plan || null;
      line.quantity = body.quantity;
      if (!line.quantity) state.lines.splice(state.lines.indexOf(line), 1);
      else { var dup = state.lines.filter(function (x) { return x !== line && lineKey(x) === lineKey(line); })[0]; if (dup) { dup.quantity += line.quantity; state.lines.splice(state.lines.indexOf(line), 1); } }
      save(state); return reply(build());
    }
    if (/\/cart\/update\.js$/.test(u)) {
      if ('note' in body) state.note = body.note;
      if (body.attributes) for (var a in body.attributes) state.attributes[a] = body.attributes[a];
      if ('discount' in body) state.codes = body.discount ? String(body.discount).split(',') : [];
      save(state); return reply(build());
    }
    var m = /\/products\/([a-z0-9-]+)\.js$/.exec(u);
    if (m && byHandle[m[1]]) {
      var p = byHandle[m[1]];
      return reply({ id: p.id, handle: p.handle, title: p.title, variants: p.variants, selling_plan_groups: p.plans.length ? [{ name: 'Subscribe & save', selling_plans: p.plans }] : [] });
    }
    return real(url, opts);
  };
  // Stand-ins for Shopify-rendered payment UI
  function paintTerms() {
    var el = document.querySelector('[data-preview-terms]'), price = document.querySelector('[data-price]');
    if (!el || !price) return;
    var first = (price.firstChild && price.firstChild.textContent.trim()) || price.textContent; var cents = Math.round(parseFloat(first.replace(/[^0-9.]/g, '')) * 100);
    el.innerHTML = cents >= 5000 ? 'Or 4 interest-free payments of <strong>$' + (Math.ceil(cents / 4) / 100).toFixed(2) + '</strong> with Shop Pay.' : ''; el.parentNode.hidden = cents < 5000;
  }
  document.addEventListener('DOMContentLoaded', function () { paintTerms(); document.addEventListener('change', function () { setTimeout(paintTerms); }); });
  // Checkout lives on the Shopify store; here the button explains that instead of leaving the site.
  document.addEventListener('click', function (e) {
    var c = e.target.closest('[data-checkout], button[name="checkout"]'); if (!c) return;
    e.preventDefault(); e.stopImmediatePropagation();
    var t = document.getElementById('CartToast');
    if (t) { t.querySelector('.toast__text').textContent = 'Checkout opens on the Shopify store.'; t.hidden = false; setTimeout(function () { t.hidden = true; }, 4000); }
  }, true);
  document.addEventListener('click', function (e) {
    if (!e.target.closest('[data-preview-buynow]')) return;
    var t = document.getElementById('CartToast');
    if (t) { t.querySelector('.toast__text').textContent = 'Express checkout opens on the Shopify store.'; t.hidden = false; setTimeout(function () { t.hidden = true; }, 4000); }
  });
})();
