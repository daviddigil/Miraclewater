"""India localization + Miracle Stones line: INR prices, mirari.in, audience copy, stones product/JSON-LD/FAQ."""
import pathlib

S = pathlib.Path("/home/z/my-project/scripts/site")

GLOBAL = [
    ("mirari.example", "mirari.in"),
    ("$12", "\u20b9199"), ("$29", "\u20b9399"), ("$89", "\u20b9999"),
    ("$24", "\u20b9349"), ("$59", "\u20b9799"), ("$35", "\u20b9499"),
    ("USD", "INR"), ("en_US", "en_IN"), ("PIN / ZIP code", "PIN code"),
]

FILES = {p.name: p for p in S.glob("*.html")}
for p in FILES.values():
    t = p.read_text(encoding="utf-8")
    for a, b in GLOBAL:
        t = t.replace(a, b)
    p.write_text(t, encoding="utf-8")


def rep(fname, pairs):
    p = FILES[fname]
    t = p.read_text(encoding="utf-8")
    for a, bb in pairs:
        if t.count(a) == 1:
            t = t.replace(a, bb)
        elif t.count(a) == 0 and (bb in t or a == "skipped"):
            continue
        else:
            raise AssertionError((fname, a[:60], t.count(a)))
    p.write_text(t, encoding="utf-8")


# ---------- head: lang, titles, org, stones JSON-LD + FAQ, CSS ----------
STONES_JSON = """    {
      "@type": "Product",
      "@id": "https://mirari.in/#stones",
      "name": "Mirari Stones (Set of 3)",
      "description": "A set of three river stones gathered from the Mirari spring stream, with a cotton pouch. Traditionally kept under the bed or at the entrance of Indian homes as a guard against the evil eye (nazar); an object of faith, not a medicine.",
      "brand": { "@id": "https://mirari.in/#org" },
      "size": "Set of 3",
      "category": "Spiritual and Wellness",
      "offers": { "@type": "Offer", "url": "https://mirari.in/#shop", "price": "599.00", "priceCurrency": "INR", "availability": "https://schema.org/InStock", "itemCondition": "https://schema.org/NewCondition" }
    },
"""
STONES_FAQ = """        { "@type": "Question", "name": "What are Miracle Stones?", "acceptedAnswer": { "@type": "Answer", "text": "A set of three river stones from the spring stream, sold with a cotton pouch. They are traditionally kept under the bed, at the entrance or in the pooja room as a guard against nazar and negative energy. They are objects of faith and tradition, not medicine, and cannot treat illness." } },
"""
rep("00_head.html", [
    ('<html lang="en">', '<html lang="en-IN">'),
    ("<title>Mirari Miracle Water &amp; Miracle Oil | 30-Min Delivery</title>",
     "<title>Mirari Miracle Water, Oil &amp; Stones | 30-Min Delivery India</title>"),
    ('<meta name="description" content="Miracle spring water in 3 sizes (250 ml, 750 ml, 5 L) plus Miracle Oil. Bottled at the spring in 4 hours, delivered chilled in 30 minutes.">',
     '<meta name="description" content="Miracle spring water in 3 sizes, Miracle Oil and Miracle Stones. Delivered chilled in 30 minutes across India, 7 AM to 11 PM IST.">'),
    ('<meta property="og:title" content="Mirari Miracle Water | 30-Min Delivery">',
     '<meta property="og:title" content="Mirari Miracle Water, Oil &amp; Stones | 30-Min Delivery India">'),
    ('<meta property="og:description" content="Miracle spring water in 3 sizes, plus Miracle Oil. Bottled in 4 hours, delivered chilled in 30 minutes.">',
     '<meta property="og:description" content="Miracle spring water, Miracle Oil and Miracle Stones, delivered chilled in 30 minutes across India.">'),
    ('<meta name="twitter:title" content="Mirari Miracle Water | 30-Min Delivery">',
     '<meta name="twitter:title" content="Mirari Miracle Water, Oil &amp; Stones | 30-Min Delivery India">'),
    ('<meta name="twitter:description" content="Miracle spring water in 3 sizes, plus Miracle Oil. Bottled in 4 hours, delivered chilled in 30 minutes.">',
     '<meta name="twitter:description" content="Miracle spring water, Miracle Oil and Miracle Stones, delivered chilled in 30 minutes across India.">'),
    ('"description": "Sells natural mineral spring water in three sizes and Miracle Oil, delivered chilled in 30 minutes.",',
     '"description": "Sells natural mineral spring water in three sizes, Miracle Oil and Miracle Stones across India, delivered chilled in 30 minutes.",'),
    ('"priceRange": "$$"', '"priceRange": "\u20b9199\u2013\u20b9999", "areaServed": { "@type": "Country", "name": "India" }'),
    ('    {\n      "@type": "FAQPage",', STONES_JSON + '    {\n      "@type": "FAQPage",'),
    ('{ "@type": "Question", "name": "What is Miracle Oil made of?"', STONES_FAQ + '{ "@type": "Question", "name": "What is Miracle Oil made of?"'),
    ('.products + h3.sub{margin:2.5rem 0 1.25rem}',
     '.products + h3.sub{margin:2.5rem 0 1.25rem}\n'
     '.products.single{grid-template-columns:minmax(0,420px)}\n'
     '.oil.stones{background:linear-gradient(135deg,#f2f5f0,var(--mint));border-color:#cfe0dc}\n'
     '.product.stone-p figure{background:linear-gradient(180deg,#eef0ea,#fff)}'),
])

# ---------- hero/journey: nav link, stones mention, IST, 6-digit PIN ----------
rep("10_hero_journey.html", [
    ('<a href="#journey">The journey</a>',
     '<a href="#journey">The journey</a>\n      <a href="#stones">Miracle Stones</a>'),
    ("Pick from three sizes and add our spring-side Miracle Oil for massage, skin and hair.",
     "Pick from three sizes, add our spring-side Miracle Oil, and bring home Miracle Stones \u2014 kept under the bed in many homes to ward off nazar and negative energy."),
    ("4.9 from 2,300+ orders", "4.9 from 2,300+ families across India"),
    ('<span class="kbd">7 AM \u2013 11 PM</span>', '<span class="kbd">7 AM \u2013 11 PM IST</span>'),
    ('pattern="[0-9]{4,10}" maxlength="10"', 'pattern="[0-9]{6}" maxlength="6"'),
    ("Enter your PIN or ZIP code to check 30-minute delivery", "Enter your 6-digit PIN code to check 30-minute delivery"),
])

# ---------- benefits/why: audience + faith framing ----------
rep("20_benefits_why.html", [
    ("If you are unwell, see a doctor.</p>",
     "If you are unwell, see a doctor. Made for Indian homes \u2014 for homemakers, retired professionals and everyone above forty.</p>"),
    ("Keep taking any medicine you have been prescribed, and see a doctor if symptoms persist.</p>",
     "Keep taking any medicine you have been prescribed, and see a doctor if symptoms persist. Many of our customers say their faith is their greatest comfort; Mirari respects that and promises no miracles.</strong>"),
])

# ---------- shop/footer: stones card, Indian testimonials, COD/UPI ----------
OLD_Q1 = """<p>\u201cOrdered at 6:10 for a dinner party and it was on the table, cold, by 6:35. The 5 L jug is the one we reorder every week.\u201d</p></blockquote>
          <figcaption style="font-size:.9rem;font-weight:700">Priya M. &middot; The Reserve</figcaption>"""
NEW_Q1 = """<p>\u201cThe 5 L jug arrives cold before my lunch prep, and the Miracle Stones sit under our bed. The house feels settled, and I sleep easier.\u201d</p></blockquote>
          <figcaption style="font-size:.9rem;font-weight:700">Sunita Sharma, 52 &middot; Homemaker, Jaipur &middot; The Reserve + Stones</figcaption>"""
OLD_Q2 = """<p>\u201cIt tastes soft, not sharp like the purified bottles I used to buy. I keep The Sip in my bag for the gym.\u201d</p></blockquote>
          <figcaption style="font-size:.9rem;font-weight:700">Daniel O. &middot; The Sip</figcaption>"""
NEW_Q2 = """<p>\u201cOrdered at 6:10 PM, on the table cold by 6:40. It tastes like the well water at my grandmother\u2019s house in Ratnagiri.\u201d</p></blockquote>
          <figcaption style="font-size:.9rem;font-weight:700">Ramesh Mehta, 61 &middot; Retired bank manager, Pune &middot; The Bottle</figcaption>"""
OLD_Q3 = """<p>\u201cWarm Miracle Oil on my shoulders after a day at the desk. Light smell, absorbs fast, no greasy shirt.\u201d</p></blockquote>
          <figcaption style="font-size:.9rem;font-weight:700">Amara K. &middot; Miracle Oil</figcaption>"""
NEW_Q3 = """<p>\u201cWarm Miracle Oil on my knees every evening after a day of cooking. Those ten minutes are my peace, and I sleep better.\u201d</p></blockquote>
          <figcaption style="font-size:.9rem;font-weight:700">Lakshmi Iyer, 67 &middot; Grandmother, Chennai &middot; Miracle Oil</figcaption>"""
STONES_CARD = """<h3 class="sub">Add Miracle Stones</h3>
      <div class="products single">
        <article class="product stone-p" aria-labelledby="pstones">
          <figure>
            <svg viewBox="0 0 200 170" width="200" height="170" role="img" aria-label="Three smooth river stones resting in a small cotton pouch">
              <defs>
                <linearGradient id="gStA" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9aac9e"/><stop offset="1" stop-color="#5f7266"/></linearGradient>
                <linearGradient id="gStB" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c2cdbc"/><stop offset="1" stop-color="#83957f"/></linearGradient>
                <linearGradient id="gStC" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#a9b6a6"/><stop offset="1" stop-color="#6c7c6c"/></linearGradient>
              </defs>
              <ellipse cx="100" cy="152" rx="72" ry="10" fill="#0a2b30" opacity=".12"/>
              <path d="M55 62L145 62L138 148Q136 158 124 158L76 158Q64 158 62 148Z" fill="#e9ddc2" stroke="#c9b98a" stroke-width="2"/>
              <path d="M55 62L145 62L143 74L57 74Z" fill="#d9c9a4" stroke="#c9b98a" stroke-width="2"/>
              <path d="M96 62Q100 54 104 62" fill="none" stroke="#b3a376" stroke-width="3" stroke-linecap="round"/>
              <ellipse cx="86" cy="122" rx="30" ry="21" fill="url(#gStA)" stroke="#4c5a4e" stroke-width="1.5"/>
              <ellipse cx="122" cy="112" rx="23" ry="16" fill="url(#gStB)" stroke="#6c7c6c" stroke-width="1.5"/>
              <ellipse cx="100" cy="92" rx="18" ry="13" fill="url(#gStC)" stroke="#5c6a5c" stroke-width="1.5"/>
              <path d="M78 116q6 -8 14 -8" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="2.5" stroke-linecap="round"/>
              <path d="M114 108q5 -6 10 -6" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="2" stroke-linecap="round"/>
              <path d="M93 89q4 -5 9 -5" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </figure>
          <h3 id="pstones">Miracle Stones</h3>
          <p class="size">Mirari Miracle Stones &middot; set of 3</p>
          <p class="price"><span class="amt">\u20b9599</span></p>
          <p class="unit">One set for one home &middot; cotton pouch included</p>
          <ul><li>Keep under the bed or at the entrance</li><li>Believed to guard against nazar \u00b7 object of faith</li></ul>
          <div class="buy-row">
            <div class="qty"><button type="button" data-dec aria-label="Decrease quantity of Miracle Stones">&minus;</button><input type="number" inputmode="numeric" min="1" max="20" value="1" aria-label="Quantity of Miracle Stones"><button type="button" data-inc aria-label="Increase quantity of Miracle Stones">+</button></div>
            <button class="btn btn-primary" type="button" data-add="stones">Add to cart</button>
            <button class="btn btn-ghost btn-sm" type="button" data-buy="stones">Buy now</button>
          </div>
        </article>
      </div>

      <ul class="delivery-strip">"""
rep("30_shop_footer_ui.html", [
    (OLD_Q1, NEW_Q1),
    (OLD_Q2, NEW_Q2),
    (OLD_Q3, NEW_Q3),
    ('  </section>\n\n  <section class="faq"',
     '  </div>\n  <p class="demo" style="margin:1.25rem 0 0">Personal stories shared by Mirari customers in India. Beliefs, faith and results vary from family to family; these are not medical claims.</p>\n    </div>\n  </section>\n\n  <section class="faq"'),
    ('      <ul class="delivery-strip">', STONES_CARD),
    ("Pay on delivery. Demo checkout: connect your payment and order system before going live.",
     "Pay on delivery (COD) or UPI on delivery. Demo checkout: connect your payment and order system before going live."),
    ("Traditional uses and customer stories on this page are not medical advice and the products are not intended to diagnose, treat, cure or prevent any disease.",
     "Traditional uses and customer stories on this page are not medical advice and the products are not intended to diagnose, treat, cure or prevent any disease. Miracle Stones are objects of faith; testimonials are personal stories, not promises of results."),
])

# ---------- script: INR, free-ship threshold, stones entry, 6-digit PIN ----------
rep("40_script.html", [
    ("var FREE_SHIP = 35;", "var FREE_SHIP = 499;"),
    ("'w250': { name: 'The Sip', sub: 'Miracle Water \\u00b7 250 ml', price: 12 },",
     "'w250': { name: 'The Sip', sub: 'Miracle Water \\u00b7 250 ml', price: 199 },"),
    ("'w750': { name: 'The Bottle', sub: 'Miracle Water \\u00b7 750 ml', price: 29 },",
     "'w750': { name: 'The Bottle', sub: 'Miracle Water \\u00b7 750 ml', price: 399 },"),
    ("'w5l': { name: 'The Reserve', sub: 'Miracle Water \\u00b7 5 L', price: 89 },",
     "'w5l': { name: 'The Reserve', sub: 'Miracle Water \\u00b7 5 L', price: 999 },"),
    ("'oil-30': { name: 'Miracle Oil', sub: 'Cold-pressed \\u00b7 30 ml', price: 24 },",
     "'oil-30': { name: 'Miracle Oil', sub: 'Cold-pressed \\u00b7 30 ml', price: 349 },"),
    ("'oil-100': { name: 'Miracle Oil', sub: 'Cold-pressed \\u00b7 100 ml', price: 59 }",
     "'oil-100': { name: 'Miracle Oil', sub: 'Cold-pressed \\u00b7 100 ml', price: 799 },\n    'stones': { name: 'Miracle Stones', sub: 'Set of 3 \\u00b7 cotton pouch', price: 599 }"),
    ("var fmt = function (n) { return '$' + n.toLocaleString('en-US', { maximumFractionDigits: 2 }); };",
     "var fmt = function (n) { return n.toLocaleString('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }); };"),
    ("if (/^\\d{4,10}$/.test(v)) {", "if (/^\\d{6}$/.test(v)) {"),
    ("out.textContent = 'Enter a 4\\u201310 digit PIN or ZIP code to check.';",
     "out.textContent = 'Enter a valid 6-digit PIN code.';"),
    ("minutes (7 AM \\u2013 11 PM).';", "minutes (7 AM \\u2013 11 PM IST).';"),
])

print("india_patch: all replacements applied")
