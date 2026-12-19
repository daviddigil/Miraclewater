"""Concatenate scripts/site/*.html parts into a single self-contained page in download/."""
import glob
import json
import re
import sys

PARTS = sorted(glob.glob(sys.argv[1] if len(sys.argv) > 1 else "/home/z/my-project/scripts/site/*.html"))
OUT = sys.argv[2] if len(sys.argv) > 2 else "/home/z/my-project/download/index.html"

html = "".join(open(p, encoding="utf-8").read() for p in PARTS)

# Sanity checks on the merged page
errors = []
for m in re.finditer(r"<script type=\"application/ld\+json\">(.*?)</script>", html, re.S):
    try:
        json.loads(m.group(1))
    except Exception as e:
        errors.append(f"bad JSON-LD: {e}")
ids = re.findall(r"\sid=\"([^\"]+)\"", html)
dups = sorted({i for i in ids if ids.count(i) > 1})
if dups:
    errors.append(f"duplicate ids: {dups}")
for frag in set(re.findall(r'href="#([^"]+)"', html)):
    if frag not in ids:
        errors.append(f"broken anchor: #{frag}")
if re.search(r"<script[^>]*\ssrc=|<img[^>]*\ssrc=|<link(?![^>]*rel=\"canonical\")[^>]*href=\"https?:|@import|url\(\s*['\"]?https?:|<iframe|<video|<source", html):
    errors.append("external resource found")
minerals = [180, 84, 42, 31, 18, 12]
print("sum of listed minerals (TDS):", sum(minerals), "| per-100ml:",
      [round(x / (y / 100), 2) for x, y in ((12, 250), (29, 750), (89, 5000))])
if errors:
    sys.exit("BUILD CHECK FAILED:\n" + "\n".join(errors))

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print(f"wrote {OUT}: {len(html.encode('utf-8')) / 1024:.1f} KB, {len(ids)} ids, {html.count('<section')} sections")
