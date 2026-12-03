#!/usr/bin/env python3
"""Screenshot every external link on the main pages, for the hover previews.
Run from the site root: python3 tools/previews.py   (needs Google Chrome and Pillow)
Writes images/previews/<id>.jpg and previews.json (url -> image path)."""
import hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image

PAGES = ["index.html", "work.html", "ideas.html", "cv.html", "reading.html"]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
out = Path("images/previews"); out.mkdir(parents=True, exist_ok=True)
mapping = json.loads(Path("previews.json").read_text()) if Path("previews.json").exists() else {}
urls = []
for page in PAGES:
    main = re.search(r"<main.*?</main>", Path(page).read_text(), re.S).group(0)
    for u in re.findall(r'href="(https?://[^"]+)"', main):
        if u not in urls: urls.append(u)
for u in urls:
    name = hashlib.sha1(u.encode()).hexdigest()[:12] + ".jpg"
    if (out / name).exists() and "--force" not in sys.argv:
        mapping[u] = "/images/previews/" + name; continue
    with tempfile.TemporaryDirectory() as d:
        png = Path(d) / "s.png"
        try:
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=8000",
                            "--window-size=1200,800", f"--screenshot={png}", u], capture_output=True, timeout=40)
        except subprocess.TimeoutExpired:
            pass
        if not png.exists(): print("failed", u); continue
        im = Image.open(png).convert("RGB"); im.thumbnail((720, 480)); im.save(out / name, quality=72)
    mapping[u] = "/images/previews/" + name; print("ok", u)
Path("previews.json").write_text(json.dumps({u: mapping[u] for u in urls if u in mapping}, indent=1))
