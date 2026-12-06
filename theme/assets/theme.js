/* Hearthwood theme JS: no dependencies.
   Cart: Shopify AJAX API (/cart.js, /cart/add.js, /cart/change.js, /cart/update.js) rendered into the drawer and the cart page.
   The static GitHub Pages preview loads preview-cart.js first, which answers the same endpoints from localStorage. */
(function () {
  'use strict';
  var R = window.routes || {};
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };
  var json = function (id) { var el = typeof id === 'string' ? document.getElementById(id) : id; try { return el ? JSON.parse(el.textContent) : null; } catch (e) { return null; } };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  // Page lock for drawers, the menu and dialogs: pins <body> at its offset (holds on iOS), keeps the scrollbar gap, restores the exact position.
  var lockY = 0, locks = 0;
  function lockPage() {
    if (locks++) return;
    lockY = window.scrollY; var gap = window.innerWidth - document.documentElement.clientWidth, b = document.body.style;
    b.position = 'fixed'; b.top = -lockY + 'px'; b.left = '0'; b.right = '0'; b.width = '100%'; b.paddingRight = gap ? gap + 'px' : '';
    document.documentElement.classList.add('is-locked');
  }
  function unlockPage() {
    if (!locks || --locks) return;
    var b = document.body.style; b.position = b.top = b.left = b.right = b.width = b.paddingRight = '';
    document.documentElement.classList.remove('is-locked');
    window.scrollTo({ top: lockY, left: 0, behavior: 'instant' });
  }
  window.HW_LOCK = { lock: lockPage, unlock: unlockPage };
  function money(cents) { return '$' + (Math.round(cents) / 100).toFixed(2).replace(/\.00$/, ''); }
  var CFG = json('HWCartConfig') || { tiers: [], gap: [], afterAdd: {}, downsell: {}, offer: {} };
  var SCH = json('HWSchedule') || {};
  var live = $('[data-cart-live]');
  function announce(t) { if (!live) return; live.textContent = ''; setTimeout(function () { live.textContent = t; }, 60); }
  function toast(text) {
    var t = document.getElementById('CartToast'); if (!t) return;
    t.querySelector('.toast__text').textContent = text; t.hidden = false; clearTimeout(t._h); t._h = setTimeout(function () { t.hidden = true; }, 4000);
  }
  var store = {
    get: function (k, s) { try { return JSON.parse((s ? sessionStorage : localStorage).getItem(k)); } catch (e) { return null; } },
    set: function (k, v, s) { try { (s ? sessionStorage : localStorage).setItem(k, JSON.stringify(v)); } catch (e) {} }
  };

  /* ---------------- cart API ---------------- */
  function api(url, body) {
    var opts = body ? { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(body) } : { headers: { Accept: 'application/json' } };
    return fetch(url, opts).then(function (r) {
      return r.json().then(function (j) { if (!r.ok) throw new Error(j.description || j.message || 'Something went wrong'); return j; });
    });
  }
  var cart = window.HW_INITIAL_CART || CFG.cart || { items: [], item_count: 0, total_price: 0, items_subtotal_price: 0 };
  var ui = { added: null, downsell: null, notice: '', busy: {} };
  var CODES = json('HWCodes') || {};
  function setCart(c) { cart = c; setCount(); return syncGift().then(function () { renderAll(); return cart; }); }
  function refresh() { return api(R.cart_url + '.js').then(setCart); }
  function add(items) { return api(R.cart_add_url + '.js', { items: items }).then(refresh); }
  function change(body) { return api(R.cart_change_url + '.js', body).then(setCart); }
  function update(body) { return api(R.cart_update_url + '.js', body).then(setCart); }
  function setCount() { $$('[data-cart-count]').forEach(function (el) { el.textContent = cart.item_count; el.hidden = cart.item_count < 1; }); }
  var productCache = {};
  function productJs(handle) {
    if (!productCache[handle]) productCache[handle] = api((R.root_url || '/').replace(/\/?$/, '/') + 'products/' + handle + '.js');
    return productCache[handle];
  }
  function inCart(variantId) { return cart.items.some(function (i) { return i.variant_id === variantId; }); }
  function isGift(i) { return !!(i.properties && i.properties._gift); }
  function subtotalForTiers() { return cart.items_subtotal_price != null ? cart.items_subtotal_price : cart.total_price; }

  /* ---------------- tiered rewards + gift with purchase ---------------- */
  var tiers = (CFG.tiers || []).filter(function (t) { return t && t.threshold > 0; }).sort(function (a, b) { return a.threshold - b.threshold; });
  var giftTier = tiers.filter(function (t) { return t.type === 'gift' && t.product; })[0];
  var syncing = false;
  function quiet(p) { syncing = true; return p.catch(function () {}).then(function () { syncing = false; }); }
  function syncGift() {
    if (!giftTier || syncing) return Promise.resolve();
    var line = cart.items.filter(function (i) { return i.variant_id === giftTier.product.variant_id; })[0];
    var reached = subtotalForTiers() >= giftTier.threshold;
    if (reached && !line && !store.get('hw-gift-declined', true)) {
      return quiet(api(R.cart_add_url + '.js', { items: [{ id: giftTier.product.variant_id, quantity: 1, properties: { _gift: 'Free over ' + money(giftTier.threshold) } }] })
        .then(function () { return api(R.cart_url + '.js'); })
        .then(function (c) { cart = c; setCount(); ui.notice = giftTier.label + ' added to your bag, on us.'; announce(ui.notice); }));
    }
    if (!reached && line) {
      return quiet(api(R.cart_change_url + '.js', { id: line.key, quantity: 0 })
        .then(function (c) { cart = c; setCount(); ui.notice = 'The ' + giftTier.label.replace(/^Free /i, 'free ') + ' came out because your bag is under ' + money(giftTier.threshold) + '. Add ' + money(giftTier.threshold - subtotalForTiers()) + ' and it comes back.'; announce(ui.notice); }));
    }
    if (line && line.quantity > 1) return quiet(api(R.cart_change_url + '.js', { id: line.key, quantity: 1 }).then(function (c) { cart = c; setCount(); }));
    return Promise.resolve();
  }
  // subscriptions ship free on every delivery (the builder and the product page say so), so a subscription line unlocks the shipping tier
  function hasSub() { return cart.items.some(function (i) { return i.selling_plan_allocation; }); }
  function reached(t, s) { return s >= t.threshold || (t.type === 'shipping' && hasSub()); }
  function nextTier() { var s = subtotalForTiers(); return tiers.filter(function (t) { return !reached(t, s); })[0]; }
  function rewardName(t) { var l = t.label.toLowerCase(); return t.type === 'gift' && !/^(a|an|the) /.test(l) ? 'a ' + l : l; }
  var TRUCK = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M3 7h11v9H3z"/><path d="M14 10h4l3 3v3h-7"/><circle cx="7" cy="17.5" r="1.6"/><circle cx="17.5" cy="17.5" r="1.6"/></svg>';
  function tiersHtml() {
    // One bar, equal segments per milestone; each segment fills across its own price range.
    if (!tiers.length) return '';
    var s = subtotalForTiers(), nxt = nextTier(), msg, n = tiers.length;
    if (!nxt) msg = 'Every reward unlocked: <strong>' + tiers.map(function (t) { return esc(t.label.toLowerCase()); }).join(', ') + '</strong>.';
    else {
      var got = tiers.filter(function (t) { return reached(t, s); }).pop();
      msg = (got ? esc(got.label) + ' unlocked. ' : '') + 'Add <strong>' + money(nxt.threshold - s) + '</strong> for ' + esc(rewardName(nxt)) + '.';
    }
    var fill = 0;
    tiers.forEach(function (t, i) { var lo = i ? tiers[i - 1].threshold : 0; fill += (reached(t, s) ? 1 : Math.max(0, Math.min(1, (s - lo) / (t.threshold - lo)))) / n; });
    var h = '<div class="tiers"><p class="tiers__msg">' + msg + '</p><div class="tiers__track" role="progressbar" aria-label="Progress to cart rewards" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' + Math.round(fill * 100) + '" aria-valuetext="' + money(s) + ' in your bag">' +
      '<span class="tiers__fill" style="width:' + (fill * 100) + '%"></span>';
    tiers.forEach(function (t, i) { h += '<span class="tiers__stop' + (reached(t, s) ? ' is-done' : '') + '" style="left:' + ((i + 1) / n * 100) + '%"></span>'; });
    h += '</div><ol class="tiers__labels" role="list" style="grid-template-columns:repeat(' + n + ',1fr)">';
    tiers.forEach(function (t) {
      var icon = t.product && t.product.image ? '<img src="' + esc(t.product.image) + '" alt="" width="28" height="28" loading="lazy">'
        : t.type === 'shipping' ? TRUCK : '<span class="tiers__pct" aria-hidden="true">%</span>';
      h += '<li class="tiers__label' + (reached(t, s) ? ' is-done' : '') + '">' + icon + '<span><b>' + esc(t.label) + '</b>' + (reached(t, s) ? (s >= t.threshold ? 'Unlocked' : 'On subscriptions') : 'At ' + money(t.threshold)) + '</span></li>';
    });
    return h + '</ol></div>';
  }

  /* ---------------- honest first-order offer countdown ----------------
     Starts only when the offer is claimed (exit-intent email sign-up). The expiry timestamp is stored once in
     localStorage, so a reload never resets it; at zero the code is removed from the cart and the row says so. */
  function offerState() { var o = store.get('hw-offer'); if (!o) return null; o.left = o.expires - Date.now(); return o; }
  function claimOffer() {
    if (offerState()) return;
    var c = CFG.offer || {}; if (!c.code) return;
    store.set('hw-offer', { code: c.code, percent: c.percent, minutes: c.minutes, expires: Date.now() + c.minutes * 60000 });
    update({ discount: c.code }).catch(function () { renderAll(); });
  }
  function clock(ms) { var s = Math.max(0, Math.ceil(ms / 1000)); return Math.floor(s / 60) + ':' + ('0' + s % 60).slice(-2); }
  function offerHtml() {
    var o = offerState(); if (!o || o.dismissed) return '';
    if (o.left > 0) {
      return '<div class="offer"><span>Your ' + o.percent + '% first-order code <strong>' + esc(o.code) + '</strong> is held in your bag for</span>' +
        '<span class="offer__clock" role="timer" aria-label="Time left on your code" data-offer-clock>' + clock(o.left) + '</span>' +
        '<span class="offer__bar"><span data-offer-bar style="width:' + (o.left / (o.minutes * 60000) * 100) + '%"></span></span></div>';
    }
    var ship = tiers.filter(function (t) { return t.type === 'shipping'; })[0];
    return '<div class="offer offer--ended"><span>Your ' + o.percent + '% code has ended.' + (ship ? ' Shipping is still free over ' + money(ship.threshold) + '.' : '') + '</span><button type="button" class="offer__x" data-offer-dismiss aria-label="Dismiss">×</button></div>';
  }
  setInterval(function () {
    var o = offerState(); if (!o || o.dismissed || o.ended) return;
    if (o.left <= 0) {
      o.ended = true; store.set('hw-offer', o); announce('Your ' + o.percent + '% code has ended.');
      update({ discount: '' }).catch(function () { renderAll(); });
      return;
    }
    $$('[data-offer-clock]').forEach(function (el) { el.textContent = clock(o.left); });
    $$('[data-offer-bar]').forEach(function (el) { el.style.width = (o.left / (o.minutes * 60000) * 100) + '%'; });
  }, 1000);

  /* ---------------- roast schedule: cutoff countdown + delivery estimate ---------------- */
  var DAYS = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'];
  var TZ = { 'America/New_York': 'ET', 'America/Chicago': 'CT', 'America/Denver': 'MT', 'America/Los_Angeles': 'PT' };
  var DAY = 864e5, HOUR = 36e5;
  function wallNow(tz) {
    // "Wall clock" time in the roastery's zone, as a UTC timestamp, so day arithmetic ignores the visitor's zone.
    var p = {}; new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' })
      .formatToParts(new Date()).forEach(function (x) { p[x.type] = x.value; });
    return Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second);
  }
  function iso(t) { return new Date(t).toISOString().slice(0, 10); }
  function schedule() {
    if (!SCH.roastDays) return null;
    var roastDays = SCH.roastDays.toLowerCase().split(',').map(function (d) { return d.trim(); });
    var closed = (SCH.closed || '').split(/[\s,]+/).filter(Boolean);
    var now = window.HW_NOW ? window.HW_NOW() : wallNow(SCH.timezone || 'America/New_York'), today = Math.floor(now / DAY) * DAY;
    var open = function (t) { return closed.indexOf(iso(t)) < 0; };
    var business = function (t) { var d = new Date(t).getUTCDay(); return d > 0 && d < 6 && open(t); };
    var addBiz = function (t, n) { while (n > 0) { t += DAY; if (business(t)) n--; } return t; };
    for (var k = 0; k < 60; k++) {
      var roast = today + k * DAY;
      if (roastDays.indexOf(DAYS[new Date(roast).getUTCDay()]) < 0 || !open(roast)) continue;
      var cutoff = roast - DAY + (SCH.cutoffHour || 0) * HOUR;
      if (cutoff <= now) continue;
      var ship = roast + (SCH.shipOffset || 0) * DAY; while (!business(ship)) ship += DAY;
      // later deliveries of a plan: a roast that falls on a closed date moves to the next roast day
      var later = function (t) { for (var j = 0; j < 30 && (roastDays.indexOf(DAYS[new Date(t).getUTCDay()]) < 0 || !open(t)); j++) t += DAY; return t; };
      return { now: now, cutoff: cutoff, roast: roast, ship: ship, later: later, from: addBiz(ship, SCH.transitMin || 2), to: addBiz(ship, Math.max(SCH.transitMax || 5, SCH.transitMin || 2)) };
    }
    return null;
  }
  function fmt(t, o) { var x = { timeZone: 'UTC' }; for (var k in o) x[k] = o[k]; return new Date(t).toLocaleDateString('en-US', x); }
  function weekday(t) { return fmt(t, { weekday: 'long' }); }
  function range(a, b) { var m1 = fmt(a, { month: 'short' }), m2 = fmt(b, { month: 'short' }); return m1 + ' ' + fmt(a, { day: 'numeric' }) + '–' + (m1 === m2 ? '' : m2 + ' ') + fmt(b, { day: 'numeric' }); }
  function hourLabel(t) { var h = new Date(t).getUTCHours(); return (h % 12 || 12) + (h < 12 ? ' am' : ' pm'); }
  function cutoffText(s) {
    var left = s.cutoff - s.now, h = Math.floor(left / HOUR), m = Math.floor(left % HOUR / 6e4);
    var when = left < DAY ? 'Order in <strong>' + (h ? h + 'h ' : '') + m + 'm</strong>'
      : 'Order by <strong>' + fmt(s.cutoff, { weekday: 'short' }) + ' ' + hourLabel(s.cutoff) + ' ' + (TZ[SCH.timezone] || '') + '</strong>';
    return when + ' for ' + weekday(s.roast) + '’s roast. It ships ' + weekday(s.ship) + ', ' + fmt(s.ship, { month: 'short', day: 'numeric' }) + '.';
  }
  function paintSchedule() {
    var s = schedule(); if (!s) return;
    $$('[data-cutoff]').forEach(function (el) { el.innerHTML = cutoffText(s); });
    $$('[data-delivery]').forEach(function (el) { el.textContent = 'Arrives ' + range(s.from, s.to) + ', estimated.'; });
    $$('[data-next-roast]').forEach(function (el) { el.textContent = (fmt(s.roast, { weekday: 'short', month: 'short', day: 'numeric' }) + ' · ships ' + fmt(s.ship, { weekday: 'short' })).replace(/ /g, '\u00a0'); });
    $$('[data-roast-date]').forEach(function (el) { el.textContent = (weekday(s.roast) + ', ' + fmt(s.roast, { month: 'short', day: 'numeric' })).replace(/ /g, '\u00a0'); });
    // the subscribe tile: the next three roasts of a two-week plan, stamped
    $$('[data-promo-dates]').forEach(function (el) {
      el.innerHTML = [0, 1, 2].map(function (i) { return '<span class="stamp"><small>' + (i ? '+' + 2 * i + ' wk' : 'First') + '</small><b>' + fmt(s.later(s.roast + i * 14 * DAY), { weekday: 'short', day: '2-digit', month: 'short' }).replace(',', '') + '</b></span>'; }).join('');
    });
  }
  window.HW_SCHEDULE = schedule;
  paintSchedule(); setInterval(paintSchedule, 60000);
  function etaHtml() {
    var s = schedule(); if (!s) return '';
    return '<div class="eta"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M3 7h11v9H3z"/><path d="M14 10h4l3 3v3h-7"/><circle cx="7" cy="17.5" r="1.6"/><circle cx="17.5" cy="17.5" r="1.6"/></svg>' +
      '<span>' + cutoffText(s) + ' <strong>Arrives ' + range(s.from, s.to) + '</strong>, estimated.</span></div>';
  }

  /* ---------------- cart rendering (drawer + page) ---------------- */
  var subTypes = (CFG.subscribeTypes || '').split(',').map(function (t) { return t.trim(); }).filter(Boolean);
  function offerCard(p, eyebrow) {
    var c = CODES[p.handle];
    return '<div class="addon">' + (c ? '<span class="addon__tile" style="--c:' + esc(c.colour) + '">' : '') + '<img src="' + esc(p.image) + '" alt="" width="56" height="56" loading="lazy">' + (c ? '</span>' : '') + '<span><span class="addon__eyebrow">' + esc(eyebrow) + '</span>' +
      '<span class="addon__title">' + esc(p.title) + '</span></span><button type="button" class="chip-btn" data-add-variant="' + p.variant_id + '" aria-label="Add for ' + money(p.price) + ': ' + esc(p.title) + '">Add for ' + money(p.price) + '</button></div>';
  }
  var shownAddon = null;
  function afterAddHtml() {
    shownAddon = null;
    if (!ui.added) return '';
    // every line the last add put in the bag (a pair adds two): all are named in the stamp, the last one picks the offer
    var added = [].concat(ui.added), lines = added.map(function (id) { return cart.items.filter(function (i) { return String(i.variant_id) === String(id); })[0]; }).filter(Boolean);
    var line = lines[lines.length - 1];
    if (!line) return '';
    var vt = function (l) { return l.variant_title && !/Default Title/.test(l.variant_title) ? l.variant_title : ''; };
    var same = lines.length > 1 && lines.every(function (l) { return vt(l) === vt(line); });
    var named = lines.map(function (l) { return esc(l.product_title) + (same || !vt(l) ? '' : ', ' + esc(vt(l))); }).join(' <span aria-hidden="true">+</span><span class="visually-hidden">and</span> ') + (same && vt(line) ? ', ' + esc(vt(line)) + ' each' : '');
    var aa = CFG.afterAdd || {};
    var ok = function (x) { return x && x.available && !inCart(x.variant_id) && x.product_id !== line.product_id; };
    var kit = /kit/i.test(line.product_title || '') || /pour-over-kit/.test(line.handle || '');
    var pour = !kit && (/pour-over/i.test(line.variant_title || '') || line.product_type === 'Brew Gear');
    var p = pour ? aa.pourover : aa['default'];
    if (!ok(p)) p = [aa.pourover, aa['default']].filter(ok)[0];
    shownAddon = p || null;
    return '<p class="added"><span class="stamp stamp--mini" aria-hidden="true"><b>In the bag</b></span><span><span class="visually-hidden">Added: </span>' + named + '</span></p>' + (p ? offerCard(p, aa.heading || 'Goes with it') : '');
  }
  function gapHtml() {
    var nxt = nextTier(); if (!nxt) return '';
    var need = nxt.threshold - subtotalForTiers();
    var hasKit = cart.items.some(function (i) { return /kit/i.test(i.product_title || ''); });   // the kit already holds filters
    var pool = (CFG.gap || []).filter(function (p) { return p && p.available && p.price > 0 && !inCart(p.variant_id) && (!shownAddon || shownAddon.variant_id !== p.variant_id) && !(hasKit && /filter/i.test(p.title || '')); });
    if (!pool.length) return '';
    var pick = pool.filter(function (p) { return p.price >= need; }).sort(function (a, b) { return a.price - b.price; }).slice(0, 2);
    if (pick.length < 2) pick = pick.concat(pool.filter(function (p) { return pick.indexOf(p) < 0; }).sort(function (a, b) { return b.price - a.price; }).slice(0, 2 - pick.length));
    return '<div class="gap"><p class="gap__title">' + money(need) + ' to go for ' + esc(rewardName(nxt)) + '. These fit:</p>' +
      pick.map(function (p) { return offerCard(p, p.price >= need ? 'Gets you there' : 'Gets you closer'); }).join('') + '</div>';
  }
  function lineHtml(i) {
    var gift = isGift(i);
    var plan = i.selling_plan_allocation && i.selling_plan_allocation.selling_plan;
    var saves = (i.line_level_discount_allocations || []).filter(function (d) { return d.amount > 0; });
    var canSub = CFG.subscribe && !plan && !gift && subTypes.indexOf(i.product_type) >= 0;
    var h = '<li class="line' + (ui.busy[i.key] ? ' is-busy' : '') + '">' +
      '<a href="' + esc(i.url) + '" tabindex="-1" aria-hidden="true"' + (CODES[i.handle] ? ' class="line__tile" style="--c:' + esc(CODES[i.handle].colour) + '"' : '') + '>' + (i.image ? '<img src="' + esc(i.image) + '" alt="" width="72" height="72" loading="lazy">' : '') + '</a><div>' +
      (CODES[i.handle] ? '<span class="code" style="--c:' + esc(CODES[i.handle].colour) + '">' + esc(CODES[i.handle].code) + '</span>' : '') +
      '<a href="' + esc(i.url) + '" class="line__title">' + esc(i.product_title) + '</a>' +
      '<div class="line__meta">' + (i.variant_title && !/Default Title/.test(i.variant_title) ? esc(i.variant_title) : '') + (plan ? '<br>' + esc(plan.name) : '') + '</div>';
    saves.forEach(function (d) { h += '<div class="line__save">' + esc(d.discount_application && d.discount_application.title || 'Saving') + ': −' + money(d.amount) + '</div>'; });
    if (gift) h += '<div class="line__gift">On us while your bag is over ' + (giftTier ? money(giftTier.threshold) : 'the threshold') + '.</div><div class="line__row"><button type="button" class="line__remove" data-remove="' + esc(i.key) + '" data-gift>Remove gift</button></div>';
    else {
      h += '<div class="line__row"><span class="qty" role="group" aria-label="Quantity of ' + esc(i.product_title) + '"><button type="button" data-qty="' + esc(i.key) + '" data-to="' + (i.quantity - 1) + '" aria-label="One less">−</button>' +
        '<span>' + i.quantity + '</span><button type="button" data-qty="' + esc(i.key) + '" data-to="' + (i.quantity + 1) + '" aria-label="One more">+</button></span>' +
        '<button type="button" class="line__remove" data-remove="' + esc(i.key) + '">Remove</button>' +
        (canSub ? '<button type="button" class="line__sub" data-subscribe="' + esc(i.key) + '">Subscribe &amp; save 10%</button>' : '') + '</div>';
    }
    h += '</div><div class="line__price">' + (gift ? 'Free' : money(i.final_line_price) + (i.original_line_price > i.final_line_price ? '<s>' + money(i.original_line_price) + '</s>' : '')) + '</div></li>';
    return h;
  }
  function downsellHtml() {
    var d = ui.downsell; if (!d) return '';
    var btns = '';
    if (d.small) btns += '<button type="button" class="chip-btn" data-add-variant="' + d.small.id + '" data-keep-plan="' + (d.plan || '') + '">The ' + esc(d.smallSize) + ', ' + money(d.plan ? Math.round(d.small.price * 0.9) : d.small.price) + '</button>';
    if (d.sampler) btns += '<button type="button" class="chip-btn" data-add-variant="' + d.sampler.variant_id + '">' + esc(d.sampler.title) + ', ' + money(d.sampler.price) + '</button>';
    return '<li class="downsell" role="status"><span>' + esc(d.text) + '</span><button type="button" class="downsell__x" data-downsell-dismiss aria-label="Dismiss suggestion">×</button><span class="downsell__actions">' + btns + '</span></li>';
  }
  function extrasHtml(mode) {
    var gm = cart.attributes && cart.attributes['Gift message'];
    var label = SCH.noteLabel || 'Order note';
    var h = '<div class="cart-extra">' + etaHtml();
    h += '<details' + (cart.note ? ' open' : '') + '><summary>' + esc(label) + '</summary><label class="visually-hidden" for="CartNote-' + mode + '">' + esc(label) + '</label><textarea id="CartNote-' + mode + '" name="note" data-note>' + esc(cart.note || '') + '</textarea></details>';
    if (SCH.giftMessage) h += '<label class="check"><input type="checkbox" data-gift-toggle' + (gm ? ' checked' : '') + '> This is a gift</label><div data-gift-box' + (gm ? '' : ' hidden') + '><label for="GiftMsg-' + mode + '" class="visually-hidden">Gift message</label><textarea id="GiftMsg-' + mode + '" placeholder="Your message, handwritten on the brew card. No prices on the packing slip." data-gift-message>' + esc(gm || '') + '</textarea></div>';
    return h + '</div>';
  }
  function totalsHtml() {
    var o = offerState(), orig = cart.original_total_price || cart.total_price, items = cart.items_subtotal_price != null ? cart.items_subtotal_price : orig;
    var h = '<div class="totals"><div class="totals__row"><span>Subtotal</span><span>' + money(orig) + '</span></div>';
    if (orig - items > 0) h += '<div class="totals__row totals__row--save"><span>Savings</span><span>−' + money(orig - items) + '</span></div>';
    (cart.cart_level_discount_applications || []).forEach(function (d) { if (d.total_allocated_amount > 0) h += '<div class="totals__row totals__row--save"><span>' + esc(d.title) + '</span><span>−' + money(d.total_allocated_amount) + '</span></div>'; });
    var ship = tiers.filter(function (t) { return t.type === 'shipping'; })[0];
    h += '<div class="totals__row"><span>Shipping</span><span>' + (ship && reached(ship, subtotalForTiers()) ? 'Free' : 'At checkout') + '</span></div>';
    // phones: the drawer's footer folds the breakdown into one line, so the bag lines keep the room
    var saved = orig - cart.total_price;
    h += '<div class="totals__row totals__row--brief"><span>' + (saved > 0 ? 'You save ' + money(saved) : 'Subtotal ' + money(orig)) + '</span><span>Shipping ' + (ship && reached(ship, subtotalForTiers()) ? 'free' : 'at checkout') + '</span></div>';
    h += '<div class="totals__row totals__row--total"><span>Total</span><span>' + money(cart.total_price) + '</span></div>';
    // Only what this shop can do: the renewal line needs a selling plan, the instalments line needs Shop Pay.
    h += '<p class="totals__fine">Taxes at checkout.' + (CFG.hasPlans !== false ? ' Subscriptions renew at the same price.' : '') + (CFG.installments !== false && cart.total_price >= 5000 ? ' Or 4 interest-free payments of ' + money(Math.ceil(cart.total_price / 4)) + ' with Shop Pay.' : '') + '</p>';
    var code = o && o.left > 0 ? o.code : '';
    return h + '<button type="submit" name="checkout" class="button button--accent button--full" data-checkout' + (code ? ' data-code="' + esc(code) + '"' : '') + '>Check out · ' + money(cart.total_price) + '</button></div>';
  }
  function linesHtml() {
    var all = cart.items.filter(function (i) { return !isGift(i); }).concat(cart.items.filter(isGift));
    var out = [];
    all.forEach(function (i, n) { out.push(lineHtml(i)); if (ui.downsell && ui.downsell.after === n) out.push(downsellHtml()); });
    if (ui.downsell && (ui.downsell.after < 0 || ui.downsell.after >= all.length)) out[ui.downsell.after < 0 ? 'unshift' : 'push'](downsellHtml());
    return out.length ? '<ul class="lines" role="list">' + out.join('') + '</ul>' : '';
  }
  function lineupHtml() {
    // The season's coffees as five small bags on their colours: an empty bag is one tap from any of them.
    var h = Object.keys(CODES).filter(function (k) { return CODES[k].image && CODES[k].url; }).map(function (k) {
      var c = CODES[k];
      return '<li><a href="' + esc(c.url) + '" aria-label="' + esc(c.code + ', ' + c.title) + '"><span class="lineup__tile" style="--c:' + esc(c.colour) + '"><img src="' + esc(c.image) + '" alt="" width="64" height="80" loading="lazy"></span><span class="code" style="--c:' + esc(c.colour) + '">' + esc(c.code) + '</span></a></li>';
    }).join('');
    return h ? '<ul class="lineup" role="list">' + h + '</ul>' : '';
  }
  function render(root) {
    var mode = root.getAttribute('data-mode');
    root.classList.add('is-rendered');
    var notice = ui.notice ? '<p class="notice" role="status">' + esc(ui.notice) + '</p>' : '';
    var foot = mode === 'drawer' && root.parentNode ? root.parentNode.querySelector('[data-drawer-foot]') : null;
    if (foot) foot.innerHTML = cart.item_count ? totalsHtml() : '';
    if (!cart.item_count) {
      root.innerHTML = '<div class="cart-ui-empty">' + offerHtml() + linesHtml() + '<div class="cart-empty"><p class="muted">Your bag is empty. Freshly roasted coffee is two clicks away.</p>' + lineupHtml() + '<a class="button" href="' + esc(R.all_coffee || R.root_url || '/') + '">Shop the coffee</a><p class="cart-empty__sub"><a class="text-link" href="' + esc((R.root_url || '/') + '#subscribe') + '">Or build a subscription, 10% off every bag <span class="arrow" aria-hidden="true">&rarr;</span></a></p></div></div>';
      return;
    }
    if (mode === 'page') {
      var ex = $('.cart-page__express');
      root.innerHTML = '<div class="cart-ui"><div>' + offerHtml() + tiersHtml() + linesHtml() + notice + gapHtml() + '</div><aside class="cart-ui__aside">' + extrasHtml(mode) + totalsHtml() + '<div data-express></div></aside></div>';
      if (ex) $('[data-express]', root).appendChild(ex);
    } else {
      root.innerHTML = offerHtml() + tiersHtml() + afterAddHtml() + linesHtml() + notice + gapHtml() + extrasHtml(mode) + (foot ? '' : totalsHtml());
    }
  }
  function renderAll() {
    // Re-rendering replaces the buttons; keep keyboard focus where it was (or on the cart itself).
    var a = document.activeElement, root = a && a.closest && a.closest('[data-cart-root]'), sel = null;
    if (root && a.getAttribute('data-qty')) sel = '[data-qty="' + a.getAttribute('data-qty') + '"][aria-label="' + a.getAttribute('aria-label') + '"]';
    $$('[data-cart-root]').forEach(render);
    if (root && !root.contains(document.activeElement)) {
      var back = sel && $(sel, root);
      if (back) back.focus(); else { var panel = root.closest('.drawer__panel'); (panel || root).focus({ preventScroll: true }); }
    }
  }

  /* ---------------- drawer ---------------- */
  var drawer = document.getElementById('CartDrawer'), lastFocus = null;
  var onCartPage = !!$('[data-cart-root][data-mode="page"]');
  function openDrawer() {
    if (onCartPage || !drawer) { renderAll(); return; }
    if (drawer.hidden) lastFocus = document.activeElement;
    renderAll();
    if (drawer.hidden) lockPage(); drawer.hidden = false; drawer.classList.add('is-open');
    $('.drawer__panel', drawer).focus({ preventScroll: true });
  }
  function closeDrawer() {
    if (!drawer || drawer.hidden) return;
    drawer.hidden = true; drawer.classList.remove('is-open'); unlockPage(); ui.added = null; ui.notice = ''; ui.downsell = null;
    if (lastFocus && lastFocus.focus) lastFocus.focus({ preventScroll: true });
  }
  window.HW = { open: openDrawer, close: closeDrawer, add: add, refresh: refresh, claimOffer: claimOffer, money: money, schedule: schedule, stamp: function (b) { return stampHit(b); } };
  if (drawer) {
    drawer.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.preventDefault(); closeDrawer(); return; }
      if (e.key !== 'Tab') return;
      var f = $$('a[href], button:not([disabled]), textarea, input, select, summary', drawer).filter(function (el) { return el.offsetParent !== null; });
      if (!f.length) return;
      if (e.shiftKey && (document.activeElement === f[0] || document.activeElement === $('.drawer__panel', drawer))) { e.preventDefault(); f[f.length - 1].focus(); }
      else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
    });
    $$('[data-drawer-close]', drawer).forEach(function (b) { b.addEventListener('click', closeDrawer); });
    $$('a[href]').forEach(function (a) {
      if (a.querySelector('[data-cart-count]')) a.addEventListener('click', function (e) { if (onCartPage) return; e.preventDefault(); openDrawer(); });
    });
  }
  setCount();
  if (onCartPage) renderAll();
  if (cart.item_count) syncGift().then(function () { if (onCartPage) renderAll(); });

  // Add-to-bag feedback: the roast stamp lands on the button that was pressed, then the bag opens.
  var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function stampHit(btn) {
    if (!btn || !btn.appendChild || btn.querySelector('.stamp--hit')) return Promise.resolve();
    var s = schedule(), el = document.createElement('span');
    el.className = 'stamp stamp--hit'; el.setAttribute('aria-hidden', 'true');
    el.innerHTML = '<small>' + (s ? 'Roasts ' + fmt(s.roast, { weekday: 'short', month: 'short', day: 'numeric' }) : 'Roasted to order') + '</small><b>In the bag</b>';
    btn.disabled = false; btn.classList.add('is-stamped'); btn.appendChild(el);
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); btn.classList.remove('is-stamped'); }, 1500);
    return new Promise(function (done) { setTimeout(done, calm ? 320 : 560); });
  }
  // Adds from anywhere (product form, bundles, pairs, gap fillers, downsell, exit offer)
  function addAndShow(items, opts) {
    return add(items).then(function () {
      if (opts && opts.highlight) ui.added = items.map(function (x) { return x.id; });
      announce('Added to your bag. ' + cart.item_count + (cart.item_count === 1 ? ' item, ' : ' items, ') + money(cart.total_price) + '.');
      if (opts && opts.silent) { renderAll(); return; }
      return stampHit(opts && opts.from).then(openDrawer);
    }).catch(function (err) { toast(err.message); renderAll(); });
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-quick-add],[data-add-variant],[data-qty],[data-remove],[data-subscribe],[data-downsell-dismiss],[data-offer-dismiss],[data-checkout]');
    if (!t) return;
    if (t.hasAttribute('data-quick-add')) { e.preventDefault(); t.disabled = true; addAndShow([{ id: +t.getAttribute('data-quick-add'), quantity: 1 }], { highlight: true, from: t }).then(function () { t.disabled = false; }); return; }
    if (t.hasAttribute('data-add-variant')) {
      var item = { id: +t.getAttribute('data-add-variant'), quantity: 1 }, plan = t.getAttribute('data-keep-plan');
      if (plan) item.selling_plan = +plan;
      t.disabled = true; ui.downsell = null; addAndShow([item], { silent: true }); return;
    }
    if (t.hasAttribute('data-downsell-dismiss')) { ui.downsell = null; renderAll(); var rt = $('[data-cart-root] .line__title'); if (rt) rt.focus(); return; }
    if (t.hasAttribute('data-offer-dismiss')) { var o = store.get('hw-offer'); o.dismissed = true; store.set('hw-offer', o); renderAll(); return; }
    if (t.hasAttribute('data-checkout')) {
      if (window.HW_PREVIEW) { e.preventDefault(); toast('Checkout is turned off in this preview.'); return; }
      var code = t.getAttribute('data-code');
      if (code || !t.form) { e.preventDefault(); location.href = '/checkout' + (code ? '?discount=' + encodeURIComponent(code) : ''); }
      return;
    }
    var key = t.getAttribute('data-qty') || t.getAttribute('data-remove') || t.getAttribute('data-subscribe');
    var line = cart.items.filter(function (i) { return i.key === key; })[0]; if (!line) return;
    if (t.hasAttribute('data-subscribe')) {
      ui.busy[key] = true; renderAll();
      productJs(line.handle).then(function (p) {
        var plan = p.selling_plan_groups && p.selling_plan_groups[0] && p.selling_plan_groups[0].selling_plans[0];
        if (!plan) throw new Error('This coffee has no subscription yet.');
        delete ui.busy[key];
        return change({ id: key, quantity: line.quantity, selling_plan: plan.id }).then(function () { announce(line.product_title + ' is now a subscription, ' + plan.name + '.'); });
      }).catch(function (err) { delete ui.busy[key]; toast(err.message); renderAll(); });
      return;
    }
    var to = t.hasAttribute('data-remove') ? 0 : Math.max(0, +t.getAttribute('data-to'));
    if (t.hasAttribute('data-gift')) store.set('hw-gift-declined', true, true);
    var order = cart.items.filter(function (i) { return !isGift(i); }).concat(cart.items.filter(isGift));
    var pos = order.indexOf(line);
    ui.busy[key] = true; ui.notice = ''; renderAll();
    change({ id: key, quantity: to }).then(function () {
      delete ui.busy[key];
      if (to === 0) { announce(line.product_title + ' removed from your bag.'); buildDownsell(line, pos); }
      else renderAll();
    }).catch(function (err) { delete ui.busy[key]; toast(err.message); renderAll(); });
  });

  /* removal downsell: 2 lb -> the 12 oz of the same coffee (same grind, same plan) or the sampler; 12 oz -> the sampler */
  function buildDownsell(line, pos) {
    var cfg = CFG.downsell || {}, sampler = cfg.product && cfg.product.available && !inCart(cfg.product.variant_id) ? cfg.product : null;
    if (isGift(line) || subTypes.indexOf(line.product_type) < 0) { renderAll(); return; }
    var size = (line.variant_options || [])[0];
    var plan = line.selling_plan_allocation && line.selling_plan_allocation.selling_plan;
    var show = function (small) {
      if (!small && !sampler) { renderAll(); return; }
      ui.downsell = { after: pos - 1, small: small, smallSize: cfg.smallSize, sampler: sampler, plan: plan ? plan.id : '',
        text: small ? 'Two pounds a lot to get through? Try the ' + cfg.smallSize + ' instead.' : 'Not ready for a full bag? Taste three coffees instead.' };
      renderAll(); announce(ui.downsell.text);
    };
    if (size === cfg.largeSize && cfg.smallSize) {
      productJs(line.handle).then(function (p) {
        var rest = line.variant_options.slice(1).join(' / ');
        show(p.variants.filter(function (x) { return x.option1 === cfg.smallSize && x.available && x.options.slice(1).join(' / ') === rest; })[0] || null);
      }).catch(function () { show(null); });
      return;
    }
    show(null);
  }

  // note + gift message (debounced to /cart/update.js)
  var noteTimer;
  document.addEventListener('input', function (e) {
    var t = e.target;
    if (!t.matches('[data-note],[data-gift-message]')) return;
    clearTimeout(noteTimer);
    noteTimer = setTimeout(function () {
      var body = t.hasAttribute('data-note') ? { note: t.value } : { attributes: { 'Gift message': t.value } };
      api(R.cart_update_url + '.js', body).then(function (c) { cart = c; });
    }, 500);
  });
  document.addEventListener('change', function (e) {
    var t = e.target; if (!t.matches('[data-gift-toggle]')) return;
    var box = t.closest('.cart-extra').querySelector('[data-gift-box]'); box.hidden = !t.checked;
    if (t.checked) box.querySelector('textarea').focus();
    else api(R.cart_update_url + '.js', { attributes: { 'Gift message': '' } }).then(function (c) { cart = c; });
  });

  /* ---------------- product form ---------------- */
  $$('[data-product-form]').forEach(function (form) {
    var variants = json(form.querySelector('[data-variants]')) || [];
    var low = json(form.querySelector('[data-low-stock]')) || {};
    var idInput = form.querySelector('input[name="id"]');
    var planInput = form.querySelector('input[name="selling_plan"]');
    var priceEl = document.querySelector('[data-price]');
    var btn = form.querySelector('[type="submit"]');
    var tip = form.querySelector('[data-size-tip]'), stock = form.querySelector('[data-stock]');
    var discount = Number(form.getAttribute('data-plan-discount') || 0);
    var sticky = document.querySelector('[data-sticky-atc]');
    var gallery = document.querySelector('[data-gallery]'), grouped = gallery ? $$('[data-media-variant]', gallery) : [];
    function ounces(s) { var m = /([\d.]+)\s*(oz|lb)/i.exec(s || ''); return m ? +m[1] * (m[2].toLowerCase() === 'lb' ? 16 : 1) : 0; }
    function current() {
      var opts = $$('fieldset[data-option] input:checked', form).map(function (i) { return i.value; });
      // a product with no option pickers (one default variant, or a single-value option): the form's own variant
      if (!opts.length) return variants.filter(function (v) { return String(v.id) === idInput.value; })[0] || variants[0];
      return variants.filter(function (v) { return v.options.every(function (o, i) { return o === opts[i]; }); })[0];
    }
    function sync() {
      var v = current(); if (!v) { btn.disabled = true; btn.textContent = 'Unavailable'; return; }
      if (idInput.value !== String(v.id)) { idInput.value = v.id; idInput.dispatchEvent(new Event('change')); }
      var cap = document.querySelector('[data-stagecap]');
      if (cap && ounces(v.options[0])) cap.textContent = cap.getAttribute('data-stagecap') + ' · ' + v.options[0] + ' · roasted to order';
      var bags = gallery ? $$('[data-bag-size]', gallery) : [];
      if (bags.length > 1) bags.forEach(function (el) { var on = el.getAttribute('data-bag-size') === (v.options[0] === '2 lb' ? '2 lb' : '12 oz'); if (on) el.loading = 'eager'; el.classList.toggle('is-off', !on); });
      if (grouped.length && grouped.some(function (el) { return el.hidden === (el.getAttribute('data-media-variant') === String(v.id)); })) {
        grouped.forEach(function (el) { el.hidden = el.getAttribute('data-media-variant') !== String(v.id); });
        if (gallery) gallery.scrollLeft = 0;
      }
      var sub = form.querySelector('input[name="purchase_type"]:checked');
      var isSub = sub && sub.value === 'subscription';
      if (planInput) { var sel = form.querySelector('[data-plan-select]'); planInput.value = isSub && sel ? sel.value : ''; }
      var price = isSub ? Math.round(v.price * (100 - discount) / 100) : v.price;
      if (priceEl) priceEl.innerHTML = money(price) + (isSub ? ' <s>' + money(v.price) + '</s>' : (v.compare_at_price > v.price ? ' <s>' + money(v.compare_at_price) + '</s>' : ''));
      $$('[data-sub-price]').forEach(function (el) { el.textContent = money(Math.round(v.price * (100 - discount) / 100)); });
      $$('[data-once-price]').forEach(function (el) { el.textContent = money(v.price); });
      btn.disabled = !v.available; btn.textContent = v.available ? (isSub ? 'Start subscription' : 'Add to bag') : 'Sold out';
      if (sticky) { $('[data-sticky-price]', sticky).textContent = money(price); var sb = $('[data-sticky-button]', sticky); sb.textContent = btn.textContent; sb.disabled = btn.disabled; }
      if (stock) { var q = low[v.id]; stock.hidden = !q; stock.textContent = q ? 'Only ' + q + ' left of the ' + (product_has_sizes() ? v.options[0] + ' ' : '') + 'from this lot.' : ''; }
      if (tip) {
        var oz = ounces(v.options[0]);
        var bigger = variants.filter(function (x) { return x.available && ounces(x.options[0]) > oz && x.options.slice(1).join() === v.options.slice(1).join(); })
          .sort(function (a, b) { return a.price / ounces(a.options[0]) - b.price / ounces(b.options[0]); })[0];
        var save = bigger && oz ? Math.round((1 - (bigger.price / ounces(bigger.options[0])) / (v.price / oz)) * 100) : 0;
        tip.hidden = save < 3;
        tip.innerHTML = save >= 3 ? 'The <button type="button" data-size-to="' + esc(bigger.options[0]) + '">' + esc(bigger.options[0]) + ' bag</button> works out ' + save + '% cheaper per ounce.' : '';
      }
    }
    function product_has_sizes() { return variants.some(function (v) { return ounces(v.options[0]) > 0; }); }
    form.addEventListener('change', function (e) { if (e.target !== idInput) sync(); }); sync();
    if (tip) tip.addEventListener('click', function (e) {
      var b = e.target.closest('[data-size-to]'); if (!b) return;
      var val = b.getAttribute('data-size-to');
      var r = $$('fieldset[data-option] input', form).filter(function (i) { return i.value === val; })[0];
      if (r) { r.checked = true; sync(); r.focus(); }
    });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var item = { id: Number(idInput.value), quantity: 1 };
      if (planInput && planInput.value) item.selling_plan = Number(planInput.value);
      var from = form._from || btn; form._from = null;
      btn.disabled = true;
      addAndShow([item], { highlight: true, from: from }).then(function () { btn.disabled = false; });
    });
    if (sticky) {
      // Shown once the main button has scrolled above the viewport (a jump past it never crosses an IO threshold, so check on scroll).
      $('[data-sticky-button]', sticky).addEventListener('click', function (e) { form._from = e.currentTarget; if (form.requestSubmit) form.requestSubmit(btn); else btn.click(); });
      var ticking = false;
      var bundleEl = document.querySelector('[data-bundle]'), bundleOn = false;
      if (bundleEl && 'IntersectionObserver' in window) new IntersectionObserver(function (en) { bundleOn = en[0].isIntersecting; check(); }).observe(bundleEl);
      var check = function () { ticking = false; var past = btn.getBoundingClientRect().bottom < 0 && !bundleOn; if (sticky.hidden === past) sticky.hidden = !past; };
      window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(check); } }, { passive: true });
      check();
    }
  });

  // Pairs with: no curated list -> Shopify complementary recommendations (Section Rendering API)
  $$('[data-recs-url]').forEach(function (el) {
    var box = el.closest('.pairs');
    var load = function () {
      fetch(el.getAttribute('data-recs-url')).then(function (r) { return r.text(); }).then(function (html) {
        var d = document.createElement('div'); d.innerHTML = html; var list = d.querySelector('.pairs__list');
        if (list) el.replaceWith(list); else box.remove();
      }).catch(function () { box.remove(); });
    };
    if ('IntersectionObserver' in window) { var io = new IntersectionObserver(function (en) { if (en[0].isIntersecting) { io.disconnect(); load(); } }, { rootMargin: '300px' }); io.observe(box); } else load();
  });

  // Two-bag bundle
  $$('[data-bundle]').forEach(function (form) {
    var coffees = json(form.querySelector('[data-bundle-coffees]')) || [];
    var pct = Number(form.getAttribute('data-percent') || 0);
    var second = $('[data-bundle-second]', form), grind = $('[data-bundle-grind]', form);
    var firstId = Number($('[data-bundle-first]', form).value);
    var first = coffees.filter(function (c) { return c.id === firstId; })[0];
    function pick() {
      var other = coffees.filter(function (c) { return c.id === Number(second.value); })[0];
      return { other: other, a: first && first.variants[grind.value], b: other && other.variants[grind.value] };
    }
    function sync() {
      var p = pick(); if (!p.a || !p.b) return;
      var sum = p.a.price + p.b.price, off = Math.round(sum * pct / 100);
      $('[data-bundle-total]', form).textContent = money(sum - off);
      $('[data-bundle-compare]', form).textContent = off ? money(sum) : '';
      $('[data-bundle-save]', form).textContent = off ? 'Save ' + money(off) : '';
      var tile = $('[data-bundle-image]', form), img = tile && $('img', tile);
      if (tile && p.other.colour) tile.style.setProperty('--c', p.other.colour);
      if (img && p.other.image && img.getAttribute('src') !== p.other.image) { img.removeAttribute('srcset'); img.src = p.other.image; }
    }
    form.addEventListener('change', sync); sync();
    form.addEventListener('submit', function (e) {
      e.preventDefault(); var p = pick(); if (!p.a || !p.b) return;
      var b = form.querySelector('[type="submit"]'); b.disabled = true;
      addAndShow([{ id: p.a.id, quantity: 1 }, { id: p.b.id, quantity: 1 }], { highlight: true, from: b }).then(function () { b.disabled = false; });
    });
  });

  // Predictive search: Shopify's /search/suggest.json, shown as you type; Enter or "See all" goes to the full search page
  var sd = $('[data-search]');
  if (sd && sd.showModal) {
    var sIn = $('#SearchInput', sd), sList = $('[data-search-results]', sd), sStat = $('[data-search-status]', sd), sHint = $('[data-search-hint]', sd);
    var sOpen = function (e) { if (e) e.preventDefault(); if (sd.open) return; var nav = document.querySelector('.header__nav.is-open'); if (nav) toggle && toggle.click(); lockPage(); sd.showModal(); sIn.focus(); };
    var sClose = function () { if (sd.open) sd.close(); };
    $$('[data-search-open]').forEach(function (a) { a.addEventListener('click', sOpen); });
    $('[data-search-close]', sd).addEventListener('click', sClose);
    sd.addEventListener('close', unlockPage);
    sd.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.preventDefault(); sClose(); } });
    sd.addEventListener('click', function (e) { if (e.target === sd) sClose(); });
    var sTimer = 0, sSeq = 0;
    var sTag = function (p, k) { var t = (p.tags || []).filter(function (x) { return x.indexOf(k) === 0; })[0]; return t ? t.slice(k.length) : ''; };
    var sRender = function (q, products) {
      sHint.hidden = !!q;
      if (!q) { sList.innerHTML = ''; sStat.textContent = ''; return; }
      if (!products.length) { sList.innerHTML = '<li class="search__empty">Nothing on the roaster matches \u201c' + esc(q) + '\u201d. Try a tasting note, like chocolate.</li>'; sStat.textContent = 'No results'; return; }
      sList.innerHTML = products.map(function (p) {
        var code = sTag(p, 'Code: '), col = sTag(p, 'Colour: '), img = p.image || (p.featured_image && p.featured_image.url) || '';
        var notes = (p.tags || []).filter(function (t) { return t.indexOf('Note: ') === 0; }).map(function (t) { return t.slice(6); }).join(', ');
        return '<li><a href="' + esc(p.url) + '"><span class="search__thumb' + (code ? '' : ' search__thumb--photo') + '"' + (col ? ' style="--c:' + esc(col) + '"' : '') + '>' + (img ? '<img src="' + esc(img) + '" alt="" width="64" height="64" loading="lazy">' : '') + '</span>' +
          '<span><span class="search__title">' + (code ? '<span class="code" style="--c:' + esc(col) + '">' + esc(code) + '</span> ' : '') + esc(p.title) + '</span><span class="search__meta">' + esc(notes || p.type || '') + '</span></span>' +
          '<span class="search__price">' + money(Math.round(parseFloat(p.price) * 100)) + '</span></a></li>';
      }).join('');
      sStat.textContent = products.length + (products.length === 1 ? ' result' : ' results');
    };
    var sRun = function () {
      var q = sIn.value.trim(), seq = ++sSeq;
      if (!q) return sRender('', []);
      fetch((R.predictive_search_url || '/search/suggest') + '.json?q=' + encodeURIComponent(q) + '&resources[type]=product&resources[limit]=6&resources[options][fields]=title,product_type,tag,variants.title')
        .then(function (r) { return r.json(); }).then(function (d) { if (seq === sSeq) sRender(q, (d.resources && d.resources.results && d.resources.results.products) || []); })
        .catch(function () { if (seq === sSeq) sRender(q, []); });
    };
    sIn.addEventListener('input', function () { clearTimeout(sTimer); sTimer = setTimeout(sRun, 140); });
    $$('[data-search-try]', sd).forEach(function (b) { b.addEventListener('click', function () { sIn.value = b.textContent; sRun(); sIn.focus(); }); });
    $('[data-search-form]', sd).addEventListener('submit', function (e) { if (window.HW_PREVIEW) { e.preventDefault(); sRun(); } });
  }

  // Coffee cards: the open-bag photo is fetched on the first hover with a mouse, decoded, then crossfades over the bag (CSS)
  document.addEventListener('pointerover', function (e) {
    if (e.pointerType !== 'mouse') return;
    var card = e.target.closest && e.target.closest('.card--bag'), im = card && card.querySelector('.card__open[data-hover-src]');
    if (!im) return;
    im.srcset = im.getAttribute('data-hover-srcset'); im.src = im.getAttribute('data-hover-src'); im.removeAttribute('data-hover-src');
    (im.decode ? im.decode() : Promise.resolve()).then(function () { im.classList.add('is-ready'); }, function () {});
  }, { passive: true });

  // Pour-over kit: choosing the coffee crossfades the photo to that coffee's pour-over and the inset to its kit box (both decoded
  // before they show), colours the choice and names the bag in the list. The other photos are fetched on first hover or focus.
  $$('[data-kit]').forEach(function (root) {
    var form = $('[data-kit-form]', root); if (!form) return;
    var frame = $('[data-kit-photo]', root), inset = $('[data-kit-box]', root), bagLi = $('[data-kit-bag]', root);
    var sizeOf = function (box) { var im = box && box.querySelector('img'); return im ? im.getAttribute('sizes') : ''; };
    var sz = { photo: sizeOf(frame), box: sizeOf(inset) };
    var make = function (src, set, sizes, alt) { var im = new Image(); if (set) { im.sizes = sizes; im.srcset = set; } im.src = src; im.alt = alt || ''; return im; };
    var warmed = false;
    var warm = function () {
      if (warmed) return; warmed = true;
      $$('input[name="id"]', form).forEach(function (r) { if (frame && r.dataset.photo) make(r.dataset.photo, r.dataset.photoSet, sz.photo); if (inset && r.dataset.box) make(r.dataset.box, r.dataset.boxSet, sz.box); });
    };
    form.addEventListener('pointerenter', warm); form.addEventListener('focusin', warm); form.addEventListener('touchstart', warm, { passive: true });
    var swap = function (box, src, set, sizes, alt) {
      if (!box || !src || box._src === src) return;
      box._src = src;
      var im = make(src, set, sizes, alt); im.className = 'is-entering';
      var show = function () {
        if (box._src !== src) return;
        box.appendChild(im);
        requestAnimationFrame(function () { requestAnimationFrame(function () { im.classList.remove('is-entering'); }); });
        setTimeout(function () { if (box._src === src) $$('img', box).forEach(function (x) { if (x !== im) x.remove(); }); }, 450);
      };
      (im.decode ? im.decode() : Promise.resolve()).then(show, show);
    };
    form.addEventListener('change', function (e) {
      var r = e.target; if (r.name !== 'id' || !r.checked) return;
      swap(frame, r.dataset.photo, r.dataset.photoSet, sz.photo, r.dataset.photoAlt);
      swap(inset, r.dataset.box, r.dataset.boxSet, sz.box, r.dataset.boxAlt);
      if (r.dataset.colour) root.style.setProperty('--c', r.dataset.colour);
      if (bagLi && r.dataset.code) bagLi.textContent = bagLi.getAttribute('data-kit-bag').replace('your choice', r.dataset.code + ' ' + r.dataset.name);
    });
  });

  // Pour-over kit bundle
  $$('[data-kit-form]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var picked = form.querySelector('input[name="id"]:checked'); if (!picked) return;
      addAndShow([{ id: Number(picked.value), quantity: 1 }], { highlight: true, from: form.querySelector('[type="submit"]') });
    });
  });

  // Recently viewed
  var card = json('HWProductCard');
  var seen = (store.get('hw-recent') || []).filter(function (p) { return p && p.handle; });
  var strip = $('[data-recently]');
  if (strip) {
    var show = seen.filter(function (p) { return !card || p.handle !== card.handle; }).slice(0, +strip.getAttribute('data-limit') || 4);
    if (show.length > 1) {
      $('[data-recently-list]', strip).innerHTML = show.map(function (p) {
        return '<li><a href="' + esc(p.url) + '"><img src="' + esc(p.image) + '" alt="" width="72" height="72" loading="lazy"><span>' + esc(p.title) + '<small>' + (p.varies ? 'From ' : '') + money(p.price) + '</small></span></a></li>';
      }).join('');
      strip.hidden = false;
    }
  }
  if (card) store.set('hw-recent', [card].concat(seen.filter(function (p) { return p.handle !== card.handle; })).slice(0, 8));

  // Exit intent: desktop only, once per session, never after the offer is claimed
  var exit = $('[data-exit-offer]');
  if (exit && exit.showModal) {
    var showClaimed = function () { claimOffer(); exit.classList.add('is-claimed'); $('[data-exit-claimed]', exit).hidden = false; $('#ExitOfferTitle', exit).textContent = 'Thank you. Your code is ready.'; };
    if (/customer_posted=true/.test(location.search) && store.get('hw-offer-pending', true)) { store.set('hw-offer-pending', false, true); showClaimed(); exit.showModal(); }
    var desktop = window.matchMedia('(hover: hover) and (pointer: fine) and (min-width: 990px)');
    var armedAt = Date.now() + (+exit.getAttribute('data-delay') || 0) * 1000;
    var onOut = function (e) {
      if (e.relatedTarget || e.clientY > 0 || Date.now() < armedAt || !desktop.matches) return;
      if (store.get('hw-exit-shown', true) || store.get('hw-offer') || (drawer && !drawer.hidden) || exit.open) return;
      store.set('hw-exit-shown', true, true); document.removeEventListener('mouseout', onOut);
      exit.showModal();
    };
    document.addEventListener('mouseout', onOut);
    $$('[data-exit-close]', exit).forEach(function (b) { b.addEventListener('click', function () { exit.close(); if (b.hasAttribute('data-open-cart')) openDrawer(); }); });
    exit.addEventListener('click', function (e) { if (e.target === exit) exit.close(); });
    var showModal = exit.showModal.bind(exit); exit.showModal = function () { if (!exit.open) lockPage(); showModal(); };
    exit.addEventListener('close', unlockPage);
    var ef = $('form', exit);
    if (ef) ef.addEventListener('submit', function (e) {
      store.set('hw-offer-pending', true, true);
      if (window.HW_PREVIEW) { e.preventDefault(); store.set('hw-offer-pending', false, true); showClaimed(); $('[data-exit-claimed] button', exit).focus(); }
    });
  }

  // Mobile menu
  var toggle = document.querySelector('.header__menu-toggle');
  if (toggle) {
    var navEl = document.querySelector('.header__nav');
    var setMenu = function (open) { if (open === navEl.classList.contains('is-open')) return; navEl.classList.toggle('is-open', open); toggle.setAttribute('aria-expanded', open); if (open) lockPage(); else unlockPage(); };
    toggle.addEventListener('click', function () { setMenu(!navEl.classList.contains('is-open')); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && navEl.classList.contains('is-open')) { setMenu(false); toggle.focus(); } });
    window.addEventListener('resize', function () { if (window.innerWidth > 989) setMenu(false); });
  }

  // Header: condenses once the page has moved on. On the home page that is when the hero sequence lets go (it is laid out against the full bar).
  var bar = document.querySelector('.section-header');
  if (bar) {
    var track = document.querySelector('.reel-on .reel__track'), barTick = false;
    var setBar = function () {
      barTick = false;
      document.documentElement.classList.toggle('is-condensed', track ? track.getBoundingClientRect().bottom < window.innerHeight - 2 : window.scrollY > 120);
    };
    window.addEventListener('scroll', function () { if (!barTick) { barTick = true; requestAnimationFrame(setBar); } }, { passive: true });
    setBar();
  }

  // Product page: the info column is taller than a screen, so it sticks by its bottom edge. It scrolls with the page until the
  // buy box and everything under it has been seen, and only then waits for the gallery.
  var info = document.querySelector('[data-product-info]'), gal = document.querySelector('[data-gallery]');
  if (info && 'ResizeObserver' in window) {
    var setInfoTop = function () {
      info.style.setProperty('--info-top', Math.min(88, window.innerHeight - info.offsetHeight - 24) + 'px');
      if (gal) gal.style.setProperty('--gal-top', Math.min(88, window.innerHeight - gal.offsetHeight - 24) + 'px');
    };
    var ro = new ResizeObserver(setInfoTop); ro.observe(info); if (gal) ro.observe(gal); window.addEventListener('resize', setInfoTop);
  }

  // Label anatomy: the roast codes switch the label; the pins stay put because every label shares one layout.
  $$('[data-anatomy]').forEach(function (root) {
    var tabs = $$('[data-anatomy-tab]', root), imgs = $$('[data-anatomy-img]', root), name = $('[data-anatomy-name]', root);
    tabs.forEach(function (tab, i) {
      tab.addEventListener('click', function () {
        tabs.forEach(function (x, j) { x.setAttribute('aria-pressed', j === i ? 'true' : 'false'); });
        imgs.forEach(function (im, j) { im.classList.toggle('is-on', j === i); });
        root.style.setProperty('--c', getComputedStyle(tab).getPropertyValue('--c'));
        if (name) name.textContent = tab.getAttribute('data-caption') || '';
      });
    });
  });

  // Reveal on scroll: siblings stagger through --i; images unmask with data-reveal-img
  $$('[data-stagger]').forEach(function (g) { Array.prototype.forEach.call(g.children, function (c, i) { c.style.setProperty('--i', i % 6); }); });
  var els = document.querySelectorAll('[data-reveal], [data-reveal-img], [data-draw]');
  // A fully clipped image is never lazy-loaded by the browser (it does not intersect), so a [data-reveal-img] photo would only be
  // requested once its unmask had started. Fetch it well ahead of the viewport instead, and unmask only once it has decoded.
  var masked = $$('[data-reveal-img]').filter(function (el) { var im = el.querySelector('img[loading="lazy"]'); return im && !im.complete; });
  var decoded = function (el) {
    var im = el.querySelector('img'); if (!im || (im.complete && im.naturalWidth)) return Promise.resolve();
    im.loading = 'eager';
    var wait = im.decode ? im.decode() : new Promise(function (r) { im.addEventListener('load', r, { once: true }); im.addEventListener('error', r, { once: true }); });
    return Promise.race([wait.catch(function () {}), new Promise(function (r) { setTimeout(r, 1200); })]);
  };
  if ('IntersectionObserver' in window) {
    var pio = new IntersectionObserver(function (en) { en.forEach(function (x) { if (x.isIntersecting) { var im = x.target.querySelector('img'); if (im) im.loading = 'eager'; pio.unobserve(x.target); } }); }, { rootMargin: '2400px 0px' });
    masked.forEach(function (el) { pio.observe(el); });
    var rio = new IntersectionObserver(function (en) {
      en.forEach(function (x) {
        if (!x.isIntersecting) return; rio.unobserve(x.target);
        if (x.target.hasAttribute('data-reveal-img')) decoded(x.target).then(function () { x.target.classList.add('is-in'); });
        else x.target.classList.add('is-in');
      });
    }, { rootMargin: '0px 0px -6% 0px' });
    els.forEach(function (el) { rio.observe(el); });
  } else els.forEach(function (el) { el.classList.add('is-in'); });
  /* ---------------- hero reel: three beats driven by scroll (see sections/hero-reel.liquid) ---------------- */
  (function () {
    var R = document.querySelector('[data-reel]'); if (!R) return;
    var motion = document.documentElement.classList.contains('reel-on');
    var video = R.querySelector('[data-reel-video]');
    function startVideo() {
      if (!video || !motion || video.src) return;
      var small = window.innerWidth < 750, src = small ? (video.getAttribute('data-src-mobile') || video.getAttribute('data-src')) : video.getAttribute('data-src');
      if (!src) return;
      video.addEventListener('playing', function () { video.classList.add('is-playing'); }, { once: true });
      video.src = src; var pr = video.play(); if (pr && pr.catch) pr.catch(function () {});
    }
    // Start the film on the first real intent (scroll, pointer, touch, key), or after a quiet 6 s: decoding never competes with the first paint.
    var started = false, intents = ['scroll', 'pointermove', 'touchstart', 'keydown'];
    var go = function () { if (started) return; started = true; intents.forEach(function (t) { window.removeEventListener(t, go); }); startVideo(); };
    intents.forEach(function (t) { window.addEventListener(t, go, { passive: true, once: true }); });
    window.addEventListener('load', function () { setTimeout(go, 6000); });
    if (video && 'IntersectionObserver' in window) new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (!video.src) return; if (e.isIntersecting) { var pr = video.play(); if (pr && pr.catch) pr.catch(function () {}); } else video.pause(); });
    }).observe(R);
    if (!motion) return;

    var stage = R.querySelector('.reel__stage'), track = R.querySelector('.reel__track');
    var items = $$('.shelf__item', R), bags = items.map(function (li) { return li.querySelector('.card__bag'); });
    var nat = [], hero = null, W = 0, H = 0, top = 0, last = -1, raf = 0;
    var clamp = function (v) { return v < 0 ? 0 : v > 1 ? 1 : v; };
    var seg = function (p, a, b) { return clamp((p - a) / (b - a)); };
    var inout = function (t) { return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
    var out = function (t) { return 1 - Math.pow(1 - t, 3); };
    function measure() {
      items.forEach(function (li) { li.style.transform = ''; });
      bags.forEach(function (b) { if (b) b.style.transform = 'none'; });
      var sr = stage.getBoundingClientRect(); W = sr.width; H = sr.height; top = parseFloat(getComputedStyle(stage).top) || 0;
      nat = bags.map(function (b) { if (!b) return null; var r = b.getBoundingClientRect(); var lr = b.closest('.shelf__item').getBoundingClientRect(); return { x: r.left - sr.left + r.width / 2, y: r.top - sr.top + r.height / 2, h: r.height, left: lr.left - sr.left }; });
      var mob = W < 750;
      hero = { x: mob ? W * .5 : W * .62, y: mob ? H * .6 : H * .54, h: mob ? H * .5 : H * .76 };
      last = -1; update();
    }
    function update() {
      raf = 0;
      var r = track.getBoundingClientRect();
      var p = clamp((top - r.top) / Math.max(1, r.height - H));
      if (Math.abs(p - last) < .0004) return; last = p;
      var k = inout(seg(p, .02, .26)), b2 = out(seg(p, .14, .24)), rise = out(seg(p, .3, .52)), st = out(seg(p, .48, .55)), paper = inout(seg(p, .6, .7)), b3 = inout(seg(p, .7, .84));
      var s = R.style;
      s.setProperty('--k', k.toFixed(4)); s.setProperty('--b2', b2.toFixed(4)); s.setProperty('--b3', b3.toFixed(4));
      s.setProperty('--paper', paper.toFixed(4)); s.setProperty('--shade', (k * .45 * (1 - paper)).toFixed(4)); s.setProperty('--stamp', (st * (1 - seg(p, .58, .64))).toFixed(4));
      s.setProperty('--cta', (seg(p, .14, .18) * (1 - paper)).toFixed(4)); R.classList.toggle('is-cta', p > .14 && paper < .9);
      R.classList.toggle('is-past-intro', k > .6);
      R.classList.toggle('is-shelf', p > .92);
      items.forEach(function (li, i) {
        var b = bags[i], n = nat[i]; if (!b || !n) return;
        if (i === 0) {
          li.style.setProperty('--b3', inout(seg(p, .62, .74)).toFixed(4)); li.style.setProperty('--txt', inout(seg(p, .82, .92)).toFixed(4));
          if (b3 >= 1) { b.style.transform = ''; return; }
          var sc = hero.h / n.h, x = (hero.x - n.x) * (1 - b3), y = (hero.y - n.y + (1 - rise) * (H - hero.y + hero.h * .6 + 40)) * (1 - b3);
          b.style.transform = 'translate3d(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px,0) rotate(' + ((1 - rise) * 8 * (1 - b3)).toFixed(2) + 'deg) scale(' + (sc + (1 - sc) * b3).toFixed(4) + ')';
        } else {
          var t = inout(seg(p, .6 + i * .02, .72 + i * .02));
          li.style.setProperty('--b3', t.toFixed(4)); li.style.setProperty('--txt', inout(seg(p, .82, .92)).toFixed(4));
          li.style.transform = t >= 1 ? '' : 'translate3d(' + ((1 - t) * (W - n.left + 40 + i * 24)).toFixed(1) + 'px,0,0)';
        }
      });
    }
    var tick = function () { if (!raf) raf = requestAnimationFrame(update); };
    window.addEventListener('scroll', tick, { passive: true });
    var rt; window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(measure, 120); });
    measure();
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(measure);
    window.addEventListener('load', measure);
  })();

})();
