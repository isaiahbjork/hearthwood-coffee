/* Renders the real Liquid theme into a static preview (../preview) with liquidjs and a small
   Shopify shim (sections, schema defaults, JSON templates, section groups, Shopify filters).
   Run: NODE_PATH=<dir with liquidjs> node tools/preview.cjs */
const fs = require('fs'), path = require('path');
const { Liquid, Tag, Hash } = require('liquidjs');

const ROOT = path.join(__dirname, '..'), THEME = path.join(ROOT, 'theme'), OUT = path.join(ROOT, 'preview');
const CAT = JSON.parse(fs.readFileSync(path.join(ROOT, 'preview-data', 'catalog.json'), 'utf8'));
const read = (p) => fs.readFileSync(path.join(THEME, p), 'utf8');
const P = '@@/'; // replaced by a per-page relative prefix

// ---------- data ----------
const img = (file, alt, w = 1600, h = 1600) => ({ src: P + 'images/' + file, alt: alt || '', width: w, height: h, aspect_ratio: w / h });
let vid = 41000;
const products = {};
const PLANS = [{ id: 7001, name: 'Deliver every 2 weeks', price_adjustments: [{ value_type: 'percentage', value: 10 }] },
  { id: 7002, name: 'Deliver every week', price_adjustments: [{ value_type: 'percentage', value: 10 }] },
  { id: 7003, name: 'Deliver every 4 weeks', price_adjustments: [{ value_type: 'percentage', value: 10 }] }];
for (const p of CAT.products) {
  const ALT2 = { 'brew.jpg': p.type === 'Brew Gear' ? 'Brewing with the stoneware dripper and glass server' : 'Brewing ET 01 as a pour-over with the stoneware dripper', 'beans.jpg': 'Freshly roasted beans from a Tuesday batch' };
  const dims = (f) => { try { const d = require('child_process').execSync(`sips -g pixelWidth -g pixelHeight "${path.join(OUT, 'images', f)}"`).toString(); return [+/pixelWidth: (\d+)/.exec(d)[1], +/pixelHeight: (\d+)/.exec(d)[1]]; } catch (e) { return [1600, 2000]; } };
  let mid = 900;
  const media = p.images.map((f, i) => ({ id: p.handle.length * 1000 + (++mid), ...img(f, (p.image_alts && p.image_alts[i]) || (i === 0 ? `${p.title}${p.type === 'Single Origin' || p.type === 'Blend' ? ', 12 oz bag' : ''}` : ALT2[f] || p.title), ...dims(f)) }));
  const variants = p.variants.map((v) => ({ id: ++vid, title: v.title, option1: v.option1, option2: v.option2 || null,
    options: [v.option1, v.option2].filter(Boolean), price: v.price, compare_at_price: v.compare_at_price || null, available: true, sku: v.sku,
    featured_media: (v.image && media.find((m) => m.src.endsWith('/' + v.image))) || null,
    inventory_management: 'shopify', inventory_policy: 'deny', inventory_quantity: v.inventory_quantity == null ? 50 : v.inventory_quantity }));
  const optNames = p.options || ['Title'];
  const defaultOnly = optNames[0] === 'Title';
  const options_with_values = optNames.map((name, i) => {
    const values = [...new Set(variants.map((v) => v.options[i]))];
    return { name, position: i + 1, values, selected_value: values[0] };
  });
  const subscribable = (p.tags || []).includes('Subscribable');
  products[p.handle] = {
    id: vid, title: p.title, handle: p.handle, url: P + 'products/' + p.handle + '.html', type: p.type, vendor: 'Hearthwood Coffee Roasters',
    tags: p.tags, description: p.body_html, price: variants[0].price, price_min: Math.min(...variants.map((v) => v.price)),
    price_varies: new Set(variants.map((v) => v.price)).size > 1, compare_at_price: variants[0].compare_at_price, available: true,
    featured_media: media[0], featured_image: media[0], media, images: media, variants, selected_or_first_available_variant: variants[0],
    has_only_default_variant: defaultOnly, options_with_values, options: optNames, requires_selling_plan: false,
    selling_plan_groups: subscribable ? [{ name: 'Subscribe & save', selling_plans: PLANS }] : [],
    // No reviews app on this store yet, so the reviews.rating metafields are empty and snippets/rating.liquid renders nothing.
    metafields: { reviews: {}, custom: {} },
  };
}
const coffees = CAT.products.filter((p) => p.type === 'Single Origin' || p.type === 'Blend').map((p) => products[p.handle]);
const members = {
  'all-coffee': coffees, 'single-origins': coffees.filter((p) => p.type === 'Single Origin'), 'house-blend': coffees.filter((p) => p.type === 'Blend'),
  'brew-gear': ['pour-over-kit', 'hand-burr-grinder', 'cone-filters', 'stoneware-mug'].map((h) => products[h]), subscribable: coffees,
};
// collections.all (Shopify's automatic all-products collection): the cart drawer scans it for selling plans
const ALL = Object.values(products);
const collections = {};
for (const c of CAT.collections) {
  const prods = members[c.handle] || [];
  collections[c.handle] = { title: c.title, handle: c.handle, description: `<p>${c.description}</p>`, url: P + 'collections/' + c.handle + '.html', products: prods, products_count: prods.length, featured_image: prods[0] && prods[0].featured_media };
}
collections.all = { title: 'All', handle: 'all', description: '', url: P + 'collections/all-coffee.html', products: ALL, products_count: ALL.length, featured_image: ALL[0] && ALL[0].featured_media };
const L = (title, url) => ({ title, url });
const linklists = {
  'main-menu': { links: [L('Shop coffee', P + 'collections/all-coffee.html'), L('Subscriptions', P + 'collections/subscribable.html'), L('Pour-over kit', P + 'products/pour-over-kit.html'), L('Our story', P + 'pages/our-story.html')] },
  footer: { links: [L('All coffee', P + 'collections/all-coffee.html'), L('Single origins', P + 'collections/single-origins.html'), L('House blend', P + 'products/hearthside-house-blend.html'), L('Brew gear', P + 'collections/brew-gear.html')] },
  help: { links: [L('Shipping & returns', P + 'pages/shipping-returns.html'), L('Brew guides', P + 'pages/brew-guides.html'), L('Subscriptions', P + 'collections/subscribable.html'), L('Our story', P + 'pages/our-story.html')] },
  shop: { links: [L('All coffee', P + 'collections/all-coffee.html'), L('Single origins', P + 'collections/single-origins.html'), L('Blends', P + 'collections/house-blend.html'), L('Brew gear', P + 'collections/brew-gear.html'), L('Subscribe & save', P + 'collections/subscribable.html')] },
};
const shopImages = { 'hearthwood-hero.jpg': img('hero.jpg', 'The 1968 drum roaster dropping a batch into the cooling tray at the Hearthwood roastery', 1600, 893),
  'hearthwood-story.jpg': img('story.jpg', 'A cup of coffee on a windowsill above the Blue Ridge', 1600, 893),
  'hearthwood-subscription.jpg': img('subscription.jpg', 'A Hearthwood subscription box on a porch step', 1600, 1986),
  'hearthwood-brew.jpg': img('brew.jpg', 'Brewing a pour-over with the stoneware dripper', 1600, 1986),
  'hearthwood-founders.jpg': img('founders.jpg', 'Nell Avery and Marcus Bell beside the roaster', 1600, 893),
  'hearthwood-farm.jpg': img('farm.jpg', 'Raised drying beds at a washing station in Guji, Ethiopia', 1600, 1200),
  'hearthwood-hero-mobile.jpg': img('hero-mobile.jpg', 'The 1968 drum roaster at the Hearthwood roastery', 800, 1290),
  'hearthwood-hero-poster.jpg': img('hero-poster.jpg', 'A batch dropping from the 1968 drum roaster into the cooling tray', 1280, 720),
  'hearthwood-hero-poster-sq.jpg': img('hero-poster-sq.jpg', 'A batch dropping into the cooling tray', 640, 640),
  'hearthwood-hands.jpg': img('founders-hands.jpg', 'Pulling a sample with the trier over the cooling tray', 1142, 760),
  'hearthwood-pour.jpg': img('brew.jpg', 'Brewing ET 01 as a pour-over', 1600, 1986),
  'hearthwood-roaster-drum.jpg': img('roaster-drum.jpg', 'Seen from behind, the roaster drops a batch from the old drum into the cooling tray', 1600, 1073),
  'hearthwood-stamping.jpg': img('stamping.jpg', 'Hands stamping the roast date on the back of a bag, bags waiting behind', 1600, 1986),
  'hearthwood-cupping.jpg': img('cupping.jpg', 'Five cupping bowls in a row, light roast to dark, with a spoon resting on one', 1600, 1986),
  'hearthwood-tasting-bar.jpg': img('tasting-bar.jpg', 'The tasting bar: a pour-over station on a long timber counter, the five coffees on the shelf behind', 1600, 893),
  'hearthwood-guji-beds.jpg': img('guji-beds.jpg', 'Hands turning washed coffee on raised drying beds in the Guji highlands', 1600, 1073),
  'hearthwood-huila-hillside.jpg': img('huila-hillside.jpg', 'A picker drops ripe cherries into a basket on a steep hillside in Huila', 1600, 1073),
  ...Object.fromEntries(['ethiopia', 'kenya', 'colombia', 'guatemala', 'hearthside'].map((k) => [`hearthwood-brew-${k}.jpg`, img(`brew-${k}.jpg`, `Brewing a pour-over, with a bag of ${k[0].toUpperCase() + k.slice(1)} on the counter`, 1600, 1986)])),
  'label-ethiopia.jpg': img('label-ethiopia.jpg', 'The ET 01 label laid flat', 1600, 2204),
  'label-kenya.jpg': img('label-kenya.jpg', 'The KE 02 label laid flat', 1600, 2204),
  'label-colombia.jpg': img('label-colombia.jpg', 'The CO 03 label laid flat', 1600, 2204),
  'label-guatemala.jpg': img('label-guatemala.jpg', 'The GT 04 label laid flat', 1600, 2204),
  'label-hearthside.jpg': img('label-hearthside.jpg', 'The HW 05 label laid flat', 1600, 2204) };
const settingsData = JSON.parse(read('config/settings_data.json')).presets.Default;
const settings = { ...settingsData, logo: null, favicon: null, social_instagram: '', social_tiktok: '' };

function resolveUrl(u) {
  if (!u || typeof u !== 'string') return u;
  if (u.startsWith('shopify://collections/')) return P + 'collections/' + u.split('/').pop() + '.html';
  if (u.startsWith('shopify://products/')) return P + 'products/' + u.split('/').pop() + '.html';
  if (u.startsWith('shopify://pages/')) return P + 'pages/' + u.split('/').pop() + '.html';
  return u;
}
function resolveSetting(type, v) {
  switch (type) {
    case 'collection': return v ? collections[v] : null;
    case 'product': return v ? products[v] : null;
    case 'product_list': return (v || []).map((h) => products[h]).filter(Boolean);
    case 'link_list': return v ? linklists[v] : null;
    case 'image_picker': return v ? shopImages[v.split('/').pop()] : null;
    case 'url': return resolveUrl(v);
    default: return v;
  }
}
function schemaOf(file) {
  const m = read(file).match(/{%\s*schema\s*%}([\s\S]*?){%\s*endschema\s*%}/);
  return m ? JSON.parse(m[1]) : { settings: [] };
}
function buildSettings(defs, given) {
  const out = {};
  for (const d of defs || []) if (d.id) out[d.id] = resolveSetting(d.type, given && d.id in given ? given[d.id] : d.default);
  return out;
}

// ---------- engine ----------
const engine = new Liquid({ root: [path.join(THEME, 'sections'), path.join(THEME, 'snippets')], partials: path.join(THEME, 'snippets'), extname: '.liquid', jsTruthy: false });
const kw = (args) => Object.fromEntries(args.filter(Array.isArray));
const money = (c) => '$' + (Number(c || 0) / 100).toFixed(2);
engine.registerFilter('money', money);
engine.registerFilter('money_without_trailing_zeros', (c) => money(c).replace(/\.00$/, ''));
engine.registerFilter('asset_url', (f) => P + 'assets/' + f);
engine.registerFilter('stylesheet_tag', (u) => `<link href="${u}" rel="stylesheet" type="text/css" media="all" />`);
// image_url: like Shopify's CDN, return the smallest WebP width (from tools/photos.py) that covers the requested width.
const variantWidths = (name) => [320, 480, 640, 800, 1000, 1200, 1280, 1600, 2400].filter((w) => fs.existsSync(path.join(OUT, 'images', `${name}-${w}.webp`)));
engine.registerFilter('image_url', (o, ...a) => {
  const src = (typeof o === 'string' ? o : o && o.src) || ''; const k = kw(a); const m = /images\/([\w-]+)\.(?:jpg|png)$/.exec(src);
  if (!m || !k.width) return src;
  const ws = variantWidths(m[1]); if (!ws.length) return src;
  const w = ws.find((x) => x >= +k.width) || ws[ws.length - 1];
  return src.replace(/\.(?:jpg|png)$/, `-${w}.webp`);
});
// Mirrors Shopify's image_tag: a srcset from `widths` (the WebP sizes tools/photos.py writes) plus width/height for layout.
const IMGDIR = path.join(OUT, 'images');
engine.registerFilter('image_tag', function (url, ...a) {
  const k = kw(a); let extra = '';
  const m = /images\/([\w-]+?)(?:-\d+\.webp|\.jpg|\.png)$/.exec(url || '');
  if (m) {
    const ws = String(k.widths || '480, 800, 1200, 1600').split(',').map((w) => +w.trim()).concat([2400]).filter((w, i, arr) => arr.indexOf(w) === i && fs.existsSync(path.join(IMGDIR, `${m[1]}-${w}.webp`)));
    if (ws.length) extra += ` srcset="${ws.map((w) => url.replace(/(?:-\d+\.webp|\.jpg|\.png)$/, `-${w}.webp`) + ' ' + w + 'w').join(', ')}"`;
    if (!k.sizes) extra += ' sizes="100vw"';
    try { const master = ['.jpg', '.png'].map((e) => path.join(IMGDIR, m[1] + e)).find((f) => fs.existsSync(f)); const d = require('child_process').execSync(`sips -g pixelWidth -g pixelHeight "${master}"`).toString(); const W = /pixelWidth: (\d+)/.exec(d)[1], H = /pixelHeight: (\d+)/.exec(d)[1]; if (!k.width) extra += ` width="${W}" height="${H}"`; } catch (e) {}
  }
  const attrs = Object.entries(k).filter(([n]) => n !== 'widths').map(([n, v]) => `${n}="${String(v).replace(/"/g, '&quot;')}"`).join(' ');
  return `<img src="${url}"${'alt' in k ? '' : ' alt=""'}${extra} ${attrs}>`;
});
engine.registerFilter('placeholder_svg_tag', () => '<svg viewBox="0 0 100 100" style="width:100%;height:100%;background:#EADFCC"></svg>');
engine.registerFilter('color_darken', (c) => '#A84F31');
engine.registerFilter('pluralize', (n, s, p) => (Number(n) === 1 ? s : p));
engine.registerFilter('default_pagination', () => '');
engine.registerFilter('default_errors', () => '');
engine.registerFilter('t', (k) => k);
engine.registerFilter('preload_tag', (u, ...a) => { const k = kw(a); return `<link rel="preload" href="${u}" as="${k.as}" type="${k.type}" crossorigin="${k.crossorigin}">`; });
// Shopify renders these from the store's payment settings; the preview shows neutral stand-ins (preview-cart.js fills the installments line).
engine.registerFilter('payment_terms', () => '<span data-preview-terms></span>');
engine.registerFilter('payment_button', () => '<button type="button" class="button button--outline button--full" data-preview-buynow>Buy it now</button>');
const PAY = { visa: 'VISA', master: 'Mastercard', american_express: 'AMEX', shopify_pay: 'Shop Pay', apple_pay: 'Apple Pay', google_pay: 'G Pay' };
engine.registerFilter('payment_type_svg_tag', (t, ...a) => { const label = PAY[t] || t; const w = 50; return `<svg class="${kw(a).class || ''}" viewBox="0 0 ${w} 24" width="${w}" height="24" role="img" aria-label="${label}"><rect x=".5" y=".5" width="${w - 1}" height="23" rx="3" fill="#fff" stroke="#CFC9BD"/><text x="${w / 2}" y="15.5" text-anchor="middle" font-family="Inter, sans-serif" font-size="${label.length > 8 ? 6.6 : 8}" font-weight="600" fill="#1B1A17">${label}</text></svg>`; });

class SchemaTag extends Tag { constructor(t, r, l) { super(t, r, l); r.shift(); while (r.length) { const x = r.shift(); if (x.name === 'endschema') return; } } * render() { return ''; } }
engine.registerTag('schema', SchemaTag);
class BlockTag extends Tag {
  constructor(t, r, l, open, close) { super(t, r, l); this.args = t.args; this.tpls = []; const s = this.liquid.parser.parseStream(r).on('tag:' + close, () => s.stop()).on('template', (x) => this.tpls.push(x)).on('end', () => { throw new Error('unclosed ' + open); }); s.start(); }
}
engine.registerTag('style', class extends BlockTag { constructor(t, r, l) { super(t, r, l, 'style', 'endstyle'); } * render(ctx, emitter) { emitter.write('<style>'); yield this.liquid.renderer.renderTemplates(this.tpls, ctx, emitter); emitter.write('</style>'); } });
engine.registerTag('paginate', class extends BlockTag { constructor(t, r, l) { super(t, r, l, 'paginate', 'endpaginate'); } * render(ctx, emitter) { ctx.push({ paginate: { pages: 1 } }); yield this.liquid.renderer.renderTemplates(this.tpls, ctx, emitter); ctx.pop(); } });
engine.registerTag('form', class extends BlockTag {
  constructor(t, r, l) {
    super(t, r, l, 'form', 'endform');
    const m = this.args.match(/^\s*'([^']+)'\s*(?:,\s*([a-z_.]+)(?=\s*(,|$)))?\s*,?\s*(.*)$/);
    this.ftype = m[1]; this.hash = new Hash(m[4] || '');
  }
  * render(ctx, emitter) {
    const h = yield this.hash.render(ctx);
    const attrs = Object.entries(h).map(([k, v]) => `${k}="${v === undefined ? '' : v}"`).join(' ');
    const action = this.ftype === 'product' ? P + 'cart.html' : '#';
    emitter.write(`<form method="post" action="${action}" accept-charset="UTF-8" ${attrs}><input type="hidden" name="form_type" value="${this.ftype}">`);
    ctx.push({ form: { posted_successfully: false, errors: null } });
    yield this.liquid.renderer.renderTemplates(this.tpls, ctx, emitter); ctx.pop();
    emitter.write('</form>');
  }
});
let groupsCtx = null;
engine.registerTag('sections', class extends Tag {
  constructor(t, r, l) { super(t, r, l); this.name = t.args.trim().replace(/['"]/g, ''); }
  * render(ctx, emitter) { emitter.write(yield renderGroup(JSON.parse(read('sections/' + this.name + '.json')), ctx.getAll())); }
});

async function renderSection(id, cfg, globals) {
  const file = 'sections/' + cfg.type + '.liquid'; const schema = schemaOf(file);
  const blocks = (cfg.block_order || []).map((bid) => {
    const b = cfg.blocks[bid]; const bs = (schema.blocks || []).find((x) => x.type === b.type) || {};
    return { id: bid, type: b.type, settings: buildSettings(bs.settings, b.settings), shopify_attributes: '' };
  });
  const section = { id, settings: buildSettings(schema.settings, cfg.settings), blocks };
  const html = await engine.parseAndRender(read(file), { ...globals, section });
  return `<${schema.tag || 'div'} id="shopify-section-${id}" class="shopify-section ${schema.class || ''}">${html}</${schema.tag || 'div'}>`;
}
async function renderGroup(json, globals) { let out = ''; for (const id of json.order) out += await renderSection(id, json.sections[id], globals); return out; }

const SHOP = { name: 'Hearthwood Coffee Roasters', description: 'Small-batch coffee roasted in Asheville, NC.', customer_accounts_enabled: false, url: P + 'index.html', enabled_payment_types: Object.keys(PAY) };
const ROUTES = { root_url: P + 'index.html', cart_url: P + 'cart.html', cart_add_url: '/cart/add', cart_change_url: '/cart/change', cart_update_url: '/cart/update', product_recommendations_url: '/recommendations/products', search_url: '#', predictive_search_url: '/search/suggest', account_url: '#', all_products_collection_url: P + 'collections/all-coffee.html' };
// Shopify makes settings, shop and routes global; liquidjs's {% render %} isolates scope, so pass them as globals.
engine.options.globals = { settings, shop: SHOP, routes: ROUTES };

// {{ cart | json }}: the preview's real cart lives in localStorage (preview-cart.js), so the page carries an empty one.
function emptyCart(extra) { return { item_count: 0, items: [], total_price: 0, currency: { iso_code: 'USD' }, note: '', ...extra, toJSON() { return { item_count: 0, items: [], total_price: 0, items_subtotal_price: 0, original_total_price: 0, note: '', attributes: {} }; } }; }

async function renderPage(outFile, template, extra) {
  const depth = outFile.split('/').length - 1; const base = depth ? '../'.repeat(depth) : '';
  const tplName = template.split('.')[0];
  const globals = {
    shop: SHOP,
    // Express buttons (Shop Pay, Apple Pay) are drawn by Shopify from the store's payment settings; the static preview has none.
    additional_checkout_buttons: false, content_for_additional_checkout_buttons: '',
    settings, routes: ROUTES,
    request: { locale: { iso_code: 'en' }, page_type: tplName, origin: 'https://isaiahbjork.github.io/hearthwood-coffee' },
    template: { name: tplName, suffix: template.split('.')[1] || null }, linklists, collections,
    cart: emptyCart(),
    canonical_url: 'https://isaiahbjork.github.io/hearthwood-coffee/' + outFile, current_page: 1,
    content_for_header: '<script>window.HW_PREVIEW = true;</script>',
    ...extra,
  };
  if (globals.canonical_url.endsWith('index.html')) globals.canonical_url = globals.canonical_url.slice(0, -'index.html'.length);
  if (!globals.page_image && globals.product) globals.page_image = globals.product.featured_image;
  // Shopify's page_title, page_description, page_image, canonical_url and request are global too (snippets/meta-tags reads them)
  engine.options.globals = { settings, shop: SHOP, routes: ROUTES, request: globals.request, canonical_url: globals.canonical_url,
    page_title: globals.page_title, page_description: globals.page_description, page_image: globals.page_image };
  const tjson = JSON.parse(read('templates/' + template + '.json'));
  globals.content_for_layout = await renderGroup(tjson, globals);
  let html = await engine.parseAndRender(read('layout/theme.liquid'), globals);
  html = html.split('https:' + P).join('https://isaiahbjork.github.io/hearthwood-coffee/'); // absolute URLs for og:image
  html = html.split(P).join(base);
  // the cart stand-in must run before theme.js (both deferred, so document order decides)
  html = html.replace(`<script src="${base}assets/theme.js" defer="defer"></script>`, `<script src="${base}assets/preview-cart.js" defer="defer"></script><script src="${base}assets/theme.js" defer="defer"></script>`);
  // mark current nav link
  html = html.replace(new RegExp(`href="${(base + outFile).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}"`, 'g'), (m) => m + ' aria-current="page"');
  fs.mkdirSync(path.dirname(path.join(OUT, outFile)), { recursive: true });
  fs.writeFileSync(path.join(OUT, outFile), html); console.log('rendered', outFile);
}

(async () => {
  fs.mkdirSync(path.join(OUT, 'assets'), { recursive: true });
  for (const f of fs.readdirSync(path.join(THEME, 'assets'))) fs.copyFileSync(path.join(THEME, 'assets', f), path.join(OUT, 'assets', f));
  await renderPage('index.html', 'index', { page_title: 'Hearthwood Coffee Roasters: small-batch coffee from Asheville', page_description: 'Single-origin coffee roasted in small batches in Asheville, NC.' });
  for (const p of Object.values(products)) await renderPage(`products/${p.handle}.html`, 'product', { product: p, collection: collections[p.type === 'Single Origin' || p.type === 'Blend' ? 'all-coffee' : (p.type === 'Brew Gear' ? 'brew-gear' : 'all-coffee')], page_title: p.title, page_description: CAT.products.find((x) => x.handle === p.handle).lede, page_image: p.featured_media });
  for (const c of Object.values(collections)) await renderPage(`collections/${c.handle}.html`, 'collection', { collection: c, page_title: c.title });
  const a = products['kenya-nyeri-gatomboya'], b = products['guatemala-huehuetenango'];
  const items = [
    { product: a, variant: a.variants[0], url: a.url, image: a.featured_media, quantity: 1, final_line_price: Math.round(a.variants[0].price * 0.9), selling_plan_allocation: { selling_plan: { name: 'Deliver every 2 weeks' } } },
    { product: b, variant: b.variants[0], url: b.url, image: b.featured_media, quantity: 1, final_line_price: b.variants[0].price, selling_plan_allocation: null },
  ];
  await renderPage('cart.html', 'cart', { cart: emptyCart({ item_count: 2, items, total_price: items.reduce((s, i) => s + i.final_line_price, 0) }), page_title: 'Your bag' });
  await renderPage('pages/our-story.html', 'page.story', { page: { title: 'Our story', content: '' }, page_title: 'Our story' });
  // Help pages (in the store: Online Store > Pages, with this text)
  await renderPage('pages/shipping-returns.html', 'page', { page: { title: 'Shipping & returns', content: "<p>We roast once a week, on Tuesday, and ship on Wednesday, so a bag leaves us the day after it comes out of the drum.</p><h2>Cutoff</h2><p>Order by 2 pm Eastern on Monday for that Tuesday's roast. Every product page counts down to the next cutoff and shows the arrival window.</p><h2>Shipping</h2><ul><li>Free in the US on orders over $45.</li><li>Below that, a flat $6 by USPS Ground Advantage.</li><li>Most orders arrive 2 to 5 business days after they ship.</li><li>We close for the holidays on Dec 29 and Jan 5; orders wait for the next roast.</li></ul><h2>Subscriptions</h2><p>Skip a delivery, swap the coffee, change the size or cancel from your account any time before the Monday cutoff. Nothing to call, nothing to email.</p><h2>Returns</h2><p>If a coffee isn't for you, tell us within 30 days and we will send a different one or refund it, opened bag or not. Gear can come back unused within 30 days for a refund.</p>" }, page_title: 'Shipping & returns' });
  const recipes = CAT.products.filter((p) => p.brew).map((p) => `<li><strong>${p.code} ${p.title}:</strong> ${p.brew.replace(/</g, '&lt;')}</li>`).join('');
  await renderPage('pages/brew-guides.html', 'page', { page: { title: 'Brew guides', content: "<p>The recipes we use at the tasting bar. Weigh the coffee and the water; it matters more than any gadget.</p><h2>Pour-over, step by step</h2><ol><li>Rinse the paper filter with hot water and pour it away.</li><li>Grind medium-fine, like table salt.</li><li>Bloom: pour twice the coffee's weight in water, wait 40 seconds.</li><li>Pour the rest in slow circles, keeping the bed level, to finish around 3:00.</li><li>Too sour, grind finer; too bitter or slow, grind coarser.</li></ol><h2>This season's recipes</h2><ul>" + recipes + '</ul>' }, page_title: 'Brew guides' });
  fs.writeFileSync(path.join(OUT, '.nojekyll'), '');
  const mini = Object.values(products).map((p) => ({ id: p.id, handle: p.handle, title: p.title, type: p.type, notes: (CAT.products.find((x) => x.handle === p.handle) || {}).notes || [], origin: (CAT.products.find((x) => x.handle === p.handle) || {}).origin || '', image: p.featured_media.src.replace(P, '').replace(/\.(?:jpg|png)$/, '-480.webp'), code: (p.tags.find((t) => t.startsWith('Code: ')) || '').slice(6), colour: (p.tags.find((t) => t.startsWith('Colour: ')) || '').slice(8),
    options: p.options, plans: p.selling_plan_groups.length ? PLANS.map(({ id, name }) => ({ id, name })) : [],
    variants: p.variants.map((v) => ({ id: v.id, title: v.title, options: v.options, option1: v.option1, price: v.price, available: v.available, image: v.featured_media ? v.featured_media.src.replace(P, '').replace(/\.(?:jpg|png)$/, '-480.webp') : undefined })) }));
  fs.writeFileSync(path.join(OUT, 'assets', 'preview-cart.js'), '/* generated by tools/preview.cjs */\nwindow.HW_CATALOG = ' + JSON.stringify(mini) + ';\n' + fs.readFileSync(path.join(__dirname, 'preview-cart.js'), 'utf8'));
})().catch((e) => { console.error(e); process.exit(1); });
