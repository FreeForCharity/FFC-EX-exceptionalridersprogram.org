#!/usr/bin/env python3
"""Give the cloned WordPress pages the head tags every FFC site carries.

The deploy's post-deploy smoke check (scripts/smoke-check.mjs) wants a
Content-Security-Policy <meta>, a theme-color, a web manifest link and a strict
referrer policy on the home page, plus Open Graph and Twitter card tags. The Next.js pages get them from
src/app/layout.tsx; the cloned pages never had them. This adds them, once, after
<head>. The CSP allows what the copy actually loads: its own files, inline
WordPress/Divi scripts and styles, and https images and video
(images.unsplash.com, Gravatar). og:title / twitter:card are only added
when the page has none, using the page's own <title> and description. Idempotent.

Usage: python3 scripts/add-clone-head-meta.py [public_dir]
"""
import html
import os
import re
import sys

PUBLIC = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'public'))
MARK = 'data-ffc-clone-head'
CSP = '; '.join([
    "default-src 'self'",
    "script-src 'self' 'unsafe-inline'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob: https:",
    "font-src 'self' data:",
    "connect-src 'self'",
    "media-src 'self' blob: https:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    'upgrade-insecure-requests',
])


def social(text):
    out = ''
    if not re.search(r'<meta[^>]+property=["\']og:title["\']', text, re.I):
        m = re.search(r'<title[^>]*>(.*?)</title>', text, re.I | re.S)
        title = html.escape(html.unescape(m.group(1).strip()), quote=True) if m else ''
        if title:
            out += f'<meta property="og:title" content="{title}" {MARK}>'
    if not re.search(r'<meta[^>]+name=["\']twitter:card["\']', text, re.I):
        out += f'<meta name="twitter:card" content="summary" {MARK}>'
    return out


def tags(up):
    return (
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}" {MARK}>'
        f'<meta name="referrer" content="strict-origin-when-cross-origin" {MARK}>'
        f'<meta name="theme-color" content="#ffffff" {MARK}>'
        f'<link rel="manifest" href="{up}manifest.webmanifest" {MARK}>'
    )


def main():
    changed = 0
    for root, _dirs, files in os.walk(PUBLIC):
        for name in files:
            if not name.endswith('.html'):
                continue
            path = os.path.join(root, name)
            with open(path, encoding='utf-8', errors='surrogateescape', newline='') as fh:
                text = fh.read()
            if MARK in text or '<head' not in text:
                continue
            depth = 0 if root == PUBLIC else os.path.relpath(root, PUBLIC).count(os.sep) + 1
            start = text.index('<head')
            end = text.index('>', start) + 1
            text = text[:end] + tags('../' * depth) + social(text) + text[end:]
            with open(path, 'w', encoding='utf-8', errors='surrogateescape', newline='') as fh:
                fh.write(text)
            changed += 1
    print(f'added head tags to {changed} files')


if __name__ == '__main__':
    main()
