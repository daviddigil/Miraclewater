"""Resize the 7 uploaded product photos into optimized web JPEGs with distinct names."""
import pathlib
from PIL import Image

SRC = pathlib.Path("/home/z/my-project/upload")
OUT = pathlib.Path("/home/z/my-project/app/public/img")
OUT.mkdir(parents=True, exist_ok=True)

# Mapping from upload order (VLM identification) to product key
NAMES = {
    "1797716180525": "water-250",   # 250 ml glass bottle
    "1797716186762": "water-750",   # 750 ml glass bottle
    "1797716194121": "water-5l",    # 5 L glass jug
    "1797716199842": "oil-30",      # 30 ml golden oil dropper bottle
    "1797716204249": "oil-100",     # 100 ml golden oil dropper bottle
    "1797716207366": "oil-100-alt", # second oil photo (on wet stone)
    "1797716214304": "stone",       # dark smooth miracle stone on rock
}

for f in sorted(SRC.glob("*.png")):
    key = None
    for stamp, k in NAMES.items():
        if stamp in f.name:
            key = k
            break
    if not key:
        print("skip", f.name)
        continue
    im = Image.open(f).convert("RGB")
    # product shots are portrait 864x1152; keep aspect, cap height 900 for web
    im.thumbnail((720, 900), Image.LANCZOS)
    out = OUT / f"{key}.jpg"
    im.save(out, "JPEG", quality=82, optimize=True, progressive=True)
    print(out.name, im.size, out.stat().st_size // 1024, "KB")
