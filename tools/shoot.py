#!/usr/bin/env python3
"""
Visual QA harness for the Stay Innovation studio site.

Adapted from ~/arbol-marketing/tools/shoot.py. Renders index.html in headless
Chrome at a given viewport, optionally forcing the settled end state, and saves
a screenshot plus diagnostics (JS errors, horizontal overflow, blueprint state).

Headless Chrome clamps its own window to a 500px minimum, so --frame renders
the page inside an iframe: that is the only way to get a genuine 390px or
320px viewport.

  python3 tools/shoot.py --w 1440 --h 900 --final --out shots/d-1440.png
  python3 tools/shoot.py --w 390 --h 844 --frame --final --out shots/m-390.png
  python3 tools/shoot.py --w 1440 --h 900 --theme dark --final --out shots/d-dark.png
"""
import argparse
import os
import re
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 8901

HEAD_SHIM = """
<script>
window.__errs = [];
window.addEventListener('error', function(e){ window.__errs.push('ERR ' + e.message + ' :' + e.lineno); });
window.addEventListener('unhandledrejection', function(e){ window.__errs.push('REJ ' + e.reason); });
</script>
"""

SHIM = """
<script>
(function(){
  var errs = window.__errs || [];
  var ce = console.error; console.error = function(){ errs.push('CONSOLE ' + [].join.call(arguments,' ')); ce.apply(console, arguments); };

  function tooSmall(){
    // any tappable thing under 44px is a mobile defect
    var bad = [];
    var els = document.querySelectorAll('a, button, input, textarea');
    for (var i = 0; i < els.length; i++) {
      var r = els[i].getBoundingClientRect();
      if (r.width === 0 && r.height === 0) continue;          // hidden
      if (r.height < 44) bad.push((els[i].tagName + '.' + (els[i].className || '')).slice(0, 34) + '=' + Math.round(r.height));
    }
    return bad;
  }

  function report(){
    var de = document.documentElement;
    var frames = document.querySelectorAll('.frame');
    var built = document.querySelectorAll('.frame.built, .frame.static');
    var d = document.createElement('pre');
    d.id = '__diag'; d.style.display = 'none';
    d.textContent = JSON.stringify({
      errors: errs,
      hOverflow: de.scrollWidth > de.clientWidth,
      scrollW: de.scrollWidth, clientW: de.clientWidth,
      framesBuilt: built.length + '/' + frames.length,
      theme: de.getAttribute('data-theme') || '(system)',
      smallTargets: tooSmall()
    });
    document.body.appendChild(d);
    if (window.parent !== window) window.parent.postMessage({__diag: d.textContent}, '*');
  }

  window.addEventListener('load', function(){
    var theme = '__THEME__';
    if (theme) document.documentElement.setAttribute('data-theme', theme);
    if (__FINAL__) {
      // Jump to the settled end state so shots are deterministic instead of
      // catching the blueprint mid-stroke.
      var st = document.createElement('style');
      st.textContent = '*{transition:none !important;animation:none !important}';
      document.head.appendChild(st);
      var f = document.querySelectorAll('.frame');
      for (var i = 0; i < f.length; i++) { f[i].classList.add('built'); f[i].classList.remove('drawing'); }
      var t = document.querySelector('.inkfill');
      if (t) t.classList.add('filled');
    }
    var at = '__AT__';
    if (at) { var el = document.getElementById(at); if (el) el.scrollIntoView({block: 'start'}); }
    setTimeout(report, 1400);
  });
})();
</script>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--w", type=int, default=1440)
    ap.add_argument("--h", type=int, default=900)
    ap.add_argument("--at", default="")
    ap.add_argument("--theme", default="", choices=["", "light", "dark"])
    ap.add_argument("--page", default="index.html")
    ap.add_argument("--out", required=True)
    ap.add_argument("--dsf", default="1")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--frame", action="store_true")
    ap.add_argument("--nojs", action="store_true", help="render with JavaScript disabled")
    ap.add_argument("--reduce", action="store_true", help="force prefers-reduced-motion")
    a = ap.parse_args()

    html = open(os.path.join(ROOT, a.page), encoding="utf-8").read()
    shim = (SHIM.replace("__AT__", a.at).replace("__THEME__", a.theme)
            .replace("__FINAL__", "true" if a.final else "false"))
    html = html.replace("<head>", "<head>" + HEAD_SHIM, 1)
    html = html.replace("</body>", shim + "</body>")
    shot_path = os.path.join(ROOT, "_shot.html")
    open(shot_path, "w", encoding="utf-8").write(html)

    out = os.path.join(ROOT, a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    url = "http://localhost:%d/_shot.html" % PORT
    win_w, win_h = a.w, a.h
    if a.frame:
        url = ("http://localhost:%d/tools/_frame.html?src=../_shot.html&w=%d&h=%d"
               % (PORT, a.w, a.h))
        win_w, win_h = max(a.w + 20, 520), a.h + 20

    extra = []
    if a.nojs:
        extra.append("--disable-javascript")
    if a.reduce:
        extra.append("--force-prefers-reduced-motion")

    try:
        subprocess.run([
            CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--force-device-scale-factor=" + a.dsf,
            "--window-size=%d,%d" % (win_w, win_h),
        ] + extra + [
            "--screenshot=" + out, "--virtual-time-budget=4000", url,
        ], capture_output=True, timeout=90)

        dom = subprocess.run([
            CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--window-size=%d,%d" % (win_w, win_h),
        ] + extra + [
            "--dump-dom", "--virtual-time-budget=4000", url,
        ], capture_output=True, timeout=90, text=True).stdout

        m = re.search(r'<pre id="__diag"[^>]*>(.*?)</pre>', dom, re.S)
        diag = m.group(1) if m else "(no diagnostics)"
        print("%-22s %s" % (os.path.basename(out), diag.strip()[:460]))
    finally:
        if os.path.exists(shot_path):
            os.remove(shot_path)

    if not os.path.exists(out):
        print("FAILED to write", out)


if __name__ == "__main__":
    main()
