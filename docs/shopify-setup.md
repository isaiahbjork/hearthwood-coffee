# Hearthwood: Shopify dev store setup (about 30–45 min)

Everything here can be done in one Chrome session once the Shopify Partner account exists.
Files: `hearthwood-theme.zip`, `products.csv`, `collections.csv`, and `preview/images/` (hero, story, subscription images).

## 1. Create the development store

1. Sign in at **partners.shopify.com** (Isaiah's own Partner account; see NEEDS.md).
2. **Stores → Add store → Create development store**.
   - Purpose: *Create a store to test and build*.
   - Store name: `hearthwood-coffee-demo` (the URL becomes `hearthwood-coffee-demo.myshopify.com`).
   - Build version: current release, with no developer preview.
3. Open the store admin. **Settings → General**:
   - Store name: `Hearthwood Coffee Roasters`
   - Store currency: USD
   - Address: *41 Riverside Dr, Asheville, NC 28801*
4. **Settings → Shipping**: one US zone at $6.50 flat, plus a rate *Free over $45* (condition: order price ≥ $45). The theme's free-shipping bar uses the same $45.

## 2. Upload and publish the theme

1. **Online Store → Themes → Add theme → Upload zip file** → `hearthwood-theme.zip`.
2. On the uploaded theme: **… → Publish**. Dev stores are password-protected, which is fine for a portfolio.
   Under **Online Store → Preferences → Password protection**, set the message: "Our new shop is roasting. Back very soon."
   The theme's `password.json` template shows it.

## 3. Upload the section images (they wire up automatically)

**Content → Files → Upload files**, using these exact names. The templates reference them as `shopify://shop_images/<name>`.
The theme was redesigned on 2026-12-04 with photography, so these replace any older illustrated files of the same name (delete the old ones first, or Shopify adds a suffix).

| Upload this file | Rename to (before upload) | Used by |
|---|---|---|
| `preview/images/hero-poster.jpg` | `hearthwood-hero-poster.jpg` | Home hero, poster frame of the roastery loop |
| `preview/images/hero-poster-sq.jpg` | `hearthwood-hero-poster-sq.jpg` | Home hero on phones |
| `preview/images/subscription.jpg` | `hearthwood-subscription.jpg` | Collection closing tile |
| `preview/images/brew.jpg` | `hearthwood-brew.jpg` | Home Pour-Over Kit section (shown only if no coffee photo matches) |
| `preview/images/brew-ethiopia.jpg` … `brew-hearthside.jpg` | `hearthwood-brew-ethiopia.jpg` … `hearthwood-brew-hearthside.jpg` | Home Pour-Over Kit: the photo follows the chosen coffee ("Coffee photo" blocks) |
| `preview/images/roaster-drum.jpg` | `hearthwood-roaster-drum.jpg` | Home photo row; Our Story hero |
| `preview/images/stamping.jpg` | `hearthwood-stamping.jpg` | Home photo row; Our Story quote |
| `preview/images/cupping.jpg` | `hearthwood-cupping.jpg` | Home photo row; Our Story timeline (2021) |
| `preview/images/tasting-bar.jpg` | `hearthwood-tasting-bar.jpg` | Our Story, the band after the timeline |
| `preview/images/guji-beds.jpg` | `hearthwood-guji-beds.jpg` | Our Story, under the sourcing list |
| `preview/images/huila-hillside.jpg` | `hearthwood-huila-hillside.jpg` | Our Story timeline (2018) |
| `preview/images/founders-hands.jpg` | `hearthwood-hands.jpg` | Our Story timeline (2016) |
| `preview/images/label-ethiopia.jpg` … `label-hearthside.jpg` | same names | Our Story "The labels" spread |

The hero loop plays from the URLs set in the template (`media/roastery-1280.mp4` and `media/roastery-sq.mp4` on the GitHub Pages site). To host it on Shopify instead, upload `video-incoming/roastery-1280.mp4` under **Content → Files** and pick it in the hero's *Loop video* setting, which takes priority over the URL.

If any image shows a placeholder, open the theme editor, click the section, and pick the image under *Image*.

**Pages for the footer's Help menu** (Online Store → Pages): *Shipping & returns* and *Brew guides*. Their text is on the live site (`/pages/shipping-returns.html`, `/pages/brew-guides.html`); paste it in, then add both pages to the `help` menu. Search works out of the box (Shopify's predictive search).

## 4. Import products

1. **Products → Import → Add file** → `products.csv` → tick *Overwrite products with matching handles* → **Upload and preview** → **Import products**.
2. Shopify fetches the product images from the live preview (`https://isaiahbjork.github.io/hearthwood-coffee/images/...`), so nothing needs uploading.
3. Result: 11 products, 42 variants.
   - 5 coffees × (12 oz | 2 lb) × (Whole bean | Pour-over grind | Espresso grind)
   - The Pour-Over Kit × 5 coffee choices, with a compare-at price of $78
   - The Tasting Flight (3 × 4 oz sampler, $24) × 3 grinds: the downsell and exit-intent offer
   - Hand Burr Grinder ($65), Unbleached Cone Filters ($8), Fern Hill Stoneware Mug ($22): add-ons
   - Roaster's Choice, 2 oz ($0): the free gift. Leave it out of every collection; on its page, set *Search engine listing* to hidden if you like. The theme adds it at $65 and removes it below
   - Inventory is real: Kenya 2 lb imports with 6 bags, so its page shows "Only 6 left of the 2 lb from this lot." Nothing else is low
4. The tags drive the theme. Leave them as imported:
   - `Note: Blueberry` → tasting-note chips
   - `Sweetness: 4` / `Acidity: 5` / `Body: 2` → flavour meters
   - `Roast: Light` → eyebrow text
   - `Subscribable` → the "Subscribe & save" badge and collection
   - `Bundle` → the kit badge
   - `Bestseller`, `Back in stock` → the quiet badge next to the product type

## 5. Create the collections (automated)

**Products → Collections → Create collection**, type **Automated**, with all conditions matched. Handles must match. Rename the URL handle under *Search engine listing* if Shopify suggests a different one:

| Title | Handle | Condition |
|---|---|---|
| All Coffee | `all-coffee` | Product type is equal to `Single Origin` **OR** Product type is equal to `Blend` (choose *any condition*) |
| Single Origins | `single-origins` | Product type is equal to `Single Origin` |
| Blends | `house-blend` | Product type is equal to `Blend` |
| Brew Gear | `brew-gear` | Product type is equal to `Brew Gear` |
| Subscribe & Save | `subscribable` | Product tag is equal to `Subscribable` |

Descriptions are in `collections.csv`. Shopify has no collection CSV import, so paste them in.
Brew Gear now holds the kit, the grinder, the filters and the mug.
Sort *All Coffee* manually: Ethiopia, Colombia, Kenya, Guatemala, Hearthside.

## 6. Subscriptions (free Shopify Subscriptions app)

1. **Apps → Shopify App Store → "Shopify Subscriptions"** (by Shopify, free) → Install.
2. In the app: **Create subscription plan**.
   - Name "Subscribe & save"
   - Delivery frequencies: every 1 week, 2 weeks, 4 weeks
   - Discount: **10 %**
   - Products: the 5 coffees (not the kit)
3. Nothing else is needed in the theme. `main-product.liquid` shows a One-time / Subscribe & save picker with a frequency dropdown whenever a product has selling plans. It also reads the 10 % from the plan.
4. Dev-store checkout: turn on **Settings → Payments → Bogus Gateway (for testing)**, then test with card number `1` (Shopify's documented test value).

## 6b. Discounts for the upsells (Discounts → Create discount)

The theme shows these savings; Shopify applies them. Create all three, and under *Combinations* let the product discount combine with order discounts.

| Discount | Type | Settings | Shown by |
|---|---|---|---|
| Two-bag saving | Automatic, *Amount off products* | 10 %, collection *All Coffee*, minimum quantity 2, one-time purchases | Two-bag bundle section, line items |
| 15% off orders over $90 | Automatic, *Amount off order* | 15 %, minimum purchase $90 | Third milestone of the reward bar |
| `WELCOME10` | Discount code, *Amount off order* | 10 %, one use per customer, eligibility: customers with tag `exit-offer` if you want it strict | Exit-intent offer and the cart countdown |

The thresholds live in the theme editor: **Header → Cart drawer** (gift and discount milestones, add-ons, downsell product, offer code and minutes) and **Theme settings → Cart and offers** (free shipping, $45). Keep them equal to the discounts above.

## 6c. Shipping schedule, reviews, pairings

- **Theme settings → Shipping schedule**: roast day Tuesday, cutoff 2 pm Eastern the day before, ships one day after roasting (Wednesday), 2–5 business days in transit, closed dates. The product-page countdown and the cart's delivery estimate both read it.
- **Reviews**: install a free reviews app that writes Shopify's standard `reviews.rating` and `reviews.rating_count` metafields (Shopify Product Reviews, Judge.me). The stars under the product title appear by themselves. The preview shows demo values.
- **Pairs well with**: the product page block lists the grinder, the kit and the mug. For per-product pairs, add a product metafield `custom.pairs_with` (list of products); it wins. Leave both empty to use Shopify's complementary recommendations (set them in the free **Search & Discovery** app).
- **Express checkout**: turn on Shop Pay in Settings → Payments. The product page's "Buy it now", the cart's express buttons and "or 4 interest-free payments" (Shop Pay Installments, orders over $50) are rendered by Shopify.

## 7. Navigation (Online Store → Navigation)

Menu handles must match. The theme's settings point at them.

| Menu (handle) | Items |
|---|---|
| Main menu (`main-menu`) | Shop coffee → Collection *All Coffee* · Subscriptions → Collection *Subscribe & Save* · Pour-over kit → Product *The Pour-Over Kit* · Our story → Page *Our story* |
| Footer (`footer`) | All coffee · Single origins · House blend (product) · Brew gear |
| Help (`help`), new menu | Shipping & returns (page) · Brew guides (blog, optional) · Manage subscription (`/account`) · Wholesale (page) |
| Shop (`shop`), new menu | All coffee · Single origins · Blends · Brew gear · Subscribe & save, used as the collection filter pills |

## 8. Pages

**Online Store → Pages → Add page**:

- **Our story**: leave the content empty and choose template `page.story`. All of its content is in the template's sections and editable in the theme editor.
- **Shipping & returns**: template `page`. Content: "We roast on Tuesdays and ship on Wednesdays. Order by 2 pm Eastern on Monday for that week's roast. US shipping is $6.50, free over $45. If a bag is not right, email us within 30 days and we will replace it or refund you."
- **Wholesale**: template `page`. Content: "Cafés, offices and restaurants: we roast for about forty partners around Asheville. Write to us with your weekly volume and we will send samples."

## 9. Check (5 min)

- [ ] Home: hero, four coffees, subscription callout, kit bundle (5 coffee pills, $64, ~~$78~~, Save $14), dark story block, reviews, newsletter.
- [ ] Product page: Size and Grind pills change the price (12 oz → 2 lb), and 2 lb swaps the bag on the stage to the 2 LB label (same in the home subscription builder). Subscribe & save shows a 10 % lower price and the "Start subscription" button.
- [ ] Add to bag opens the cart drawer with one add-on (filters for pour-over grind, a mug otherwise) and the header count updates (AJAX `/cart/add.js`).
- [ ] Drawer: reward bar ($45 / $65 / $90), gap fillers, the free sample arrives at $65 and leaves below it, "Subscribe & save 10%" on one-time coffee, removing a 2 lb bag offers the 12 oz or the Tasting Flight.
- [ ] Product page: "Pairs well with" adds in one tap, the two-bag bundle adds both bags at 10% off, the cutoff line reads "Order by Mon 2 pm ET for Tuesday's roast", Kenya 2 lb shows the low-stock line, mobile shows the sticky bar.
- [ ] Desktop only: move the pointer out through the top of a product page after 10 s; the offer opens once per session. Sign up with a test email; after the reload the drawer shows the code held for 15:00.
- [ ] Cart page: same UI, note and gift message, express checkout buttons, checkout opens with WELCOME10 applied while it is held.
- [ ] Collections: filter pills work and the counts are correct.
- [ ] Theme editor: every section shows up under *Add section* (presets). The header and footer groups are editable.

## 10. Portfolio links

- Storefront: `https://hearthwood-coffee-demo.myshopify.com`. Password-protected; share the password in the proposal, or use the GitHub Pages preview.
- Theme editor screenshots make good extra Upwork shots (the sections list proves it is a real OS 2.0 theme).
