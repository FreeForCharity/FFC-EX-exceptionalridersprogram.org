#!/usr/bin/env python3
"""Rewrite root-absolute local URLs in the static clone to document-relative ones.

The clone keeps WordPress's root paths (`/wp-content/...`, `/about-us/`) in
<link>/<img> attributes, inline CSS `url()`, stylesheet files and Divi's inline
JSON. Those resolve at `exceptionalridersprogram.org/` but 404 on the GitHub
Pages preview at `freeforcharity.github.io/FFC-EX-exceptionalridersprogram.org/`,
so the preview showed missing fonts, icons and hero photos that the live site
has. A document-relative path works under both, so the cutover changes nothing.

Only paths that exist under public/ (or are page routes the clone ships) are
rewritten; `/wp-admin/...`, `/wp-json/...` and other server-only paths are left
alone because they are dead on a static site either way.

Usage: python3 scripts/relativize-root-paths.py [public_dir]   (idempotent)
"""
import os
import re
import sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "public")
SKIP_DIRS = {"_next"}
APP = os.path.join(os.path.dirname(ROOT), "src", "app")


def exists(rel):
    """True when the root path `rel` (no leading slash, no query) is served."""
    rel = rel.split("#", 1)[0].split("?", 1)[0]
    if rel == "":
        return True
    p = os.path.join(ROOT, rel)
    # Routes the Next build adds (the six policy pages) are not in public/.
    first = rel.split("/", 1)[0]
    if first and os.path.isfile(os.path.join(APP, first, "page.tsx")):
        return True
    if os.path.isfile(p):
        return True
    return os.path.isdir(p) and os.path.isfile(os.path.join(p, "index.html"))


# href="/x", src='/x', srcset="/a 1x, /b 2x", url(/x), url("/x"), url(&quot;/x&quot;)
ATTR = re.compile(
    r"""(\s(?:src|href|srcset|data-src|data-srcset|data-bg|data-background|"""
    r"""data-lazy-src|data-lazy-srcset|data-url|poster|content|action)=)(["'])([^"']*)\2""",
    re.I,
)
CSS_URL = re.compile(r"""(url\(\s*)("|'|&quot;|&#39;)?((?:/(?!/)|\.\./)[^"')&]*)""", re.I)
JSON_PATH = re.compile(r'"\\/(?!\\/)((?:[^"\\]|\\/)*)"')


def clamp(path, up):
    """httrack sometimes climbs one `../` too many (`../../fonts.googleapis.com/`
    from a page one folder down). A browser clamps that at the host root, which
    works on the custom domain but escapes the repo folder on github.io."""
    depth = len(up) // 3
    m = re.match(r"((?:\.\./)+)(.*)", path, re.S)
    if not m or len(m.group(1)) // 3 <= depth:
        return path
    return rel_for("/" + m.group(2), up)


def rel_for(path, up):
    """`/x/y?q` -> `<up>x/y?q` when it is a local file; else unchanged."""
    if path.startswith("../"):
        return clamp(path, up)
    if not path.startswith("/") or path.startswith("//"):
        return path
    body = path[1:]
    if not exists(body):
        return path
    return (up or "./") + body if body else (up or "./")


def fix_attr_value(name, value, up):
    if name.lower().strip(" =").endswith("srcset"):
        parts = []
        for cand in value.split(","):
            m = re.match(r"(\s*)(\S+)(.*)", cand, re.S)
            parts.append(m.group(1) + rel_for(m.group(2), up) + m.group(3) if m else cand)
        return ",".join(parts)
    if name.lower().strip(" =") == "content":
        # only og:image style local paths
        return rel_for(value, up) if value.startswith("/") else value
    return rel_for(value, up)


def fix_css(text, up):
    return CSS_URL.sub(lambda m: m.group(1) + (m.group(2) or "") + rel_for(m.group(3), up), text)


def fix_json(text, up):
    def sub(m):
        plain = m.group(1).replace("\\/", "/")
        new = rel_for("/" + plain, up)
        if new == "/" + plain:
            return m.group(0)
        return '"' + new.replace("/", "\\/") + '"'

    return JSON_PATH.sub(sub, text)


BEACON = re.compile(r"<script[^>]*static\.cloudflareinsights\.com/beacon[^>]*>\s*</script>\s*", re.I)


def fix_html(text, up):
    # The old host's Cloudflare Web Analytics beacon: it posts to /cdn-cgi/rum,
    # which GitHub Pages does not serve, and loads a third-party script before consent.
    text = BEACON.sub("", text)
    text = ATTR.sub(lambda m: m.group(1) + m.group(2) + fix_attr_value(m.group(1), m.group(3), up) + m.group(2), text)
    text = fix_css(text, up)  # <style> blocks and style="" attributes
    text = re.sub(
        r"(<script\b[^>]*>)([\s\S]*?)(</script>)",
        lambda m: m.group(1) + fix_json(m.group(2), up) + m.group(3),
        text,
        flags=re.I,
    )
    return text


changed = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
    for fn in filenames:
        if not fn.endswith((".html", ".css")):
            continue
        fp = os.path.join(dirpath, fn)
        depth = len(os.path.relpath(dirpath, ROOT).split(os.sep)) if dirpath != ROOT else 0
        up = "../" * depth
        with open(fp, encoding="utf-8", errors="surrogateescape") as fh:
            src = fh.read()
        out = fix_html(src, up) if fn.endswith(".html") else fix_css(src, up)
        if out != src:
            with open(fp, "w", encoding="utf-8", errors="surrogateescape", newline="") as fh:
                fh.write(out)
            changed += 1
print(f"relativize-root-paths: {changed} files rewritten under {ROOT}")
