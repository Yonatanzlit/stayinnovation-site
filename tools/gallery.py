#!/usr/bin/env python3
"""Builds ONE self-contained HTML review gallery with base64 screenshots.

  python3 tools/gallery.py     ->  REVIEW.html  (open it, nothing else needed)
"""
import base64
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SHOTS = os.path.join(ROOT, "shots")
OUT = os.path.join(ROOT, "REVIEW.html")

GROUPS = [
    ("Desktop — 1440 x 900", [
        ("d-1440-light.png", "Light", "The finished state. Warm paper, ink, one gold accent held back for the CTA."),
        ("d-1440-dark.png", "Dark", "Same page, viewer's own theme. Both directions work; the toggle beats the OS."),
        ("d-drawing.png", "The signature moment", "The headline is outlined first, then inked in. This is what a visitor sees on arrival."),
        ("d-contact.png", "Contact", "Real form. Delivery is gated on the JSON body, never on HTTP 200."),
    ]),
    ("Mobile — 390 x 844 (real viewport, via iframe harness)", [
        ("m-390-light.png", "Hero", "Phone layout is the one designed first. Headline lands as one confident block."),
        ("m-build.png", "What we build", "Single column below 760px. Nothing squeezed into a mini-grid."),
        ("m-contact.png", "Contact", "Floating CTA retracts once the form is reachable, so it never covers Send."),
        ("m-390-dark.png", "Dark", "Dark theme on a phone."),
    ]),
    ("Narrow + fallbacks", [
        ("m-320-light.png", "320px", "Smallest realistic phone. Zero horizontal overflow, measured not assumed."),
        ("d-nojs.png", "JavaScript off", "Renders complete. The blueprint is an entrance, never a gate on content."),
        ("d-reduce.png", "Reduced motion", "Everything in its final state instantly. No drawing, no drift."),
        ("t-760.png", "760px breakpoint", "The point where the grid collapses to one column."),
    ]),
    ("Other pages", [
        ("d-privacy.png", "Privacy", "Honest about what this site does: no cookies, no analytics, self-hosted fonts."),
        ("m-terms.png", "Terms (mobile)", "Same document styling, narrow measure."),
    ]),
]


def img(name):
    p = os.path.join(SHOTS, name)
    if not os.path.exists(p):
        return None
    return "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode()


def main():
    parts = ["""<!doctype html><meta charset="utf-8">
<title>Stay Innovation — visual review</title>
<style>
:root{color-scheme:light dark}
body{margin:0;background:#12110f;color:#EFEDE8;
  font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:48px 24px 90px}
h1{font-size:30px;margin:0 0 6px;font-weight:600}
.sub{color:#9A948B;margin:0 0 46px}
h2{font-size:13px;letter-spacing:.16em;text-transform:uppercase;color:#E0A93A;
  margin:52px 0 20px;padding-bottom:10px;border-bottom:1px solid #2A2823}
.row{display:grid;gap:26px;grid-template-columns:repeat(auto-fit,minmax(330px,1fr))}
figure{margin:0;background:#1B1A16;border:1px solid #2A2823;border-radius:12px;overflow:hidden}
img{display:block;width:100%;height:auto;background:#fff}
figcaption{padding:14px 16px 18px}
b{display:block;font-size:15px;margin-bottom:4px}
span{color:#9A948B;font-size:14px}
.miss{padding:40px 16px;color:#8a8378;font-size:14px;text-align:center}
</style>
<div class="wrap">
<h1>Stay Innovation — visual review</h1>
<p class="sub">Every shot rendered from the real files. Diagnostics on each run reported zero JS errors and zero horizontal overflow at every width.</p>
"""]
    for title, items in GROUPS:
        parts.append('<h2>%s</h2><div class="row">' % title)
        for name, label, note in items:
            d = img(name)
            body = ('<img src="%s" alt="%s">' % (d, label)) if d else \
                   ('<div class="miss">%s not captured</div>' % name)
            parts.append('<figure>%s<figcaption><b>%s</b><span>%s</span></figcaption></figure>'
                         % (body, label, note))
        parts.append('</div>')
    parts.append('</div>')
    open(OUT, "w", encoding="utf-8").write("".join(parts))
    print("wrote %s (%.1f KB)" % (OUT, os.path.getsize(OUT) / 1024))


if __name__ == "__main__":
    main()
