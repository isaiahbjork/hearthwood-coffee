#!/usr/bin/env python3
"""Set up the hearthwood-coffee-demo dev store from products.csv via `shopify store execute`.

Re-runnable: what exists is skipped (files, definitions, collections, pages, discounts) or updated in place
(products by handle via productSet, menus).
Run: python3 tools/shopify_setup.py [step ...]
steps: files defs products publish collections pages menus discounts shipping theme
(no args = every step except theme)
"""
import csv, json, os, subprocess, sys, tempfile
from collections import OrderedDict

STORE = "hearthwood-coffee-demo.myshopify.com"
THEME_ID = "gid://shopify/OnlineStoreTheme/195894280468"
CLI = "/private/tmp/claude-501/s/502935494231/scratchpad/shopcli/node_modules/.bin/shopify"
ENV = dict(os.environ, PATH="/Users/zay/.nvm/versions/node/v22.23.5/bin:" + os.environ["PATH"], CI="1")
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = "https://isaiahbjork.github.io/hearthwood-coffee/images/"  # the GitHub Pages preview hosts every photo


def gql(query, variables=None, mutate=False):
    args = [CLI, "store", "execute", "-s", STORE, "--no-input", "-j", "-q", query]
    tmp = None
    if variables is not None:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(variables, tmp)
        tmp.close()
        args += ["--variable-file", tmp.name]
    if mutate:
        args.append("--allow-mutations")
    out = subprocess.run(args, capture_output=True, text=True, env=ENV)
    if tmp:
        os.unlink(tmp.name)
    text = out.stdout
    start = text.find('\n{\n')
    body = text[start + 1:] if start >= 0 else text[text.find('{'):]
    try:
        data = json.loads(body)
    except Exception:
        sys.exit(f"bad output:\n{out.stdout[-2000:]}\n{out.stderr[-2000:]}")
    if data.get("errors"):
        print("GRAPHQL ERRORS:", json.dumps(data["errors"])[:1500])
    if data.get("error"):  # the CLI aborts on schema errors and prints them as {"error": {...}}
        print("CLI ERROR:", json.dumps(data["error"].get("details") or data["error"])[:1500])
    return data.get("data") or {}


def online_store():
    return [p["id"] for p in gql('{ publications(first:20){ nodes { id name } } }')["publications"]["nodes"]
            if p["name"] == "Online Store"]


def publish(gid):
    r = gql("""mutation($id:ID!, $input:[PublicationInput!]!){ publishablePublish(id:$id, input:$input){
        userErrors { field message } } }""", {"id": gid, "input": [{"publicationId": x} for x in online_store()]},
            mutate=True)
    return r["publishablePublish"]["userErrors"] or "ok"


# ---------------------------------------------------------------- files
# Section images: the templates reference them as shopify://shop_images/<name> (SHOPIFY_SETUP.md section 3).
COFFEES = ["ethiopia", "kenya", "colombia", "guatemala", "hearthside"]
SECTION_FILES = OrderedDict(
    [(f"hearthwood-{n}.jpg", f"{n}.jpg") for n in
     ["hero-poster", "hero-poster-sq", "subscription", "brew", "roaster-drum", "stamping", "cupping", "tasting-bar",
      "guji-beds", "huila-hillside", "farm", "story"]]
    + [(f"hearthwood-brew-{c}.jpg", f"brew-{c}.jpg") for c in COFFEES]
    + [("hearthwood-hands.jpg", "founders-hands.jpg")]
    + [(f"label-{c}.jpg", f"label-{c}.jpg") for c in COFFEES])


def step_files():
    have = set()
    after = None
    while True:
        r = gql('query($a:String){ files(first:100, after:$a){ nodes { ... on MediaImage { image { url } } } '
                'pageInfo { hasNextPage endCursor } } }', {"a": after})["files"]
        for n in r["nodes"]:
            url = ((n or {}).get("image") or {}).get("url") or ""
            have.add(url.split("/")[-1].split("?")[0])
        if not r["pageInfo"]["hasNextPage"]:
            break
        after = r["pageInfo"]["endCursor"]
    todo = [{"originalSource": IMG + src, "filename": name, "contentType": "IMAGE",
             "alt": name.replace("hearthwood-", "").replace(".jpg", "").replace("-", " ").capitalize()}
            for name, src in SECTION_FILES.items() if name not in have]
    if not todo:
        print("files all present"); return
    r = gql("""mutation($f:[FileCreateInput!]!){ fileCreate(files:$f){ files { id alt fileStatus }
        userErrors { field message code } } }""", {"f": todo}, mutate=True)
    res = r.get("fileCreate") or {}
    print("files", res.get("userErrors") or f"{len(res.get('files') or [])} created")


# ---------------------------------------------------------------- metafield definitions
def step_defs():
    """The theme reads tags for everything else; custom.pairs_with is the optional per-product 'Pairs well with'."""
    have = gql('{ metafieldDefinitions(first:50, ownerType:PRODUCT, namespace:"custom"){ nodes { key } } }')
    have = {n["key"] for n in have["metafieldDefinitions"]["nodes"]}
    if "pairs_with" in have:
        print("def pairs_with exists"); return
    r = gql("""mutation($d: MetafieldDefinitionInput!){ metafieldDefinitionCreate(definition:$d){
        createdDefinition { key } userErrors { field message code } } }""",
            {"d": {"name": "Pairs well with", "namespace": "custom", "key": "pairs_with",
                   "type": "list.product_reference", "ownerType": "PRODUCT",
                   "description": "Products for the product page's 'Pairs well with' block. Empty = the block's list.",
                   "access": {"storefront": "PUBLIC_READ"}}}, mutate=True)
    print("def pairs_with", r["metafieldDefinitionCreate"]["userErrors"] or "ok")


# ---------------------------------------------------------------- products
def location_id():
    return gql('{ locations(first:1){ nodes { id name } } }')["locations"]["nodes"][0]["id"]


def read_products():
    rows = list(csv.DictReader(open(os.path.join(HERE, "products.csv"), encoding="utf-8")))
    prods = OrderedDict()
    for r in rows:
        h = r["Handle"]
        if h not in prods:
            prods[h] = {"head": r, "variants": [], "images": []}
        p = prods[h]
        if r["Option1 Value"]:
            p["variants"].append(r)
        if r["Image Src"]:
            p["images"].append((int(r["Image Position"] or 99), r["Image Src"], r["Image Alt Text"]))
    return prods


_cats = {  # products.csv paths that Shopify's taxonomy has since moved
    "Home & Garden > Kitchen & Dining > Kitchen Appliances > Coffee Grinders": "gid://shopify/TaxonomyCategory/hg-11-6-2-6",
    "Home & Garden > Kitchen & Dining > Kitchen Tools & Utensils > Coffee Filters": "gid://shopify/TaxonomyCategory/hg-11-6-2-4",
}


def category(full):
    if not full:
        return None
    if full not in _cats:
        leaf = full.split(">")[-1].strip()
        nodes = gql('query($s:String!){ taxonomy { categories(search:$s, first:25){ nodes { id fullName } } } }',
                    {"s": leaf})["taxonomy"]["categories"]["nodes"]
        _cats[full] = next((n["id"] for n in nodes if n["fullName"] == full), None)
        if not _cats[full]:
            print("  no taxonomy match for", full)
    return _cats[full]


def step_products():
    loc = location_id()
    m = """mutation($input: ProductSetInput!){ productSet(synchronous:true, input:$input){
        product { id handle variants(first:10){ nodes { id } } } userErrors { field message code } } }"""
    for h, p in read_products().items():
        r0 = p["head"]
        opts = [r0[f"Option{i} Name"] for i in (1, 2, 3) if r0[f"Option{i} Name"]]
        values = [[] for _ in opts]
        variants = []
        for v in p["variants"]:
            ov = []
            for i, name in enumerate(opts):
                val = v[f"Option{i + 1} Value"]
                ov.append({"optionName": name, "name": val})
                if val not in values[i]:
                    values[i].append(val)
            vi = {
                "optionValues": ov,
                "price": v["Variant Price"],
                "sku": v["Variant SKU"] or None,
                "inventoryPolicy": "CONTINUE" if v["Variant Inventory Policy"] == "continue" else "DENY",
                "taxable": v["Variant Taxable"].upper() != "FALSE",
                "inventoryItem": {"tracked": v["Variant Inventory Tracker"] == "shopify",
                                  "requiresShipping": v["Variant Requires Shipping"].upper() != "FALSE",
                                  **({"cost": v["Cost per item"]} if v.get("Cost per item") else {}),
                                  **({"measurement": {"weight": {"value": float(v["Variant Grams"]), "unit": "GRAMS"}}}
                                     if v["Variant Grams"] else {})},
            }
            if v["Variant Compare At Price"]:
                vi["compareAtPrice"] = v["Variant Compare At Price"]
            if v["Variant Inventory Tracker"] == "shopify" and v["Variant Inventory Qty"]:
                vi["inventoryQuantities"] = [{"locationId": loc, "name": "available",
                                              "quantity": int(v["Variant Inventory Qty"])}]
            if v["Variant Image"]:
                alt = next((a for _, s, a in p["images"] if s == v["Variant Image"]), "")
                vi["file"] = {"originalSource": v["Variant Image"], "alt": alt, "contentType": "IMAGE"}
            variants.append(vi)
        files = [{"originalSource": src, "alt": alt, "contentType": "IMAGE"} for _, src, alt in sorted(p["images"])]
        inp = {
            "handle": h, "title": r0["Title"], "descriptionHtml": r0["Body (HTML)"], "vendor": r0["Vendor"],
            "productType": r0["Type"], "tags": [t.strip() for t in r0["Tags"].split(",") if t.strip()],
            "status": (r0["Status"] or "active").upper(),
            "seo": {"title": r0["SEO Title"] or None, "description": r0["SEO Description"] or None},
            "productOptions": [{"name": n, "values": [{"name": x} for x in vals]} for n, vals in zip(opts, values)],
            "variants": variants, "files": files, "metafields": [],
        }
        cat = category(r0["Product Category"])
        if cat:
            inp["category"] = cat
        if h == "roasters-choice-sample":  # the $65 gift: on Online Store so the cart can add it, hidden from search
            inp["metafields"].append({"namespace": "seo", "key": "hidden", "type": "number_integer", "value": "1"})
        existing = gql('query($h:String!){ productByHandle(handle:$h){ id } }', {"h": h}).get("productByHandle")
        if existing:
            inp["id"] = existing["id"]
            inp.pop("files")  # don't duplicate media on re-runs
            for vi in variants:
                vi.pop("file", None)
        r = gql(m, {"input": inp}, mutate=True)
        res = r.get("productSet") or {}
        prod = res.get("product") or {}
        print("product", h, res.get("userErrors") or f"{prod.get('id')} ({len(prod.get('variants', {}).get('nodes', []))} variants)")


def step_publish():
    ids = gql('{ products(first:50){ nodes { id handle } } }')["products"]["nodes"]
    for p in ids:
        print("publish", p["handle"], publish(p["id"]))


# ---------------------------------------------------------------- collections
COLLECTIONS = [  # handle, title, rules, any-condition
    ("all-coffee", "All Coffee", [("TYPE", "Single Origin"), ("TYPE", "Blend")], True),
    ("single-origins", "Single Origins", [("TYPE", "Single Origin")], False),
    ("house-blend", "Blends", [("TYPE", "Blend")], False),
    ("brew-gear", "Brew Gear", [("TYPE", "Brew Gear")], False),
    ("subscribable", "Subscribe & Save", [("TAG", "Subscribable")], False),
]
ALL_COFFEE_ORDER = ["ethiopia-guji-hambela", "colombia-huila-el-mirador", "kenya-nyeri-gatomboya",
                    "guatemala-huehuetenango", "hearthside-house-blend"]
MANUAL = ("all-coffee", "single-origins", "subscribable")  # same coffee order everywhere (the builder reads subscribable)


def collections():
    return {c["handle"]: c["id"] for c in gql('{ collections(first:50){ nodes { id handle } } }')["collections"]["nodes"]}


def pid(handle):
    return gql('query($h:String!){ productByHandle(handle:$h){ id } }', {"h": handle})["productByHandle"]["id"]


def step_collections():
    desc = {r["Handle"]: r["Description"] for r in csv.DictReader(open(os.path.join(HERE, "collections.csv"), encoding="utf-8"))}
    have = collections()
    m = """mutation($c: CollectionInput!){ collectionCreate(input:$c){ collection { id handle } userErrors { field message } } }"""
    for handle, title, rules, anyc in COLLECTIONS:
        if handle in have:
            print("collection", handle, "exists"); continue
        c = {"title": title, "handle": handle, "descriptionHtml": f"<p>{desc.get(handle, '')}</p>",
             "sortOrder": "MANUAL" if handle in MANUAL else "BEST_SELLING",
             "ruleSet": {"appliedDisjunctively": anyc,
                         "rules": [{"column": col, "relation": "EQUALS", "condition": val} for col, val in rules]}}
        r = gql(m, {"c": c}, mutate=True)
        res = r["collectionCreate"]
        print("collection", handle, res["userErrors"] or "created")
        if res["collection"]:
            print("  publish", publish(res["collection"]["id"]))
    # What counts toward the free sample (everything sold; not the sample itself). Not published; used by the discount.
    if "rewards-eligible" not in have:
        r = gql(m, {"c": {"title": "Counts toward rewards", "handle": "rewards-eligible",
                          "descriptionHtml": "<p>Everything sold except the free sample. Not published; used by the free-sample discount.</p>",
                          "ruleSet": {"appliedDisjunctively": True, "rules": [
                              {"column": "TYPE", "relation": "EQUALS", "condition": t}
                              for t in ("Single Origin", "Blend", "Brew Gear", "Sampler")]}}}, mutate=True)
        print("collection rewards-eligible", r["collectionCreate"]["userErrors"] or "created")
    # Manual order: Ethiopia, Colombia, Kenya, Guatemala, Hearthside (SHOPIFY_SETUP.md section 5).
    have = collections()
    for handle in MANUAL:
        cid = have[handle]
        r = gql("""mutation($c: CollectionInput!){ collectionUpdate(input:$c){ userErrors { field message } } }""",
                {"c": {"id": cid, "sortOrder": "MANUAL"}}, mutate=True)
        inside = {n["handle"] for n in gql('query($id:ID!){ collection(id:$id){ products(first:50){ nodes { handle } } } }',
                                           {"id": cid})["collection"]["products"]["nodes"]}
        moves = [{"id": pid(h), "newPosition": str(i)} for i, h in enumerate([h for h in ALL_COFFEE_ORDER if h in inside])]
        r = gql("""mutation($id:ID!, $moves:[MoveInput!]!){ collectionReorderProducts(id:$id, moves:$moves){
            job { id } userErrors { field message } } }""", {"id": cid, "moves": moves}, mutate=True)
        print(handle, "order", (r.get("collectionReorderProducts") or {}).get("userErrors") or "ok")


# ---------------------------------------------------------------- pages
SHIPPING_BODY = ("<p>We roast once a week, on Tuesday, and ship on Wednesday, so a bag leaves us the day after it comes out "
                 "of the drum.</p><h2>Cutoff</h2><p>Order by 2 pm Eastern on Monday for that Tuesday's roast. Every product "
                 "page counts down to the next cutoff and shows the arrival window.</p><h2>Shipping</h2><ul><li>Free in the "
                 "US on orders over $45.</li><li>Below that, a flat $6.50 by USPS Ground Advantage.</li><li>Most orders "
                 "arrive 2 to 5 business days after they ship.</li><li>We close for the holidays on Dec 29 and Jan 5; "
                 "orders wait for the next roast.</li></ul><h2>Subscriptions</h2><p>Skip a delivery, swap the coffee, "
                 "change the size or cancel from your account any time before the Monday cutoff. Nothing to call, "
                 "nothing to email.</p><h2>Returns</h2><p>If a coffee isn't for you, tell us within 30 days and we will "
                 "send a different one or refund it, opened bag or not. Gear can come back unused within 30 days for a "
                 "refund.</p>")
BREW_BODY = ("<p>The recipes we use at the tasting bar. Weigh the coffee and the water; it matters more than any gadget.</p>"
             "<h2>Pour-over, step by step</h2><ol><li>Rinse the paper filter with hot water and pour it away.</li><li>Grind "
             "medium-fine, like table salt.</li><li>Bloom: pour twice the coffee's weight in water, wait 40 seconds.</li>"
             "<li>Pour the rest in slow circles, keeping the bed level, to finish around 3:00.</li><li>Too sour, grind "
             "finer; too bitter or slow, grind coarser.</li></ol><h2>This season's recipes</h2><ul><li><strong>ET 01 "
             "Ethiopia Guji Hambela:</strong> Pour-over · 22 g coffee to 350 g water at 94 °C · 3:00</li><li><strong>KE 02 "
             "Kenya Nyeri Gatomboya AA:</strong> Pour-over · 20 g to 320 g at 95 °C · 2:45</li><li><strong>CO 03 Colombia "
             "Huila El Mirador:</strong> Drip or Chemex · 1:16 ratio · 4:00</li><li><strong>GT 04 Guatemala Huehuetenango "
             "La Libertad:</strong> French press · 30 g to 500 g · 4:00, then plunge slowly</li><li><strong>HW 05 "
             "Hearthside House Blend:</strong> Auto drip · 60 g per litre · or espresso, 18 g in, 38 g out</li></ul>")
WHOLESALE_BODY = ("<p>Cafés, offices and restaurants: we roast for about forty partners around Asheville. Write to us with "
                  "your weekly volume and we will send samples.</p>")
PAGES = [  # handle, title, templateSuffix, body
    ("our-story", "Our story", "story", ""),
    ("shipping-returns", "Shipping & returns", "", SHIPPING_BODY),
    ("brew-guides", "Brew guides", "", BREW_BODY),
    ("wholesale", "Wholesale", "", WHOLESALE_BODY),
]


def step_pages():
    have = {p["handle"] for p in gql('{ pages(first:50){ nodes { handle } } }')["pages"]["nodes"]}
    m = """mutation($page: PageCreateInput!){ pageCreate(page:$page){ page { id handle } userErrors { field message } } }"""
    for handle, title, suffix, body in PAGES:
        if handle in have:
            print("page", handle, "exists"); continue
        page = {"title": title, "handle": handle, "body": body, "isPublished": True}
        if suffix:
            page["templateSuffix"] = suffix
        r = gql(m, {"page": page}, mutate=True)
        print("page", handle, r["pageCreate"]["userErrors"] or "ok")


# ---------------------------------------------------------------- menus
def step_menus():
    menus = {m["handle"]: m for m in gql('{ menus(first:20){ nodes { id handle title } } }')["menus"]["nodes"]}
    prods = {p["handle"]: p["id"] for p in gql('{ products(first:50){ nodes { id handle } } }')["products"]["nodes"]}
    pages = {p["handle"]: p["id"] for p in gql('{ pages(first:50){ nodes { id handle } } }')["pages"]["nodes"]}
    colls = collections()
    co = lambda t, h: {"title": t, "type": "COLLECTION", "resourceId": colls[h]}
    pg = lambda t, h: {"title": t, "type": "PAGE", "resourceId": pages[h]}
    pr = lambda t, h: {"title": t, "type": "PRODUCT", "resourceId": prods[h]}
    main = [co("Shop coffee", "all-coffee"), co("Subscriptions", "subscribable"), pr("Pour-over kit", "pour-over-kit"),
            pg("Our story", "our-story")]
    footer = [co("All coffee", "all-coffee"), co("Single origins", "single-origins"),
              pr("House blend", "hearthside-house-blend"), co("Brew gear", "brew-gear")]
    helpm = [pg("Shipping & returns", "shipping-returns"), pg("Brew guides", "brew-guides"),
             {"title": "Manage subscription", "type": "HTTP", "url": "/account"}, pg("Wholesale", "wholesale")]
    if "data-sharing-opt-out" in pages:  # Shopify's privacy-choices link lived in the default footer menu: keep it
        helpm.append(pg("Your privacy choices", "data-sharing-opt-out"))
    shop = [co("All coffee", "all-coffee"), co("Single origins", "single-origins"), co("Blends", "house-blend"),
            co("Brew gear", "brew-gear"), co("Subscribe & save", "subscribable")]
    upd = """mutation($id:ID!, $title:String!, $items:[MenuItemUpdateInput!]!){ menuUpdate(id:$id, title:$title, items:$items){
        menu { handle } userErrors { field message } } }"""
    cre = """mutation($title:String!, $handle:String!, $items:[MenuItemCreateInput!]!){ menuCreate(title:$title, handle:$handle, items:$items){
        menu { handle } userErrors { field message } } }"""
    for handle, title, items in (("main-menu", "Main menu", main), ("footer", "Footer", footer), ("help", "Help", helpm),
                                 ("shop", "Shop", shop)):
        if handle in menus:
            r = gql(upd, {"id": menus[handle]["id"], "title": title, "items": items}, mutate=True)
            print("menu", handle, r["menuUpdate"]["userErrors"] or "updated")
        else:
            r = gql(cre, {"title": title, "handle": handle, "items": items}, mutate=True)
            print("menu", handle, r["menuCreate"]["userErrors"] or "created")


# ---------------------------------------------------------------- discounts
def step_discounts():
    have = {n["discount"]["title"] for n in gql(
        '{ discountNodes(first:50){ nodes { discount { ... on DiscountAutomaticBasic { title } ... on DiscountCodeBasic { title }'
        ' ... on DiscountAutomaticBxgy { title } ... on DiscountAutomaticFreeShipping { title } } } } }')
        ["discountNodes"]["nodes"] if n.get("discount")}
    colls = collections()
    sample = pid("roasters-choice-sample")
    start = "2026-12-01T00:00:00Z"
    auto = ("discountAutomaticBasicCreate", """mutation($d: DiscountAutomaticBasicInput!){ discountAutomaticBasicCreate(automaticBasicDiscount:$d){
        automaticDiscountNode { id } userErrors { field message } } }""")
    bxgy = ("discountAutomaticBxgyCreate", """mutation($d: DiscountAutomaticBxgyInput!){ discountAutomaticBxgyCreate(automaticBxgyDiscount:$d){
        automaticDiscountNode { id } userErrors { field message } } }""")
    code = ("discountCodeBasicCreate", """mutation($d: DiscountCodeBasicInput!){ discountCodeBasicCreate(basicCodeDiscount:$d){
        codeDiscountNode { id } userErrors { field message } } }""")
    freeship = ("discountAutomaticFreeShippingCreate", """mutation($d: DiscountAutomaticFreeShippingInput!){ discountAutomaticFreeShippingCreate(freeShippingAutomaticDiscount:$d){
        automaticDiscountNode { id } userErrors { field message } } }""")
    no_order = {"orderDiscounts": False, "productDiscounts": True, "shippingDiscounts": True}
    jobs = [
        # Two-bag bundle (bag-bundle section): 10% off coffee when 2+ coffee bags are in the bag, one-time purchases.
        (auto, {"title": "Two-bag saving", "startsAt": start,
                "combinesWith": {"orderDiscounts": True, "productDiscounts": True, "shippingDiscounts": True},
                "minimumRequirement": {"quantity": {"greaterThanOrEqualToQuantity": "2"}},
                "customerGets": {"value": {"percentage": 0.10}, "items": {"collections": {"add": [colls["all-coffee"]]}},
                                 "appliesOnOneTimePurchase": True, "appliesOnSubscription": False}}),
        # Reward bar tier 2: the 2 oz sample free at $65. Buy X Get Y, because an amount-off-products discount
        # measures its minimum against the discounted product alone. The theme adds/removes the _gift line itself.
        (bxgy, {"title": "Free 2 oz sample over $65", "startsAt": start, "usesPerOrderLimit": "1",
                "combinesWith": {"orderDiscounts": True, "productDiscounts": True, "shippingDiscounts": True},
                "customerBuys": {"value": {"amount": "65.00"}, "items": {"collections": {"add": [colls["rewards-eligible"]]}}},
                "customerGets": {"value": {"discountOnQuantity": {"quantity": "1", "effect": {"percentage": 1.0}}},
                                 "items": {"products": {"productsToAdd": [sample]}}}}),
        # Reward bar tier 3: 15% off the order at $90.
        (auto, {"title": "15% off orders over $90", "startsAt": start, "combinesWith": no_order,
                "minimumRequirement": {"subtotal": {"greaterThanOrEqualToSubtotal": "90.00"}},
                "customerGets": {"value": {"percentage": 0.15}, "items": {"all": True}}}),
        # Exit-intent offer and the cart countdown: the code the drawer applies while it is held.
        (code, {"title": "WELCOME10 exit offer 10%", "code": "WELCOME10", "startsAt": start, "appliesOncePerCustomer": True,
                "combinesWith": no_order, "context": {"all": "ALL"},
                "customerGets": {"value": {"percentage": 0.10}, "items": {"all": True}}}),
        # Subscription deliveries ship free (the builder promises it; the drawer shows it). Live once a selling plan exists.
        (freeship, {"title": "Free shipping on subscriptions", "startsAt": start,
                    "combinesWith": {"orderDiscounts": True, "productDiscounts": True, "shippingDiscounts": False},
                    "destination": {"all": True}, "appliesOnSubscription": True, "appliesOnOneTimePurchase": False}),
    ]
    for (key, m), d in jobs:
        if d["title"] in have:
            print("discount", d["title"], "exists"); continue
        r = gql(m, {"d": d}, mutate=True)
        errs = (r.get(key) or {}).get("userErrors")
        if errs and any("without the shop using subscriptions" in e["message"] for e in errs):
            # No selling plans yet (needs the Shopify Subscriptions app): every purchase is one-time anyway.
            if key == "discountAutomaticFreeShippingCreate":
                print("discount", d["title"], "skipped: needs a subscriptions app first"); continue
            for k in ("appliesOnSubscription", "appliesOnOneTimePurchase"):
                d["customerGets"].pop(k, None)
            r = gql(m, {"d": d}, mutate=True)
            errs = (r.get(key) or {}).get("userErrors")
        print("discount", d["title"], errs or "ok")


# ---------------------------------------------------------------- shipping
def step_shipping():
    """US flat $6.50 (Standard) plus 'Free shipping' at $45+, the theme's free_shipping_threshold.

    The dev store's own Standard rate ($8, free over $70) uses Shopify's newer rate-range config, which
    deliveryProfileUpdate can't edit, so it is replaced: deleted and created again at $6.50 in the same call."""
    q = """{ deliveryProfiles(first:5){ nodes { id default profileLocationGroups { locationGroup { id }
        locationGroupZones(first:20){ nodes { zone { id name } methodDefinitions(first:20){ nodes { id name
        rateProvider { ... on DeliveryRateDefinition { id price { amount } } } methodConditions { id } } } } } } } } }"""
    m = """mutation($id:ID!, $p: DeliveryProfileInput!){ deliveryProfileUpdate(id:$id, profile:$p){
        profile { id } userErrors { field message } } }"""
    prof = [p for p in gql(q)["deliveryProfiles"]["nodes"] if p["default"]][0]
    for g in prof["profileLocationGroups"]:
        for z in g["locationGroupZones"]["nodes"]:
            ms = z["methodDefinitions"]["nodes"]
            name = z["zone"]["name"]
            upd = lambda zu, delete=(): gql(m, {"id": prof["id"], "p": {"methodDefinitionsToDelete": list(delete), "locationGroupsToUpdate": [
                {"id": g["locationGroup"]["id"], "zonesToUpdate": [dict(zu, id=z["zone"]["id"])]}]}}, mutate=True)
            if any(x["name"] == "Free shipping" for x in ms):
                print("shipping", name, "has Free shipping")
            else:
                r = upd({"methodDefinitionsToCreate": [{
                    "name": "Free shipping", "description": "Orders of $45 or more", "active": True,
                    "rateDefinition": {"price": {"amount": "0.00", "currencyCode": "USD"}},
                    "priceConditionsToCreate": [{"operator": "GREATER_THAN_OR_EQUAL_TO",
                                                 "criteria": {"amount": "45.00", "currencyCode": "USD"}}]}]})
                print("shipping", name, "Free shipping", r["deliveryProfileUpdate"]["userErrors"] or "created")
            std = [x for x in ms if x["name"] == "Standard" and "?" not in x["id"]]
            ok = [x for x in std if not x["methodConditions"] and
                  float(((x.get("rateProvider") or {}).get("price") or {}).get("amount") or 0) == 6.5]
            if ok and len(std) == 1 and not any("?" in x["id"] for x in ms if x["name"] == "Standard"):
                print("shipping", name, "Standard is $6.50"); continue
            r = upd({"methodDefinitionsToCreate": [{"name": "Standard", "description": "USPS Ground Advantage, 2-5 business days",
                                                    "active": True,
                                                    "rateDefinition": {"price": {"amount": "6.50", "currencyCode": "USD"}}}]},
                    [x["id"] for x in std])
            print("shipping", name, "Standard $6.50", r["deliveryProfileUpdate"]["userErrors"] or "replaced")


def step_theme():
    r = gql("""mutation($id:ID!){ themePublish(id:$id){ theme { id name role } userErrors { field message } } }""",
            {"id": THEME_ID}, mutate=True)
    print("theme", r["themePublish"])


STEPS = OrderedDict([("files", step_files), ("defs", step_defs), ("products", step_products), ("publish", step_publish),
                     ("collections", step_collections), ("pages", step_pages), ("menus", step_menus),
                     ("discounts", step_discounts), ("shipping", step_shipping), ("theme", step_theme)])

if __name__ == "__main__":
    for s in (sys.argv[1:] or [k for k in STEPS if k != "theme"]):
        print(f"== {s}")
        STEPS[s]()
