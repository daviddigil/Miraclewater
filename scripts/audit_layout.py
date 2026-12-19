"""Geometric + visual audit of the rendered page: clipping, overlaps, SVG label fit, contrast, touch targets, blank art."""
import functools
import http.server
import io
import json
import os
import socketserver
import sys
import threading

from PIL import Image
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

AUDIT = r"""() => {
  const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) { return null; } const p = m[1].split(/[,\/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const lum = ({ r, g, b }) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
  const bgOf = el => { let e = el; while (e) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c.a > 0) { return c.a < 1 || getComputedStyle(e).backgroundImage !== 'none' ? null : c; } e = e.parentElement; } return { r: 255, g: 255, b: 255 }; };
  const inter = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 2 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 2;
  const out = { clipped: [], btnOverflow: [], lowContrast: [], overlaps: [], smallTargets: [], svgText: [] };

  for (const e of document.querySelectorAll('body *')) {
    if (e.closest("svg, script, style, dialog:not([open]), #cart") || e.matches(".pin form label")) { continue; }
    const s = getComputedStyle(e);
    if ((s.overflowX === 'hidden' || s.overflowX === 'clip') && e.clientWidth > 0 && e.scrollWidth > e.clientWidth + 1) { out.clipped.push(e.tagName + '.' + e.className); }
    const own = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (own && vis(e)) {
      const fg = parse(s.color), bg = bgOf(e);
      if (fg && bg && fg.a >= 1) {
        const ratio = (Math.max(lum(fg), lum(bg)) + .05) / (Math.min(lum(fg), lum(bg)) + .05);
        const size = parseFloat(s.fontSize), bold = +s.fontWeight >= 700;
        if (ratio < (size >= 24 || (bold && size >= 18.66) ? 3 : 4.5)) { out.lowContrast.push({ el: e.tagName + '.' + e.className, text: e.textContent.trim().slice(0, 28), fg: s.color, bg: `rgb(${bg.r},${bg.g},${bg.b})`, ratio: +ratio.toFixed(2), size }); }
      }
    }
  }
  for (const b of document.querySelectorAll('.btn, button, .kbd, .tag, .fact, .price .amt, h1, h2, h3, summary')) {
    if (b.closest('dialog:not([open]), #cart') || !vis(b)) { continue; }
    if (b.scrollWidth > b.clientWidth + 1 && !b.closest('.table-wrap')) { out.btnOverflow.push(b.tagName + '.' + b.className + ': ' + b.textContent.trim().slice(0, 30) + ` ${b.scrollWidth}>${b.clientWidth}`); }
  }
  for (const t of document.querySelectorAll('button, summary, input, a.btn')) {
    if (t.closest('dialog:not([open]), #cart') || !vis(t)) { continue; }
    const r = t.getBoundingClientRect();
    if (r.height < 40 || r.width < 32) { out.smallTargets.push(`${t.tagName}.${t.className} ${Math.round(r.width)}x${Math.round(r.height)} ${t.textContent.trim().slice(0, 20)}`); }
  }
  const boxes = ['.product', '.card', '.steps li', '.oil', '.hero .wrap', '.pin .wrap', '.delivery-strip li', '.foot-base', '.step-top', '.hero-actions', '.pin form', '.drawer-foot', '.answer'];
  for (const sel of boxes) {
    for (const c of document.querySelectorAll(sel)) {
      const kids = [...c.children].filter(k => vis(k) && getComputedStyle(k).position !== 'absolute');
      for (let i = 0; i < kids.length; i++) { for (let j = i + 1; j < kids.length; j++) {
        if (inter(kids[i].getBoundingClientRect(), kids[j].getBoundingClientRect())) { out.overlaps.push(`${sel}: ${kids[i].tagName}.${kids[i].className} x ${kids[j].tagName}.${kids[j].className}`); }
      } }
    }
  }
  for (const tag of document.querySelectorAll('.tag')) { for (const k of tag.parentElement.children) { if (k !== tag && k.tagName !== 'FIGURE' && inter(k.getBoundingClientRect(), tag.getBoundingClientRect())) { out.overlaps.push(`tag x ${k.tagName}.${k.className}`); } } }
  for (const svg of document.querySelectorAll('svg')) {
    const labels = [...svg.querySelectorAll('rect')].filter(r => /251,\s*248,\s*241/.test(getComputedStyle(r).fill));
    for (const t of svg.querySelectorAll('text')) {
      const b = t.getBBox(), cx = b.x + b.width / 2, cy = b.y + b.height / 2;
      const lab = labels.find(l => { const lb = l.getBBox(); return cx >= lb.x && cx <= lb.x + lb.width && cy >= lb.y && cy <= lb.y + lb.height; });
      if (!lab || b.width > lab.getBBox().width - 4 || b.x < lab.getBBox().x + 2 || b.x + b.width > lab.getBBox().x + lab.getBBox().width - 2) { out.svgText.push({ svg: svg.getAttribute('aria-label') || svg.id || 'icon', text: t.textContent, textW: +b.width.toFixed(1), labelW: lab ? +lab.getBBox().width.toFixed(1) : null }); }
    }
  }
  for (const k of Object.keys(out)) { out[k] = out[k].slice(0, 15); }
  return out;
}"""

ART = r"""() => [...document.querySelectorAll('.hero-art svg, .oil svg, .product figure svg')].map(s => {
  const r = s.getBoundingClientRect(); return { label: s.closest('.hero-art') ? 'hero-art' : (s.getAttribute('aria-label') || s.id), w: Math.round(r.width), h: Math.round(r.height), drawn: r.width > 20 && r.height > 20 }; })"""


def art_stats(png):
    im = Image.open(io.BytesIO(png)).convert("RGB")
    colors = im.getcolors(maxcolors=100000) or []
    bg = max(colors)[1] if colors else (255, 255, 255)
    px = im.load()
    w, h = im.size
    non_bg = sum(1 for x in range(0, w, 2) for y in range(0, h, 2) if sum(abs(px[x, y][i] - bg[i]) for i in range(3)) > 24)
    return {"size": im.size, "distinct_colors": len(colors), "non_background_ratio": round(non_bg / ((w // 2) * (h // 2) or 1), 3)}


problems = []
report = {}
with sync_playwright() as p:
    browser = p.chromium.launch()
    for name, w, h in (("desktop", 1280, 800), ("tablet", 768, 1024), ("mobile", 375, 800)):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        page.goto(URL, wait_until="load")
        page.mouse.wheel(0, 300)  # force layout of the whole page
        page.wait_for_timeout(200)
        res = page.evaluate(AUDIT)
        report[name] = res
        for k, v in res.items():
            if v:
                problems.append(f"{name}/{k}: {json.dumps(v, ensure_ascii=False)}")
        if name == "desktop":
            arts = page.evaluate(ART)
            for a in arts:
                info = page.evaluate("""l => { const s = [...document.querySelectorAll('svg')].find(x => (x.closest('.hero-art') ? 'hero-art' : (x.getAttribute('aria-label') || x.id)) === l);
                    s.scrollIntoView({ block: 'center' }); return l; }""", a["label"])
                page.wait_for_timeout(150)
                handle = page.evaluate_handle("""l => [...document.querySelectorAll('svg')].find(x => (x.closest('.hero-art') ? 'hero-art' : (x.getAttribute('aria-label') || x.id)) === l)""", a["label"])
                st = art_stats(handle.as_element().screenshot())
                report.setdefault("art", []).append({**a, **st})
                if st["non_background_ratio"] < 0.08 or st["distinct_colors"] < 6:
                    problems.append(f"art looks blank: {a['label']} {st}")
            full = page.screenshot(full_page=True, type="jpeg", quality=40)
            st = art_stats(full)
            report["full_page"] = {**st, "blank_ratio_ok": st["non_background_ratio"] > 0.15}
            if st["non_background_ratio"] <= 0.15:
                problems.append(f"full page looks blank: {st}")
        ctx.close()
    browser.close()
srv.shutdown()

with open(f"{OUT}/audit.json", "w") as f:
    json.dump(report, f, indent=1, ensure_ascii=False)
print(json.dumps(report, indent=1, ensure_ascii=False)[:6000])
print("\nPROBLEMS:" if problems else "\nNO PROBLEMS FOUND")
for pr in problems:
    print(" -", pr)
sys.exit(1 if problems else 0)
