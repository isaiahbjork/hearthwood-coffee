"""Hearthwood Coffee Roasters catalog: single source for products.csv, the preview renderer and the bag art.
Run: python3 tools/catalog.py  -> ../products.csv, ../collections.csv, ../preview-data/catalog.json"""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
IMG = "https://isaiahbjork.github.io/hearthwood-coffee/images/"

COFFEES = [
    {"handle": "ethiopia-guji-hambela", "key": "ethiopia", "code": "ET 01", "title": "Ethiopia Guji Hambela", "type": "Single Origin", "roast": "Light", "process": "Washed",
     "origin": "Hambela Wamena, Guji, Ethiopia", "altitude": "2,000–2,250 m", "variety": "Kurume, Wolisho (heirloom)", "producer": "Smallholders delivering to the Hambela washing station",
     "notes": ["Blueberry", "Jasmine", "Lemon curd"], "price": 22, "price2": 52, "band": "#5F7891", "accent": "#C9D3EA",
     "lede": "Our brightest coffee: blueberry up front, jasmine on the nose, and a finish like lemon curd on toast.",
     "body": "Hambela sits high in the Guji zone, where cherries ripen slowly in cool nights. This lot is washed and dried on raised beds for two weeks, which keeps it clean and floral. We roast it light to protect the fruit. Best as a pour-over, and a surprise as a cold brew.",
     "brew": "Pour-over · 22 g coffee to 350 g water at 94 °C · 3:00", "sweet": 4, "acid": 5, "body_lvl": 2},
    {"handle": "colombia-huila-el-mirador", "key": "colombia", "code": "CO 03", "title": "Colombia Huila El Mirador", "type": "Single Origin", "roast": "Medium-light", "process": "Washed",
     "origin": "La Plata, Huila, Colombia", "altitude": "1,750 m", "variety": "Caturra, Castillo", "producer": "The Ortiz family, El Mirador farm",
     "notes": ["Red apple", "Panela", "Cocoa nib"], "price": 19, "price2": 44, "band": "#A4503F", "accent": "#EBC7B8",
     "lede": "The everyday cup we drink most at the roastery: crisp red apple, panela sweetness, a little cocoa at the end.",
     "body": "The Ortiz family has grown coffee on the slopes above La Plata for three generations. Their El Mirador lot is fermented for 36 hours before washing, which builds a rounded, brown-sugar sweetness. Forgiving on any brewer, and very good with milk.",
     "brew": "Drip or Chemex · 1:16 ratio · 4:00", "sweet": 5, "acid": 3, "body_lvl": 3, "badge": "Bestseller"},
    {"handle": "kenya-nyeri-gatomboya", "key": "kenya", "code": "KE 02", "title": "Kenya Nyeri Gatomboya AA", "type": "Single Origin", "roast": "Light", "process": "Washed",
     "origin": "Nyeri County, Kenya", "altitude": "1,700–1,900 m", "variety": "SL28, SL34, Ruiru 11", "producer": "Smallholder members of a Nyeri farmers’ cooperative",
     "notes": ["Blackcurrant", "Pink grapefruit", "Demerara"], "price": 24, "price2": 56, "band": "#6F4A5C", "accent": "#E3C1CF",
     "lede": "Juicy and bold: blackcurrant and pink grapefruit, held together by a demerara sweetness.",
     "body": "Grown on the red volcanic soil below Mount Kenya and processed at the Gatomboya factory with a double fermentation and a long soak. AA is the largest screen size, and the cup is just as big. Our most-requested limited lot, back for its third year.",
     "brew": "Pour-over · 20 g to 320 g at 95 °C · 2:45", "sweet": 4, "acid": 5, "body_lvl": 3, "badge": "Back in stock", "low2": 6},
    {"handle": "guatemala-huehuetenango", "key": "guatemala", "code": "GT 04", "title": "Guatemala Huehuetenango La Libertad", "type": "Single Origin", "roast": "Medium", "process": "Washed",
     "origin": "La Libertad, Huehuetenango, Guatemala", "altitude": "1,600–1,800 m", "variety": "Bourbon, Caturra", "producer": "Asociación de Caficultores La Libertad",
     "notes": ["Milk chocolate", "Toasted almond", "Orange peel"], "price": 18, "price2": 42, "band": "#66734F", "accent": "#C9D6C3",
     "lede": "Milk chocolate and toasted almond, with a twist of orange peel. The one to give someone who says they like coffee that tastes like coffee.",
     "body": "From a cooperative of 90 small farms in the dry, high valleys of Huehuetenango. Warm days and cold nights give a dense bean that takes a medium roast beautifully. Excellent as espresso and in a French press.",
     "brew": "French press · 30 g to 500 g · 4:00, then plunge slowly", "sweet": 4, "acid": 2, "body_lvl": 4},
    {"handle": "hearthside-house-blend", "key": "hearthside", "code": "HW 05", "title": "Hearthside House Blend", "type": "Blend", "roast": "Medium-dark", "process": "Washed + natural",
     "origin": "Colombia, Guatemala, Ethiopia", "altitude": "1,600–2,100 m", "variety": "Seasonal components", "producer": "Our three longest-running partners",
     "notes": ["Dark chocolate", "Brown sugar", "Dried cherry"], "price": 17, "price2": 38, "band": "#3A3937", "accent": "#D9B79A",
     "lede": "The blend we built for the morning pot: dark chocolate, brown sugar and a little dried cherry. Never bitter, never boring.",
     "body": "Two washed coffees for structure and a natural Ethiopian for a touch of fruit. We adjust the recipe each season to keep the cup the same, and we roast it every Tuesday and ship it Wednesday, so it is never more than a day old when it leaves.",
     "brew": "Auto drip · 60 g per litre · or espresso, 18 g in, 38 g out", "sweet": 5, "acid": 2, "body_lvl": 5},
]
COFFEES.sort(key=lambda c: c['code'][-2:])  # the line-up runs light to dark: the code's number is its place on the roast scale
KIT = {"handle": "pour-over-kit", "title": "The Pour-Over Kit", "type": "Brew Gear", "price": 64, "compare": 78,
       "lede": "Everything you need for a better morning cup, with a bag of your choice. Saves $14 against buying it all separately.",
       "body": "Inside: our stoneware dripper (made for us by Fern Hill Pottery in Black Mountain, NC), 100 unbleached cone filters, a 600 ml glass server, and a 12 oz bag of any coffee we roast, whole bean (or ground to order: tell us how in the order note). Comes with a printed brew card. The dripper is glazed in a speckled oatmeal white and fits most mugs.",
       "includes": ["Stoneware dripper, size 02", "100 unbleached filters", "600 ml glass server", "12 oz bag of your choice", "Printed brew card", "Gift-ready box"],
       "card": ["20 g of coffee, ground like coarse sea salt", "Rinse the filter with hot water, then pour it away", "Bloom: 50 g of water at 95 °C, wait 40 seconds",
                "Pour in slow circles up to 320 g by 1:45", "Let it draw down; done at about 2:45"]}

EXTRAS = [
    {"handle": "tasting-flight", "title": "The Tasting Flight", "type": "Sampler", "price": 24, "cost": 9.5, "grams": 400, "qty": 80, "sku": "FLIGHT", "grinds": True,
     "category": "Food, Beverages & Tobacco > Beverages > Coffee", "tags": ["Sampler", "Gift", "Note: Blueberry", "Note: Blackcurrant", "Note: Red apple"],
     "notes": ["Blueberry", "Blackcurrant", "Red apple"], "alt": "The Tasting Flight: three 4 oz bags of Hearthwood coffee",
     "lede": "Three 4 oz bags, three ways coffee can taste: Ethiopia Guji, Kenya Nyeri and Colombia El Mirador, light to medium. The easy way to find your coffee.",
     "body": "Each bag makes about six cups. A printed card walks you through the three side by side, and the price of the flight comes off your first full bag if you write to us with your favourite."},
    {"handle": "hand-burr-grinder", "title": "Hand Burr Grinder", "type": "Brew Gear", "price": 65, "cost": 28, "grams": 620, "qty": 30, "sku": "GRINDER",
     "category": "Home & Garden > Kitchen & Dining > Kitchen Appliances > Coffee Grinders", "tags": ["Brew Gear"], "alt": "Hand burr grinder in walnut and steel",
     "lede": "Steel conical burrs, a walnut handle and 30 click settings. Grinding right before you brew is the biggest upgrade you can make for the price.",
     "body": "Holds 30 g, enough for a large pour-over. One full turn of the dial covers French press to espresso. Comes apart without tools for cleaning."},
    {"handle": "cone-filters", "title": "Unbleached Cone Filters, 100", "type": "Brew Gear", "price": 8, "cost": 2.4, "grams": 180, "qty": 200, "sku": "FILTERS",
     "category": "Home & Garden > Kitchen & Dining > Kitchen Tools & Utensils > Coffee Filters", "tags": ["Brew Gear", "Add-on"], "alt": "A stack of unbleached size 02 cone filters",
     "lede": "Size 02 paper filters, unbleached and compostable. They fit our dripper and most cone brewers.",
     "body": "Rinse once with hot water before you brew to warm the dripper and wash out the paper taste. One hundred to a box."},
    {"handle": "stoneware-mug", "title": "Fern Hill Stoneware Mug", "type": "Brew Gear", "price": 22, "cost": 9, "grams": 420, "qty": 45, "sku": "MUG",
     "category": "Home & Garden > Kitchen & Dining > Tableware > Drinkware > Mugs", "tags": ["Brew Gear", "Gift"], "alt": "Speckled oatmeal stoneware mug",
     "lede": "Thrown for us by Fern Hill Pottery in Black Mountain, NC, in the same speckled oatmeal glaze as our dripper. Holds 12 oz.",
     "body": "Each mug is a little different. Dishwasher safe; we would still wash it by hand."},
    {"handle": "roasters-choice-sample", "title": "Roaster's Choice, 2 oz", "type": "Gift", "price": 0, "cost": 1.2, "grams": 57, "qty": 300, "sku": "GIFT-2OZ",
     "category": "Food, Beverages & Tobacco > Beverages > Coffee", "tags": ["Gift with purchase"], "alt": "A small 2 oz sample bag of this week's roast",
     "lede": "A 2 oz bag of whatever we are most excited about this week. Free with orders over the gift threshold.",
     "body": "Added to your bag automatically when your order reaches the threshold. Not sold on its own."},
]

SIZES = [("12 oz", "price", 340), ("2 lb", "price2", 907)]
GRINDS = ["Whole bean", "Pour-over grind", "Espresso grind"]

PREVIEW_IMAGES = os.path.join(ROOT, "preview", "images")
def has(f):
    """An optional photo is listed once tools/photos.py has written it."""
    return os.path.exists(os.path.join(PREVIEW_IMAGES, f))

def body_html(c):
    notes = ", ".join(c["notes"])
    return (f"<p>{c['lede']}</p><p>{c['body']}</p>"
            f"<ul><li><strong>Tasting notes:</strong> {notes}</li><li><strong>Origin:</strong> {c['origin']}</li><li><strong>Producer:</strong> {c['producer']}</li>"
            f"<li><strong>Altitude:</strong> {c['altitude']}</li><li><strong>Variety:</strong> {c['variety']}</li><li><strong>Process:</strong> {c['process']}</li><li><strong>Roast:</strong> {c['roast']}</li></ul>"
            f"<p><strong>How we brew it:</strong> {c['brew']}</p>")

HEAD = ["Handle", "Title", "Body (HTML)", "Vendor", "Product Category", "Type", "Tags", "Published", "Option1 Name", "Option1 Value",
        "Option2 Name", "Option2 Value", "Option3 Name", "Option3 Value", "Variant SKU", "Variant Grams", "Variant Inventory Tracker",
        "Variant Inventory Qty", "Variant Inventory Policy", "Variant Fulfillment Service", "Variant Price", "Variant Compare At Price",
        "Variant Requires Shipping", "Variant Taxable", "Variant Barcode", "Image Src", "Image Position", "Image Alt Text", "Gift Card",
        "SEO Title", "SEO Description", "Variant Image", "Variant Weight Unit", "Variant Tax Code", "Cost per item", "Status"]

def row(**kw):
    return [kw.get(h, "") for h in HEAD]

def kit_body():
    return (f"<p>{KIT['lede']}</p><p>{KIT['body']}</p><ul>" + "".join(f"<li>{x}</li>" for x in KIT["includes"]) + "</ul>"
            + "<h2>The brew card</h2><ol>" + "".join(f"<li>{x}</li>" for x in KIT["card"]) + "</ol>")


def main():
    rows, catalog = [], []
    for c in COFFEES:
        tags = [c["type"], f"Roast: {c['roast']}", f"Process: {c['process']}", "Subscribable"] + ([c["badge"]] if c.get("badge") else []) + [f"Note: {n}" for n in c["notes"]] + [f"Sweetness: {c['sweet']}", f"Acidity: {c['acid']}", f"Body: {c['body_lvl']}", f"Code: {c['code']}", f"Colour: {c['band']}"]
        variants = []
        first = True
        for size, pk, grams in SIZES:
            for g in GRINDS:
                sku = f"HW-{c['handle'][:3].upper()}-{size.replace(' ', '').upper()}-{g[:2].upper()}"
                r = dict(Handle=c["handle"], **{"Option1 Value": size, "Option2 Value": g, "Variant SKU": sku, "Variant Grams": grams,
                         "Variant Inventory Tracker": "shopify", "Variant Inventory Qty": 120 if size == "12 oz" else c.get("low2", 40), "Variant Inventory Policy": "deny",
                         "Variant Fulfillment Service": "manual", "Variant Price": f"{c[pk]:.2f}", "Variant Requires Shipping": "TRUE", "Variant Taxable": "TRUE",
                         "Variant Weight Unit": "oz" if size == "12 oz" else "lb", "Cost per item": f"{c[pk]*0.38:.2f}"})
                big = size != "12 oz" and has(c["handle"] + "-2lb.png")
                if big:   # the 2 lb bag has its own label (2 LB, 907 G): its photo is the 2 lb variants' image
                    r["Variant Image"] = IMG + c["handle"] + "-2lb.png"
                if first:
                    r.update({"Title": c["title"], "Body (HTML)": body_html(c), "Vendor": "Hearthwood Coffee Roasters",
                              "Product Category": "Food, Beverages & Tobacco > Beverages > Coffee", "Type": c["type"], "Tags": ", ".join(tags), "Published": "TRUE",
                              "Option1 Name": "Size", "Option2 Name": "Grind", "Image Src": IMG + c["handle"] + "-1.png", "Image Position": 1,
                              "Image Alt Text": f"{c['title']} 12 oz bag, label {c['code']}", "Gift Card": "FALSE", "SEO Title": f"{c['title']} | Hearthwood Coffee Roasters",
                              "SEO Description": c["lede"][:155], "Status": "active"})
                    first = False
                rows.append(row(**r))
                variants.append({"title": f"{size} / {g}", "option1": size, "option2": g, "price": c[pk] * 100, "sku": sku, "available": True, "inventory_quantity": 120 if size == "12 oz" else c.get("low2", 40),
                                 **({"image": c["handle"] + "-2lb.png"} if big else {})})
        # Gallery after the bag: the tasting flat-lay, then the photos that exist for this coffee (open bag, side angle, in hand),
        # its pour-over, and the label close-up last. Optional photos are listed only once tools/photos.py has written them.
        short = c["title"].split()[0]
        extra = [(c["handle"] + "-2.jpg", f"{c['title']} with a cup and the flavours in its notes: " + ", ".join(c["notes"]).lower()),
                 (c["handle"] + "-open.jpg", f"A bag of {c['code']} {short} and its beans"),
                 (c["handle"] + "-side.jpg", f"The {c['code']} bag turned to show its side gusset and tin tie"),
                 (c["handle"] + "-hand.jpg", f"A 12 oz bag of {c['code']} {short} held in hand"),
                 ("brew-" + c["key"] + ".jpg", f"Brewing {c['code']} {short} as a pour-over with the stoneware dripper"),
                 (c["handle"] + "-3.jpg", f"The {c['code']} label up close: origin skyline, notes and roast date")]
        origin = {"ethiopia": ("guji-beds.jpg", "Raised drying beds in the Guji highlands of Ethiopia"),
                  "colombia": ("huila-hillside.jpg", "Picking ripe cherries on a hillside in Huila, Colombia")}.get(c["key"])
        if origin: extra.append(origin)
        # last: the 2 lb bag. main-product.liquid keeps it out of the gallery (alt ends "2 lb bag") and shows it on the stage for 2 lb
        extra.append((c["handle"] + "-2lb.png", f"{c['title']}, 2 lb bag"))
        extra = [(f, a) for f, a in extra if has(f)]
        for i, (f, a) in enumerate(extra):
            rows.append(row(Handle=c["handle"], **{"Image Src": IMG + f, "Image Position": i + 2, "Image Alt Text": a}))
        catalog.append({**c, "variants": variants, "tags": tags, "body_html": body_html(c), "images": [c["handle"] + "-1.png"] + [f for f, _ in extra],
                        "image_alts": [f"{c['title']}, 12 oz bag"] + [a for _, a in extra], "options": ["Size", "Grind"]})

    # Kit: one option, the coffee inside
    kv = []
    for i, c in enumerate(COFFEES):
        r = dict(Handle=KIT["handle"], **{"Option1 Value": c["title"], "Variant SKU": f"HW-KIT-{c['handle'][:3].upper()}", "Variant Grams": 1450,
                 "Variant Inventory Tracker": "shopify", "Variant Inventory Qty": 25, "Variant Inventory Policy": "deny", "Variant Fulfillment Service": "manual",
                 "Variant Price": f"{KIT['price']:.2f}", "Variant Compare At Price": f"{KIT['compare']:.2f}", "Variant Requires Shipping": "TRUE", "Variant Taxable": "TRUE",
                 "Variant Weight Unit": "lb", "Cost per item": "29.00"})
        if i == 0:
            kb = kit_body()
            r.update({"Title": KIT["title"], "Body (HTML)": kb, "Vendor": "Hearthwood Coffee Roasters", "Product Category": "Home & Garden > Kitchen & Dining > Kitchen Appliances > Coffee Makers & Espresso Machines",
                      "Type": "Brew Gear", "Tags": "Brew Gear, Bundle, Gift", "Published": "TRUE", "Option1 Name": "Coffee", "Image Src": IMG + "pour-over-kit-" + c["key"] + ".jpg",
                      "Image Position": 1, "Image Alt Text": f"The Pour-Over Kit with a bag of {c['title']}", "Gift Card": "FALSE",
                      "SEO Title": "The Pour-Over Kit | Hearthwood Coffee Roasters", "SEO Description": KIT["lede"][:155], "Status": "active"})
        r["Variant Image"] = IMG + "pour-over-kit-" + c["key"] + ".jpg"
        rows.append(row(**r))
        kv.append({"title": c["title"], "option1": c["title"], "price": KIT["price"] * 100, "compare_at_price": KIT["compare"] * 100, "sku": r["Variant SKU"], "available": True, "inventory_quantity": 25,
                   "image": "pour-over-kit-" + c["key"] + ".jpg"})
    # Each coffee has its own box photo (the variant image) and its own pour-over. Their alt text names the coffee, which is how
    # main-product.liquid knows which photos belong to which variant: only the chosen coffee's pair is shown.
    kit_imgs = []
    for c in COFFEES:
        kit_imgs += [("pour-over-kit-" + c["key"] + ".jpg", f"The Pour-Over Kit with a bag of {c['title']}"),
                     ("brew-" + c["key"] + ".jpg", f"Brewing {c['title']} with the stoneware dripper and glass server"),
                     (c["handle"] + "-3.jpg", f"The label of the {c['title']} bag in the kit, up close")]
    # shown for every coffee: what else is in the box
    kit_imgs += [("cone-filters-1.jpg", "The 100 unbleached cone filters that come in the kit")]
    for i, (f, a) in enumerate(kit_imgs[1:], 1):   # the first is on the kit's first row
        rows.append(row(Handle=KIT["handle"], **{"Image Src": IMG + f, "Image Position": i + 1, "Image Alt Text": a}))
    kb = kit_body()
    catalog.append({**KIT, "variants": kv, "tags": ["Brew Gear", "Bundle", "Gift"], "body_html": kb, "images": [f for f, _ in kit_imgs], "image_alts": [a for _, a in kit_imgs], "notes": [], "options": ["Coffee"]})

    # Upsell / downsell products: sampler (downsell + exit offer), gear add-ons, free gift
    for x in EXTRAS:
        opts = x.get("grinds")
        values = GRINDS if opts else ["Default Title"]
        xv = []
        for i, val in enumerate(values):
            sku = f"HW-{x['sku']}" + (f"-{val[:2].upper()}" if opts else "")
            r = dict(Handle=x["handle"], **{"Option1 Value": val, "Variant SKU": sku, "Variant Grams": x["grams"], "Variant Inventory Tracker": "shopify",
                     "Variant Inventory Qty": x["qty"], "Variant Inventory Policy": "deny", "Variant Fulfillment Service": "manual", "Variant Price": f"{x['price']:.2f}",
                     "Variant Requires Shipping": "TRUE", "Variant Taxable": "TRUE", "Variant Weight Unit": "oz" if x["grams"] < 900 else "lb", "Cost per item": f"{x['cost']:.2f}"})
            if i == 0:
                xb = f"<p>{x['lede']}</p><p>{x['body']}</p>"
                r.update({"Title": x["title"], "Body (HTML)": xb, "Vendor": "Hearthwood Coffee Roasters", "Product Category": x["category"], "Type": x["type"],
                          "Tags": ", ".join(x["tags"]), "Published": "TRUE", "Option1 Name": "Grind" if opts else "Title", "Image Src": IMG + x["handle"] + "-1.jpg",
                          "Image Position": 1, "Image Alt Text": x["alt"], "Gift Card": "FALSE", "SEO Title": f"{x['title']} | Hearthwood Coffee Roasters",
                          "SEO Description": x["lede"][:155], "Status": "active"})
            rows.append(row(**r))
            xv.append({"title": val, "option1": val, "price": x["price"] * 100, "sku": sku, "available": True, "inventory_quantity": x["qty"]})
        catalog.append({**x, "variants": xv, "body_html": f"<p>{x['lede']}</p><p>{x['body']}</p>", "images": [x["handle"] + "-1.jpg"], "notes": x.get("notes", []),
                        "options": ["Grind"] if opts else ["Title"]})

    with open(os.path.join(ROOT, "products.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(HEAD); w.writerows(rows)
    collections = [
        ("all-coffee", "All Coffee", "Every coffee we are roasting this season.", "Product type is equal to Single Origin OR Product type is equal to Blend"),
        ("single-origins", "Single Origins", "One farm or one cooperative, one season. Roasted to show where it is from.", "Product type is equal to Single Origin"),
        ("house-blend", "Blends", "Built for the morning pot and the espresso machine.", "Product type is equal to Blend"),
        ("brew-gear", "Brew Gear", "The few tools we actually use at the roastery.", "Product type is equal to Brew Gear"),
        ("subscribable", "Subscribe & Save", "Every coffee you can get on a schedule, 10% off.", "Product tag is equal to Subscribable"),
    ]
    with open(os.path.join(ROOT, "collections.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Handle", "Title", "Description", "Type", "Conditions (create as Automated collection)"])
        for h, t, d, cnd in collections: w.writerow([h, t, d, "Automated", cnd])
    os.makedirs(os.path.join(ROOT, "preview-data"), exist_ok=True)
    json.dump({"products": catalog, "collections": [{"handle": h, "title": t, "description": d} for h, t, d, _ in collections]},
              open(os.path.join(ROOT, "preview-data", "catalog.json"), "w"), indent=1)
    print(len(rows), "csv rows,", len(catalog), "products")

if __name__ == "__main__":
    main()
