#!/usr/bin/env python3
"""Round-4 review fixes for the static clone (idempotent).

- Header logo link gets an accessible name (axe link-name on every page).
- Donate Now: drops the empty duplicate phone link and the trailing dot in
  its tel: href (same markup on the live site; the link text is unchanged).
- Contact Us "Email us" button/link (added by this repo, not the theme):
  white button text and a darker underlined link for WCAG AA contrast.
"""
import pathlib, re, sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "public")
LABEL = ' aria-label="Exceptional Riders Program home"'
changed = 0
for f in root.rglob("*.html"):
    if "wp-content" in f.parts:
        continue
    s = o = f.read_text(encoding="utf-8")
    # logo link inside the theme-builder header image module
    s = re.sub(r'(et_pb_image_0_tb_header[^>]*>\s*<a href="[^"]*")(?! aria-label)', r'\1' + LABEL, s)
    s = s.replace('<strong><a href="tel:(231)%20838-3362."></a></strong>', '')
    s = s.replace('href="tel:(231)%20838-3362."', 'href="tel:231-838-3362"')
    s = s.replace('.ffc-email-us a.ffc-email-us-btn{color:#fff!important}', '')
    s = s.replace('}.et_pb_contact_form_container.et_pb_module .ffc-email-us a.et_pb_button.ffc-email-us-btn:not(:hover){color:#fff!important}', '}body #page-container .et_pb_section .et_pb_contact_form_container.et_pb_module .ffc-email-us a.et_pb_button.ffc-email-us-btn:not(:hover){color:#fff!important}')
    if 'ffc-email-us-btn{' in s and '#page-container .et_pb_section .et_pb_contact_form_container' not in s:
        s = s.replace('.ffc-email-us p{margin:10px 0 0}',
                      '.ffc-email-us p{margin:10px 0 0}'
                      'body #page-container .et_pb_section .et_pb_contact_form_container.et_pb_module .ffc-email-us a.et_pb_button.ffc-email-us-btn:not(:hover){color:#fff!important}'
                      + ('' if '.ffc-email-us p a{color:#0c71c3' in s else '.ffc-email-us p a{color:#0c71c3;text-decoration:underline}'))
    # gallery/photo lightbox links have no text; name them like WP's own alt-less images
    s = s.replace('class="et_pb_lightbox_image" title="">', 'class="et_pb_lightbox_image" title="" aria-label="Open photo">')
    # gallery masonry links: name each photo from its descriptive file name
    def _name(m):
        stem = m.group(1).rsplit('/', 1)[-1].rsplit('.', 1)[0]
        stem = re.sub(r'^\d+-', '', stem).replace('-', ' ').strip()
        return f'<a href="{m.group(1)}" class="dipl_masonry_gallery_item" aria-label="Photo: {stem}">'
    s = re.sub(r'<a href="([^"]+)" class="dipl_masonry_gallery_item">', _name, s)
    if s != o:
        f.write_text(s, encoding="utf-8"); changed += 1
print(f"erp-round4-fixes: {changed} file(s) changed")
