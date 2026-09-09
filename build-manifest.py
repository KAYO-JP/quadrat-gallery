#!/usr/bin/env python3
"""
QUADRAT gallery - build step.

1. (optional) Optimises full-size images from  assets/_originals/**  into
   web-sized JPGs in  assets/works/**  , mirroring the folder tree.
2. Scans  assets/works/**  and writes  assets/works.js  , which the page reads.

Folder path = metadata. Example:
    assets/works/postcards/2023/sunrise.jpg
      -> category "postcards", year 2023, title "Sunrise"
    assets/works/mochimono/1/teacup.jpg
      -> category "mochimono", series 1, title "Teacup"

Filename hints:
    a name containing "nobg", "nonebg" or "cutout" -> shown floating, no frame.

Optional  assets/meta.csv  (columns: file,title,artist,year,medium,family,cutout)
can override any field. "file" may be the full relative path or just the name.

Run by double-clicking  build.command  (or:  python3 build-manifest.py ).
"""

import csv
import datetime
import json
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata

ROOT = os.path.dirname(os.path.abspath(__file__))
ORIGINALS = os.path.join(ROOT, "assets", "_originals")
WORKS = os.path.join(ROOT, "assets", "works")
META = os.path.join(ROOT, "assets", "meta.csv")
FAMILIES = os.path.join(ROOT, "assets", "families.csv")
OUT = os.path.join(ROOT, "assets", "works.js")
TRIM_SWIFT = os.path.join(ROOT, "trim.swift")
TRIM_BIN = os.path.join(ROOT, "bin", "trim")

EXTS = (".jpg", ".jpeg", ".png", ".webp")
SRC_EXTS = EXTS

MAX_EDGE = 1000          # opaque photos -> jpeg, long edge
JPEG_QUALITY = 78
TRIM_EDGE = 1000         # transparent works -> trimmed + webp, long edge
WEBP_QUALITY = 72
ALPHA_THRESHOLD = 8      # alpha <= this counts as fully transparent when trimming

CWEBP = shutil.which("cwebp") or next(
    (p for p in ("/usr/local/bin/cwebp", "/opt/homebrew/bin/cwebp") if os.path.exists(p)),
    None)   # None until `brew install webp`
DATE_PREFIX_RE = re.compile(r"^\d{4}([-_]\d{1,2}){0,2}[-_ ]*")
NOISE_RE = re.compile(
    r"(?i)(no-?ne?bg|nobg|cut-?out|vector|リサイズ|サイズ変更済み|\d{3,4}x\d{3,4})")
LEAD_RE = re.compile(
    r"(?i)^(img|dsc[n]?|photo|scan|postcard|material[_ ]?goods\d*)[\s_\-]*")
TAIL_NUM_RE = re.compile(r"[_\-\s]*(\d{1,4})\s*$")
CAT_LABEL = {
    "postcards": "Postcards", "a4": "A4", "canvas": "Canvas", "digital-art": "Digital Art",
    "working-people": "Working People", "mochimono": "MOCHIMONO", "kao": "KAO", "other": "Other",
}

os.makedirs(WORKS, exist_ok=True)


def is_img(name):
    return name.lower().endswith(EXTS) and not name.startswith(".")


def slug(stem):
    """ASCII, url-safe filename stem (drops spaces / Japanese / punctuation)."""
    s = unicodedata.normalize("NFKD", stem)
    s = s.encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9._-]+", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-._")
    return s or "img"


def has_alpha(path):
    try:
        r = subprocess.run(["sips", "-g", "hasAlpha", path],
                           capture_output=True, text=True)
        return "hasAlpha: yes" in r.stdout
    except Exception:
        return False


def web_name(name, alpha=False):
    return slug(os.path.splitext(name)[0]) + (".webp" if alpha else ".jpg")


def web_dst(rel, alpha=False):
    d, b = os.path.dirname(rel), os.path.basename(rel)
    return os.path.join(WORKS, d, web_name(b, alpha)) if d else os.path.join(WORKS, web_name(b, alpha))


def tidy():
    """Url-safe existing filenames (keep the extension)."""
    renamed = 0
    for base, _dirs, files in os.walk(WORKS):
        for name in list(files):
            if not is_img(name):
                continue
            stem, ext = os.path.splitext(name)
            want = slug(stem) + ext.lower()
            if want == name:
                continue
            src, dst = os.path.join(base, name), os.path.join(base, want)
            n, ws = 2, slug(stem)
            while os.path.exists(dst) and os.path.abspath(dst) != os.path.abspath(src):
                dst = os.path.join(base, f"{ws}-{n}{ext.lower()}"); n += 1
            os.rename(src, dst)
            renamed += 1
    if renamed:
        print(f"Renamed {renamed} file(s) to url-safe names.")


def build_trim_bin():
    if os.path.isfile(TRIM_BIN) and os.path.getmtime(TRIM_BIN) >= os.path.getmtime(TRIM_SWIFT):
        return True
    os.makedirs(os.path.dirname(TRIM_BIN), exist_ok=True)
    r = subprocess.run(["swiftc", "-O", TRIM_SWIFT, "-o", TRIM_BIN],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("  could not compile trim.swift:\n" + r.stderr)
        return False
    return True


def optimise():
    if not os.path.isdir(ORIGINALS):
        return
    jpeg_jobs, webp_jobs = [], []       # (src, dst, rel)
    for base, _dirs, files in os.walk(ORIGINALS):
        for name in files:
            if not is_img(name):
                continue
            src = os.path.join(base, name)
            rel = os.path.relpath(src, ORIGINALS)
            jpgd, webpd = web_dst(rel, False), web_dst(rel, True)
            cur = webpd if os.path.exists(webpd) else (jpgd if os.path.exists(jpgd) else None)
            alpha = None
            if cur and os.path.getmtime(cur) >= os.path.getmtime(src):
                if cur == webpd or not CWEBP:
                    continue                       # up to date (skip alpha probe)
                alpha = has_alpha(src)             # a .jpg that might need to become .webp
                if not alpha:
                    continue
            if alpha is None:
                alpha = has_alpha(src)
            dst = web_dst(rel, alpha)
            (webp_jobs if alpha else jpeg_jobs).append((src, dst, rel))

    def drop_other(dst):
        stem = os.path.splitext(dst)[0]
        for ext in (".jpg", ".webp", ".png"):
            o = stem + ext
            if o != dst and os.path.exists(o):
                os.remove(o)

    for i, (src, dst, rel) in enumerate(jpeg_jobs, 1):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        r = subprocess.run(
            ["sips", "-s", "format", "jpeg", "-s", "formatOptions", str(JPEG_QUALITY),
             "-Z", str(MAX_EDGE), src, "--out", dst],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode == 0:
            drop_other(dst)
        print(f"  jpeg [{i}/{len(jpeg_jobs)}] {rel}  ({'ok' if r.returncode == 0 else 'FAILED'})")

    if webp_jobs:
        if not CWEBP:
            print(f"\n  ⚠  {len(webp_jobs)} transparent image(s) need WebP but `cwebp` is not installed.")
            print("     Run:  brew install webp   then re-run build.command\n")
        elif build_trim_bin():
            print(f"  trimming + WebP for {len(webp_jobs)} transparent image(s) ...")
            with tempfile.TemporaryDirectory() as tmp:
                pairs, tmp_map = [], []
                for src, dst, rel in webp_jobs:
                    tpng = os.path.join(tmp, slug(os.path.splitext(rel.replace("/", "_"))[0]) + ".png")
                    pairs += [src, tpng]
                    tmp_map.append((tpng, dst))
                subprocess.run([TRIM_BIN, str(TRIM_EDGE), str(ALPHA_THRESHOLD)],
                               input="\n".join(pairs), text=True)
                ok = 0
                for tpng, dst in tmp_map:
                    if not os.path.exists(tpng):
                        continue
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    r = subprocess.run(
                        [CWEBP, "-quiet", "-q", str(WEBP_QUALITY), "-alpha_q", "100",
                         "-metadata", "none", tpng, "-o", dst],
                        capture_output=True, text=True)
                    if r.returncode == 0:
                        drop_other(dst)
                        ok += 1
                print(f"  WebP: {ok}/{len(webp_jobs)} written")


def read_csv_map(path, value_col):
    """{file (full path) or basename -> value_col} from a 2-column csv."""
    out = {}
    if not os.path.isfile(path):
        return out
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            key = (row.get("file") or row.get("filename") or "").replace("\\", "/")
            val = row.get(value_col, "")
            if key and val:
                out[key] = val
                out[os.path.basename(key)] = val
    return out


def read_prev_added():
    """{file -> "YYYY-MM-DD" or None} from the existing works.js, or None on first build."""
    if not os.path.isfile(OUT):
        return None
    try:
        txt = open(OUT, encoding="utf-8").read()
        i, j = txt.index("["), txt.rindex("]")
        arr = re.sub(r",(\s*])", r"\1", txt[i:j + 1])
        return {e["file"]: e.get("added") for e in json.loads(arr) if "file" in e}
    except Exception:
        return {}


def read_meta():
    rows = {}
    if not os.path.isfile(META):
        return rows
    with open(META, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            key = row.get("file") or row.get("filename")
            if key:
                rows[key.replace("\\", "/")] = row
                rows[os.path.basename(key)] = row
    return rows


def clean_title(name, cat, year):
    s = os.path.splitext(os.path.basename(name))[0]
    s = unicodedata.normalize("NFC", s)   # macOS stores filenames decomposed (NFD)
    s = NOISE_RE.sub(" ", s)
    s = LEAD_RE.sub("", s)
    tail = TAIL_NUM_RE.search(s)
    num = tail.group(1) if tail else ""
    if tail:
        s = s[:tail.start()]
    s = re.sub(r"^\d{4}(?:[-_.]\d{1,2}){0,2}[\s_\-.]*", "", s)   # leading date / year
    s = re.sub(r"[_\-.]+", " ", s).strip()
    s = re.sub(r"\s+", " ", s)
    if not s or re.fullmatch(r"[\d\s]*", s):
        label = CAT_LABEL.get(cat, cat.replace("-", " ").title())
        s = label + (f" {year}" if year else "")
    else:
        s = s[:1].upper() + s[1:]
    return f"{s} · {num.zfill(3)}" if num else s


def scan():
    entries = []
    for base, _dirs, files in os.walk(WORKS):
        for name in sorted(files):
            if not is_img(name):
                continue
            rel = os.path.relpath(os.path.join(base, name), WORKS).replace("\\", "/")
            parts = rel.split("/")
            e = {"file": rel}
            e["category"] = parts[0] if len(parts) > 1 else "other"
            if e["category"] == "mochimono" and len(parts) > 2 and parts[1] in ("1", "2"):
                e["series"] = int(parts[1])
            for seg in parts[1:-1]:
                if re.fullmatch(r"\d{4}", seg):
                    e["year"] = int(seg)
                    break
            e["title"] = clean_title(name, e["category"], e.get("year"))
            if name.lower().endswith((".webp", ".png")):   # transparent → float, no frame
                e["cutout"] = True
            entries.append(e)

    fams = read_csv_map(FAMILIES, "family")
    for e in entries:
        c = fams.get(e["file"]) or fams.get(os.path.basename(e["file"]))
        if c:
            e["family"] = c

    meta = read_meta()
    for e in entries:
        m = meta.get(e["file"]) or meta.get(os.path.basename(e["file"])) or {}
        for k in ("title", "artist", "medium", "family"):
            if m.get(k):
                e[k] = m[k]
        if m.get("year"):
            try:
                e["year"] = int(m["year"])
            except ValueError:
                pass
        if str(m.get("cutout", "")).lower() in ("1", "true", "yes", "y"):
            e["cutout"] = True

    # "NEW" badge: stamp the date a file first appeared; carry old stamps forward.
    prev = read_prev_added()
    today = datetime.date.today().isoformat()
    new_count = 0
    for e in entries:
        if prev is None:                       # first build ever — nothing is new
            continue
        if e["file"] in prev:
            if prev[e["file"]]:
                e["added"] = prev[e["file"]]
        else:
            e["added"] = today
            new_count += 1
    if new_count:
        print(f"  {new_count} new file(s) stamped {today} (NEW badge).")

    entries.sort(key=lambda x: (x.get("category", ""), x.get("year", 0),
                                x.get("series", 0), x["file"]))
    return entries


def write(entries):
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("// AUTO-GENERATED by build.command - do not edit by hand.\n")
        fh.write("// Re-run build.command after adding or removing images in assets/works/.\n")
        fh.write("window.QUADRAT_WORKS = [\n")
        for e in entries:
            fh.write("  " + json.dumps(e, ensure_ascii=False) + ",\n")
        fh.write("];\n")

    bump_cache_buster()

    by_cat = {}
    for e in entries:
        by_cat[e.get("category", "other")] = by_cat.get(e.get("category", "other"), 0) + 1
    print(f"\nWrote assets/works.js  -  {len(entries)} work(s).")
    for cat, n in sorted(by_cat.items()):
        print(f"    {cat:<16} {n}")
    if not entries:
        print("(No images in assets/works/ yet - the page will show the demo art.)")


def bump_cache_buster():
    """Point index.html at works.js?v=<hash> so browsers never show a stale list."""
    idx = os.path.join(ROOT, "index.html")
    if not os.path.isfile(idx):
        return
    import hashlib
    h = hashlib.md5(open(OUT, "rb").read()).hexdigest()[:10]
    html = open(idx, encoding="utf-8").read()
    new = re.sub(r'(assets/works\.js\?v=)[^"\']*', r"\g<1>" + h, html)
    if new != html:
        open(idx, "w", encoding="utf-8").write(new)


if __name__ == "__main__":
    tidy()
    optimise()
    write(scan())
