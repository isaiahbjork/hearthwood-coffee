# Hearthwood Coffee Roasters

A custom Shopify Online Store 2.0 theme for a small-batch specialty roaster in Asheville, NC: five coffees a season, roasted twelve kilos at a time. The GitHub Pages site is rendered from the real Liquid theme files, so what you see there is what the theme outputs.

![The hero reel: the roastery film opens to full bleed, the first bag rises and drops into the line-up, then the label switches between roast codes](docs/scroll.gif)

**Case study (74 s)** · click the frame to play

[![Hearthwood Coffee case study video, 74 seconds](docs/case-study-poster.jpg)](https://isaiahbjork.github.io/hearthwood-coffee/case-study.mp4)

**Live site:** https://isaiahbjork.github.io/hearthwood-coffee/

**Live Shopify store:** https://hearthwood-coffee-demo.myshopify.com (password: euchaw) · test payments: card number 1, any future expiry, any CVC

## What's inside

- **The hero reel.** A pinned three-beat hero over 2.6 screens (`sections/hero-reel.liquid`). The roastery film in a hearth-arch window opens to full bleed, the first bag rises with its next-roast stamp, and the film clears to paper before the bag drops into slot one of the line-up, which is the real shelf. The film starts on the first scroll, pointer or key, so it never costs blocking time.
- **The logo and the mark, explained.** `sections/label-anatomy.liquid` shows one label at screen size with numbered pins and a key: code, skyline, altitude band, notes, roast pips and the stamp. The five roast codes switch the label, and the pins stay put because every label shares one layout.
- **A label system.** Every coffee has a code numbered by roast, light to dark (ET 01 to HW 05), its own colour field, its origin's real skyline from SRTM elevation data, a spec grid and a stamped roast date. Labels are rendered from `tools/brand/label.html` and composited onto every bag photo in perspective, with the bag's own shading.
- **"Roasted in the mountains, twelve kilos at a time."** The story band and a photo row of the drum, the stamp and the cupping table.
- **The roast chart.** Every coffee follows the drum's curve and differs only in where it's dropped. The home page shows one curve with five drops, and each product page shows the curve cut at its own drop (`tools/brand/roast_curve.py`).
- **"Pairs well with" and the bag flow.** One-tap add-ons from a metafield, a block list or Shopify's complementary recommendations. Adding to the bag lands the roast stamp on the button that was pressed, then the drawer opens with one add-on, a tiered rewards bar (free shipping, a free sample, 15% off), gap fillers and a removal downsell.
- **The pour-over kit.** Choosing the coffee swaps both photos to that coffee's bag, recolours the pill and renames the list item. The photo is fetched ahead of the scroll, so it never loads late.
- **A subscription builder.** Choose the coffee, size, grind and cadence, with a live price and the next roast date. It reads selling plans when they exist and adds one-time bags until they do.

## Screens

| Desktop | |
|---|---|
| ![Hero](docs/screens/desktop-1.jpg) | ![Subscription builder](docs/screens/desktop-2.jpg) |
| ![The label, mark by mark](docs/screens/desktop-3.jpg) | ![Product page](docs/screens/desktop-4.jpg) |

| Mobile | | | |
|---|---|---|---|
| ![Hero](docs/screens/mobile-1.jpg) | ![Pour-over kit](docs/screens/mobile-2.jpg) | ![Product page](docs/screens/mobile-3.jpg) | ![Our story](docs/screens/mobile-4.jpg) |

## Repository layout

| Path | What |
|---|---|
| `theme/` | The Shopify theme: header and footer section groups, sections with presets, JSON templates (including customer accounts, gift card and password), snippets, settings, one CSS file and one vanilla JS file |
| `tools/preview.cjs` | Renders the theme into static HTML with liquidjs and a small Shopify shim (JSON templates, section groups, schema defaults, `image_url` and `image_tag` with WebP srcsets, `money`, `form`, `paginate`) |
| `tools/preview-cart.js` | A stand-in for Shopify's AJAX cart endpoints and discounts, used only by the static render |
| `tools/brand/` | The identity: the wordmark from Besley outlines, the label artwork, compositing onto bag photos, cut-outs, SRTM terrain and skylines, roast curves and the origins map |
| `tools/catalog.py` | One catalog source → `products.csv`, `collections.csv` and `preview-data/catalog.json` |
| `tools/clear_sample_content.py` | Clears the sample proof before launch (see Before you launch) |
| `docs/` | Store setup (`shopify-setup.md`) and how the live store was configured (`shopify-store.md`) |

## Stack

Shopify Liquid (OS 2.0 section groups, blocks, metafields, selling plans, the Section Rendering API and the AJAX cart) with no dependencies: one CSS file, one vanilla JS file and self-hosted fonts. The tooling is Python (Pillow) for the brand and catalog, and Node (liquidjs) for the static render.

## How it's built

- **The static site is the theme.** `tools/preview.cjs` runs the real templates and sections through liquidjs, so the GitHub Pages site can't drift from the theme. Cart calls hit `tools/preview-cart.js`, which mimics `/cart.js`, `/cart/add.js`, `/cart/change.js` and `/cart/update.js` and the store's discounts.
- **Real data drives the brand.** Skylines are east–west transects through each origin from SRTM 90 m elevation data (`tools/brand/terrain.py`). The origins map uses Natural Earth land with a Natural Earth projection (`tools/brand/map.mjs`). The roast charts come from one model.
- **Honest commerce.** The shipping cut-off ("Order in 3h 12m for Tuesday's roast") comes from theme settings: roast days, cut-off hour, time zone, ship offset and closed dates. Scarcity shows only from tracked inventory. Stars appear only when a reviews app writes the standard `reviews.rating` metafields. The Shop Pay instalments line appears only from $50, and only when the shop supports it.
- **Speed.** Photos are WebP srcsets with honest `sizes`. The hero's line-up and the gallery's later photos are fetched at low priority so the first image wins the connection. The hero film starts on first intent, and the four self-hosted fonts total 124 KB.
- **A stable page.** The header condenses once the hero sequence has passed, but its wrapper keeps its height, so nothing below shifts. In-page links are offset on their targets rather than with `scroll-padding`, so tabbing through the header or opening the bag never moves the page. The drawer and the exit offer are real dialogs.
- **Validated.** Shopify Theme Check reports 0 offenses, and `shopify theme push` returns success with no issues.

## Performance

Lighthouse 12.8, mobile, on the live render (measured 2026-12-06):

| Page | Performance | Accessibility | Best practices | SEO | LCP | TBT | CLS |
|---|---|---|---|---|---|---|---|
| Home (median of 3) | 99 | 100 | 100 | 100 | 1.9 s | 0 ms | 0.001 |
| Product (Kenya) | 99 | 100 | 100 | 100 | 2.1 s | 0 ms | 0.001 |

## Before you launch

This store is set up as a showcase, so it ships with sample Bestseller labels, marked illustrative in the footer. One command clears them before a real store opens:

```bash
python3 tools/clear_sample_content.py                                          # dry run: lists everything it would remove
python3 tools/clear_sample_content.py --push --store your-shop.myshopify.com   # clean the templates, clear the sample store data, push
```

It drops `bestseller` from the product page's badge list and, with `--store`, removes the `Bestseller` tag the setup script puts on products (the card label). `theme/` is left as it is: the cleaned copy goes to `build/theme-clean/`, and sections are hidden rather than deleted, so the store's own reviews app or real testimonials can take their place in the theme editor.

## Run locally

```bash
python3 tools/catalog.py                               # products.csv, collections.csv, catalog.json
npm install --prefix tools               # liquidjs, for the static render
node tools/preview.cjs                   # renders preview/
python3 -m http.server -d preview 8080
```

The photos the render uses live in the `gh-pages` branch under `images/`. On a store: follow `docs/shopify-setup.md`, or run `cd theme && shopify theme dev --store <store>`. `tools/deploy.sh` publishes `preview/` to the `gh-pages` branch.

## Credits

The photography and the hero loop were generated in Google Flow, and the people in them are AI-generated. The labels, wordmark and monogram are original. The elevation data is SRTM (public domain) and the map data is Natural Earth (public domain). Besley, Archivo and IBM Plex Mono are SIL OFL. See [CREDITS.md](CREDITS.md).

Designed and built by [Isaiah Bjorklund](https://isaiahbjork.com).
