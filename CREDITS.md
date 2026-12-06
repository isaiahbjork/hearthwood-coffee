# Credits: Hearthwood Coffee Roasters

| Asset | Source |
|---|---|
| All photography (`preview/images/` on the `gh-pages` branch): the 5 bag packshots, 5 tasting-note flat-lays, the 2 oz gift, Tasting Flight, Pour-Over Kit, grinder, filters, mug, roastery hero (and its phone crop), founders, pour-over, porch subscription box, windowsill, washing station, beans | AI-generated in Google Flow (Nano Banana Pro for the first five packshots, Nano Banana 2.1 for the rest), 2026-12-04. One art direction for the whole set: medium format, soft north-window light from the left, muted grade, film grain, one bag design. The Ethiopia packshot was the reference image for every later bag. Resized to WebP by `tools/photos.py` |
| Second photo set: the open bags, side angles and in-hand shots for each coffee, the roaster at the drum, the stamping, the cupping table, the tasting bar, the Guji drying beds and the Huila hillside | Generated in Google Flow (Nano Banana 2.1, free daily images), 2026-12-05. Composition references from Unsplash were used only as pose and lighting guides and are not in the images. The generated bags carried blank colour panels; the real labels were mapped onto them with `tools/brand/relabel.py` and `tools/brand/shelf_labels.py` |
| Pour-over kit and pour-over photos per coffee | The existing Flow kit and pour-over photos, relabelled for each coffee with `tools/brand/composite.py` |
| 2 lb bags | The same cut-out bags with a 2 LB · 907 G label (`label.html?size=2lb`), mapped onto the label panel with `tools/brand/relabel.py` |
| Bag labels (the ET 01 … HW 05 system), wordmark and monogram | Original. Labels drawn in HTML/SVG (`tools/brand/label.html`) and composited onto the Flow bag photos with each photo's own shading (`tools/brand/composite.py`); the wordmark is Besley 800 outlines, hand-kerned with a joined TH and linked OO (`tools/brand/wordmark.py`) |
| Product cut-outs | The labelled packshots, background removed on-device with Apple Vision (`tools/brand/cutout.py`) |
| Hero loop | Generated in Google Flow (Veo 3.1 Lite, 720p) from the roastery photo as the first frame, 2026-12-04; looped and graded with ffmpeg |
| Skylines on the labels and product pages, footer ridgelines (`theme/snippets/skyline.liquid`, `ridges.liquid`) | Real elevation: SRTM 90 m (NASA/USGS, public domain) through the OpenTopoData API, east-west transects through each origin and through Asheville (`tools/brand/terrain.py`, `terrain_snippets.py`) |
| Origins map (`theme/snippets/origin-map.liquid`) | Natural Earth 1:110m land (public domain) via the `world-atlas` package, Natural Earth projection with `d3-geo` (`tools/brand/map.mjs`) |
| Roast-profile charts | Original illustrative profiles per roast level (`tools/brand/roast_curve.py`) |
| Fonts | Besley (Owen Earl / indestructible type*), Archivo (Omnibus-Type) and IBM Plex Mono (IBM), SIL Open Font License 1.1, from Google Fonts. Self-hosted Latin subsets in `theme/assets/` |
| Theme structure | Modelled on Shopify's Dawn reference theme (MIT licence): layout, JSON templates, section groups and schema conventions. All Liquid, CSS and JS here is written from scratch |

The people in the photos are AI-generated.
Coffee regions and varieties are real places and cultivars. Farm and cooperative names are illustrative.
