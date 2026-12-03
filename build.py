"""Build the standalone website (docs/) from app.src.html.

app.src.html is the one source file: it is also what gets published as the Claude artifact.
This script adds what a normal website needs and writes:
  docs/index.html            the app, with a real <head>, install metadata and offline support
  docs/sw.js                 service worker: keeps the page, price data and fonts for offline use
  docs/manifest.webmanifest  lets phones and desktop browsers install it as an app
  docs/icons/*.png           app icons
docs/data/*.json (the price history) is kept as is.

Run:  python build.py
"""
import hashlib, json, os, re
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, "docs")
PAIRS = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "EURJPY", "GBPJPY", "EURGBP"]
BG_DARK, BG_LIGHT = "#0b0f15", "#e8ecf1"
UP, DOWN, ACCENT = "#2bbf8d", "#f1625b", "#f0ad3a"

src = open(os.path.join(ROOT, "app.src.html"), encoding="utf-8").read()
data_ver = re.search(r"const DATA_VER = '([^']+)'", src).group(1)

# ---------- index.html ----------
artifact_head_end = '</head><body>\n<title>FX Replay Desk</title>\n<meta name="claude:viewport-fit-sides" content="cover">'
assert src.count(artifact_head_end) == 1, "page head changed: update build.py"
head = (
    '<title>FX Replay Desk</title>'
    '<meta name="description" content="Practise forex on a year of real M15 candles, replayed one candle at a time.">'
    '<link rel="manifest" href="manifest.webmanifest">'
    f'<meta name="theme-color" content="{BG_LIGHT}" media="(prefers-color-scheme: light)">'
    f'<meta name="theme-color" content="{BG_DARK}" media="(prefers-color-scheme: dark)">'
    '<link rel="icon" type="image/png" sizes="32x32" href="icons/favicon-32.png">'
    '<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">'
    '<meta name="mobile-web-app-capable" content="yes">'
    '<meta name="apple-mobile-web-app-capable" content="yes">'
    '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">'
    '<meta name="apple-mobile-web-app-title" content="FX Replay">'
    '</head><body>'
)
page = src.replace(artifact_head_end, head).rstrip()
if page.endswith("</body></html>"):
    page = page[: -len("</body></html>")].rstrip()
assert page.endswith("</script>"), "page end changed: update build.py"
page = page + """
<script>
// Offline support and storage that the browser won't clear on its own (only over http/https).
if (/^https?:$/.test(location.protocol)) {
  if ('serviceWorker' in navigator) addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
}
</script>
</body></html>
"""

# ---------- manifest ----------
manifest = {
    "name": "FX Replay Desk",
    "short_name": "FX Replay",
    "description": "Practise forex on a year of real M15 candles, replayed one candle at a time.",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "background_color": BG_DARK,
    "theme_color": BG_DARK,
    "icons": [
        {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}
manifest_txt = json.dumps(manifest, indent=2)

# ---------- icons: three candles on the app's dark background ----------
def icon(size, full_bleed, inset):
    S = 1024
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if full_bleed:
        d.rectangle([0, 0, S, S], fill=BG_DARK)
    else:
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=BG_DARK)
    # candle layout inside the safe area
    a = S * inset
    box = lambda x0, y0, x1, y1: [a + (S - 2 * a) * x0, a + (S - 2 * a) * y0, a + (S - 2 * a) * x1, a + (S - 2 * a) * y1]
    candles = [  # x centre, wick top, body top, body bottom, wick bottom, colour
        (0.20, 0.30, 0.42, 0.74, 0.86, UP),
        (0.50, 0.14, 0.24, 0.58, 0.70, DOWN),
        (0.80, 0.06, 0.16, 0.44, 0.60, UP),
    ]
    bw, ww = 0.17, 0.035
    for x, wt, bt, bb, wb, col in candles:
        d.rectangle(box(x - ww / 2, wt, x + ww / 2, wb), fill=col)
        d.rounded_rectangle(box(x - bw / 2, bt, x + bw / 2, bb), radius=int(S * 0.02), fill=col)
    d.rounded_rectangle(box(0.04, 0.93, 0.96, 0.97), radius=int(S * 0.01), fill=ACCENT)  # replay bar
    return im.resize((size, size), Image.LANCZOS)

os.makedirs(os.path.join(DOCS, "icons"), exist_ok=True)
icons = {
    "icon-192.png": icon(192, False, 0.20),
    "icon-512.png": icon(512, False, 0.20),
    "maskable-512.png": icon(512, True, 0.24),
    "apple-touch-icon.png": icon(180, True, 0.20),
    "favicon-32.png": icon(32, False, 0.14),
}
for name, im in icons.items():
    out = im if name not in ("apple-touch-icon.png",) else im.convert("RGB")
    out.save(os.path.join(DOCS, "icons", name), optimize=True)

# ---------- service worker ----------
build_id = hashlib.sha1((page + manifest_txt + data_ver).encode()).hexdigest()[:10]
precache = ["./", "manifest.webmanifest"] + ["icons/" + n for n in icons] + [f"data/{p}.json?v={data_ver}" for p in PAIRS]
sw = """// FX Replay Desk service worker (generated by build.py: edit there).
const CACHE = 'fxrd-%(ver)s';
const PRECACHE = %(pre)s;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('fxrd-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
const put = (req, res) => caches.open(CACHE).then(c => c.put(req, res)).catch(() => {});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // the page: newest from the network when online, the saved copy when offline
  if (req.mode === 'navigate') {
    e.respondWith(fetch(req).then(res => { if (res.ok) put('./', res.clone()); return res; })
      .catch(() => caches.match('./')));
    return;
  }
  // price data, icons, manifest: versioned, so the saved copy is always right
  if (url.origin === location.origin) {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => { if (res.ok) put(req, res.clone()); return res; })));
    return;
  }
  // fonts: use the saved copy at once, refresh it in the background
  if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') {
    e.respondWith(caches.match(req).then(hit => {
      const net = fetch(req).then(res => { if (res.ok || res.type === 'opaque') put(req, res.clone()); return res; });
      if (hit) { net.catch(() => {}); return hit; }
      return net;
    }));
  }
});
""" % {"ver": f"{data_ver}-{build_id}", "pre": json.dumps(precache)}

# ---------- write ----------
for name, txt in [("index.html", page), ("sw.js", sw), ("manifest.webmanifest", manifest_txt), (".nojekyll", "")]:
    with open(os.path.join(DOCS, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
missing = [p for p in PAIRS if not os.path.exists(os.path.join(DOCS, "data", p + ".json"))]
assert not missing, f"missing price files: {missing}"
print(f"built docs/ | data {data_ver} | build {build_id} | index {len(page.encode()):,} bytes")
