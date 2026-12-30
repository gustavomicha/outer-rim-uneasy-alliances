"""Build the files that make the site installable, and the page that forwards the old v3.html address.

Usage: python build/build_site.py   (run it last: the offline cache is stamped with the contents of the pages)
"""
from common import ROOT, write_pwa_files

(ROOT / "v3.html").write_text((ROOT / "build" / "redirect_v3.html").read_text())
write_pwa_files([ROOT / "index.html", ROOT / "v2.html"])
