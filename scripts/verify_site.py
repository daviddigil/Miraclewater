"""Serve download/ locally, measure load time, check layout/SEO/AIO and exercise cart + checkout."""
import functools
import http.server
import json
import os
import re
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = "/home/z/my-project/download"
OUT = "/home/z/my-project/scripts/out"
os.makedirs(OUT, exist_ok=True)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


socketserver.TCPServer.allow_reuse_address = True
srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_address[1]}/index.html"
report = {}
problems = []


def shot(page, name):
    page.wait_for_timeout(350)
    page.screenshot(path=f"{OUT}/{name}.jpg", type="jpeg", quality=60)


def goto_section(page, sel, offset=0):
    page.evaluate("s => { const e = document.querySelector(s); window.scrollTo(0, e.getBoundingClientRect().top + scrollY - 70 + %d); }" % offset, sel)


def load(page):
    page.goto(URL, wait_until="load")
    return page.evaluate("""() => { const n = performance.getEntriesByType('navigation')[0];
      return {ttfb: Math.round(n.responseStart), dcl: Math.round(n.domContentLoadedEventEnd), load: Math.round(n.loadEventEnd),
              transfer: n.transferSize, requests: performance.getEntriesByType('resource').length}; }""")


with sync_playwright() as p:
    browser = p.chromium.launch()

    # ---- load time: unthrottled and on emulated Regular 4G + 4x slower CPU, cache off
    ctx = browser.new_context()
    page = ctx.new_page()
    report["load_local"] = load(page)
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
    cdp.send("Network.emulateNetworkConditions", {
        "offline": False, "latency": 150, "downloadThroughput": 1.6 * 1024 * 1024 / 8,
        "uploadThroughput": 750 * 1024 / 8})
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    report["load_4g_cpu4x"] = load(page)
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
    cdp.send("Network.emulateNetworkConditions", {
        "offline": False, "latency": 0, "downloadThroughput": -1, "uploadThroughput": -1})
    if report["load_4g_cpu4x"]["load"] > 3000:
        problems.append(f"load over 3 s on emulated 4G: {report['load_4g_cpu4x']}")
    ctx.close()

    # ---- static checks on one context
    for name, w, h in (("desktop", 1280, 800), ("tablet", 768, 1024), ("mobile", 375, 800)):
        scale = 0.6 if name == "desktop" else 1
        ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=scale)
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(f"HTTP {r.status} {r.url}") if r.status >= 400 else None)
        page.goto(URL, wait_until="load")
        report[f"{name}_page"] = page.evaluate("""() => ({
            scrollWidth: document.documentElement.scrollWidth, innerWidth: innerWidth,
            height: document.documentElement.scrollHeight, h1: document.querySelectorAll('h1').length})""")
        wide = page.evaluate("""() => [...document.querySelectorAll('body *')].filter(e => {
            if (e.closest('.skip, #cart, dialog, .table-wrap')) { return false; }
            const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1);
          }).slice(0, 8).map(e => e.tagName + '.' + e.className)""")
        report[f"{name}_overflowing"] = wide
        if wide or report[f"{name}_page"]["scrollWidth"] > w:
            problems.append(f"{name}: horizontal overflow: {wide}")
        if errors:
            problems.append(f"{name}: console/network errors: {errors}")

        if name == "desktop":
            text = page.inner_text("body")
            leftovers = [w for w in ("XXX", "TODO", "【", "undefined", "NaN", "|---|", "**") if w in text]
            if leftovers:
                problems.append(f"placeholder-looking strings: {leftovers}")
            a11y = page.evaluate("""() => ({
                unnamedSvg: [...document.querySelectorAll('svg')].filter(s => !s.getAttribute('aria-hidden') && !s.getAttribute('aria-label') && !s.querySelector('title')).length,
                unnamedButtons: [...document.querySelectorAll('button, a')].filter(b => !(b.getAttribute('aria-label') || b.textContent.trim())).map(b => b.id || b.className + ':' + b.textContent),
                tableScroll: [...document.querySelectorAll('.table-wrap')].map(t => t.scrollWidth > t.clientWidth),
                headingJump: [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => +h.tagName[1]).filter((l, i, a) => i && l > a[i - 1] + 1),
                sectionNames: [...document.querySelectorAll('main section, .pin')].map(s => s.id || s.className)})""")
            report["a11y_static"] = a11y
            if a11y["unnamedSvg"] or a11y["unnamedButtons"] or a11y["headingJump"]:
                problems.append(f"a11y structure: {a11y}")
            data = page.evaluate("() => JSON.parse(document.querySelector('script[type=\"application/ld+json\"]').textContent)")
            types = [n["@type"] for n in data["@graph"]]
            report["jsonld_types"] = types
            ld_faq = next(n for n in data["@graph"] if n["@type"] == "FAQPage")["mainEntity"]
            page_faq = page.evaluate("""() => [...document.querySelectorAll('#faq details')].map(d => [d.querySelector('summary').textContent.trim(), d.querySelector('p').textContent.trim()])""")
            report["faq_diff"] = [[a, b] for a, b in zip([[q["name"], q["acceptedAnswer"]["text"]] for q in ld_faq], page_faq) if a != b]
            report["faq_matches_page"] = not report["faq_diff"]
            if report["faq_diff"]:
                problems.append("FAQ JSON-LD differs from visible FAQ")
            mismatches = []
            for n in data["@graph"]:
                if n["@type"] == "Product":
                    key = n["@id"].split("#")[1]
                    shown = page.evaluate("""k => document.querySelector(`.product [data-add="${k}"]`).closest('.product').querySelector('.amt').textContent""", key)
                    if int(shown.strip().replace("₹", "").replace(",", "")) != int(float(n["offers"]["price"])):
                        mismatches.append((key, shown, n["offers"]["price"]))
            if mismatches:
                problems.append(f"JSON-LD price differs from page: {mismatches}")
            report["head"] = page.evaluate("""() => ({title: document.title, titleLen: document.title.length,
                desc: document.querySelector('meta[name=description]').content.length,
                headings: [...document.querySelectorAll('h1,h2')].map(h => h.tagName + ': ' + h.innerText.trim())})""")

            # ---- screenshots, desktop
            shots = [("#top", 0, "d1_hero"), ("#journey", 0, "d2_journey"), ("#benefits", 0, "d3_benefits"),
                     ("#why", 560, "d4_mineral"), ("#shop", 0, "d5_shop"), ("#shop", 900, "d6_shop_oil"),
                     ("#faq", 0, "d7_faq")]
            for sel, off, nm in shots:
                goto_section(page, sel, off)
                shot(page, nm)

            # ---- cart and checkout flow
            page.goto(URL, wait_until="load")
            page.click("[data-add='w750']")
            page.click("[data-buy='oil-30']")
            page.wait_for_timeout(400)
            state = page.evaluate("""() => ({count: document.querySelector('#cartCount').innerText, total: document.querySelector('#cartTotal').innerText,
                 open: document.querySelector('#cart').classList.contains('open'), items: document.querySelectorAll('.cart-item').length})""")
            report["cart_after_add"] = state
            if state != {"count": "2", "total": "₹748", "open": True, "items": 2}:
                problems.append(f"cart state wrong after add: {state}")
            page.click("#cart .cart-item:first-child [data-inc]")
            total = page.inner_text("#cartTotal")
            if total != "₹1,147":
                problems.append(f"cart total after increment: {total}")
            shot(page, "d8_cart")
            page.click("#checkoutBtn")
            page.wait_for_timeout(300)
            if not page.evaluate("() => document.querySelector('#checkout').open"):
                problems.append("checkout dialog did not open")
            page.fill("#fName", "Test Buyer")
            page.fill("#fPhone", "5550100")
            page.fill("#fAddr", "1 Ridge Road")
            page.fill("#fCity", "Springfield")
            page.fill("#fPin", "123456")
            page.click("#placeOrder")
            page.wait_for_timeout(300)
            done = page.evaluate("""() => ({done: !document.querySelector('#orderDone').hidden, id: document.querySelector('#doneId').innerText,
                  eta: document.querySelector('#doneEta').innerText, count: document.querySelector('#cartCount').innerText})""")
            report["order"] = done
            if not done["done"] or not done["id"].startswith("MR-") or done["count"] != "0":
                problems.append(f"order flow: {done}")
            shot(page, "d9_order")
            page.reload(wait_until="load")
            report["pin_bad"] = page.evaluate("""() => { document.querySelector('#pinInput').value = '12a'; document.querySelector('#pinForm').requestSubmit(); return document.querySelector('#pinResult').innerText; }""")
            report["pin_ok"] = page.evaluate("""() => { document.querySelector('#pinInput').value = '123456'; document.querySelector('#pinForm').requestSubmit(); return document.querySelector('#pinResult').innerText; }""")
        elif name == "mobile":
            for sel, off, nm in (("#top", 0, "m1_hero"), ("#journey", 0, "m2_journey"), ("#benefits", 300, "m3_benefits"),
                                ("#shop", 0, "m4_shop"), ("#faq", 300, "m5_faq")):
                goto_section(page, sel, off)
                shot(page, nm)
            page.click("#cartOpenMobile")
            page.wait_for_timeout(400)
            report["mobile_drawer"] = page.evaluate("() => document.querySelector('#cart').getBoundingClientRect().left")
        ctx.close()

    browser.close()
srv.shutdown()

with open(f"{OUT}/verify.json", "w") as f:
    json.dump(report, f, indent=1, ensure_ascii=False)
print(json.dumps(report, indent=1, ensure_ascii=False))
print("\nPROBLEMS:" if problems else "\nNO PROBLEMS FOUND")
for pr in problems:
    print(" -", pr)
sys.exit(1 if problems else 0)
