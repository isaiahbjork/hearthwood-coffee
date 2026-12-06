# Push the Hearthwood theme to a real Shopify store

**Live Shopify store: https://hearthwood-coffee-demo.myshopify.com (password: euchaw) · test payments: card number 1,
any future expiry, any CVC.**

## Setup summary (done 2026-12-05)

The theme is published on the development store `hearthwood-coffee-demo` as theme 195894280468 ("Hearthwood"), and the
store is set up the way `shopify-setup.md` describes, by `tools/shopify_setup.py` (Admin GraphQL through
`shopify store execute`; re-runnable, it skips what exists and upserts products by handle):

| Step | What exists in the store |
|---|---|
| `files` | 23 section images under Content → Files with the names the templates use (`shopify://shop_images/...`): hero poster frames, subscription, the six pour-over photos, roaster drum, stamping, cupping, tasting bar, Guji beds, Huila hillside, farm, story, hands, the five label sheets. Sourced from the GitHub Pages preview |
| `defs` | product metafield definition `custom.pairs_with` (list of products, storefront-readable) for per-product "Pairs well with". Everything else the theme reads comes from tags |
| `products` | 11 products, 42 variants from `products.csv` via `productSet`: 5 coffees × (12 oz, 2 lb) × 3 grinds, the Pour-Over Kit × 5 coffees ($64, compare-at $78), the Tasting Flight × 3 grinds, grinder, filters, mug, and the $0 Roaster's Choice sample (hidden from search with `seo.hidden`). SKUs, cost, weight, tracked stock at "Shop location" (Kenya 2 lb = 6 per grind, so the low-stock line shows), tags, SEO, taxonomy category, every photo with its alt text. The 2 lb variants carry the 2 lb bag image; each kit variant carries its own box photo |
| `publish` | every product on the Online Store publication |
| `collections` | smart collections `all-coffee`, `single-origins`, `house-blend`, `brew-gear`, `subscribable` (rules and descriptions from `collections.csv`, published), plus the unpublished `rewards-eligible` (everything sold except the sample, used by the gift discount). All Coffee, Single Origins and Subscribe & Save are sorted manually: Ethiopia, Colombia, Kenya, Guatemala, Hearthside |
| `pages` | `our-story` (template `page.story`), `shipping-returns`, `brew-guides`, `wholesale` |
| `menus` | `main-menu` and `footer` replaced; `help` and `shop` (the collection filter pills) created. Shopify's "Your privacy choices" page link moved from the old footer menu into `help` |
| `discounts` | Two-bag saving (automatic, 10% off All Coffee at 2+ bags), Free 2 oz sample over $65 (automatic Buy X Get Y: spend $65 on `rewards-eligible`, the sample free, one per order), 15% off orders over $90 (automatic), code `WELCOME10` (10% off the order, once per customer). The product discounts combine with the order discounts |
| `shipping` | Domestic zone: Standard $6.50 flat (replaces the dev store's $8 / free over $70 rate), "Free shipping" $0 on orders of $45 and over, Express $15 kept |
| `theme` | `themePublish` |

In the admin (Chrome): Settings → Payments → test payment gateway activated; store name "Hearthwood Coffee". The storefront password above is the one Shopify generated; dev stores can't remove it.

Checked on the live store with Playwright: password page, home, All Coffee, Brew Gear, Kenya (2 lb swaps the bag and
shows "Only 6 left of the 2 lb from this lot."), the kit, Our story, Shipping & returns, phones at 390 px with no
sideways scroll. Every image loads (no placeholders). Add to bag from the product page opens the drawer; a second bag
brings the free sample in at $65 and the two-bag saving at checkout; the subscription builder adds a one-time bag.
Shopify checkout opens with the test gateway (`store-checkout.png`: the sample free, two-bag saving −$7.80, total
$70.20). No card was entered and no order was placed.

### Theme fixes from real store data

- **Subscription builder** (`sections/subscription-builder.liquid`): with no selling plans in the shop it rendered an
  empty coffee list and an empty cadence step and threw `Cannot read properties of undefined (reading 'handle')`. It
  now runs one-time until a plan exists: every coffee, size and grind, the full price, "Add to bag", and a line saying
  subscriptions open soon; the cadence step, the 10% saving, the roast-date stamps and "Skip or pause online" come back
  by themselves once the Shopify Subscriptions app adds a plan (the editor shows a note meanwhile). The data JSON no
  longer breaks when a product without a plan is skipped.
- **Cart drawer** (`sections/cart-drawer.liquid`, `assets/theme.js`): the "Subscribe & save 10%" switch on coffee lines
  shows only when the shop has a selling plan (it used to show and then fail with a toast). The fine print drops
  "Subscriptions renew at the same price" without plans and "Or 4 interest-free payments with Shop Pay" when Shop Pay
  isn't enabled (dev stores can't turn on Shopify Payments).
- **Header on phones** (`sections/header.liquid`): with customer accounts on (the preview has them off) the Account
  link ran into the wordmark at 390 px. On phones it now lives only in the menu, next to "Manage subscription".
- `tools/preview.cjs` gained `collections.all` so the GitHub Pages render keeps the subscription switch. `hearthwood-theme.zip` was rebuilt from `theme/`. Theme check: 0 offenses.

### Not done (needs an app, or not possible on a dev store)

- **Subscriptions**: needs the free Shopify Subscriptions app (the live store has no apps installed). Create the plan in `shopify-setup.md` §6 (every 1, 2 or 4 weeks, 10% off, the five coffees);
  the product-page picker, the builder's cadence step and the drawer switch appear on their own.
- **Free shipping on subscription orders**: needs a selling plan first. Then add an automatic free-shipping discount
  with purchase type "Subscription" (or a subscription delivery profile in the app). The script's
  `Free shipping on subscriptions` job is ready and is skipped until the shop has subscriptions.
- **Product reviews**: needs a reviews app that writes `reviews.rating` / `reviews.rating_count` (Judge.me, Shopify
  Product Reviews). The stars and the testimonials section render nothing until then.
- **Complementary recommendations** (Search & Discovery app) are optional: the "Pairs well with" block lists the
  grinder, the kit and the mug.
- **Shop Pay, Shop Pay Installments, express buttons**: need Shopify Payments, which dev stores can't activate.
- **Password page**: Shopify shows its own dev-store password page, not the theme's `password.json`; the visitor
  message field in Online Store → Preferences is greyed out on this dev store.
- The hero loop still plays from the GitHub Pages URLs; upload `video-incoming/roastery-1280.mp4` under Content →
  Files and pick it in the hero's *Loop video* setting to host it on Shopify.

## Re-run or push again

```bash
python3 tools/shopify_setup.py                 # every step except publishing the theme; skips what exists
python3 tools/shopify_setup.py products        # re-sync products.csv (keeps existing media)
shopify theme push --path theme --store hearthwood-coffee-demo.myshopify.com --theme 195894280468 --allow-live
shopify theme check --path theme               # 0 offenses
```

Manual route for another store: `shopify-setup.md` (upload `hearthwood-theme.zip`, import `products.csv`, then the
collections, pages, menus, discounts and shipping above).
