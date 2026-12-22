"""Build the start page that asks which version to play, and the files that make the site installable.

Usage: python build/build_site.py   (run it last: the offline cache is stamped with the contents of every page)
"""
from common import ROOT, write_page, write_pwa_files

INDEX = ROOT / "index.html"
write_page(ROOT / "build" / "launcher.html", INDEX)
write_pwa_files([INDEX, ROOT / "v2.html", ROOT / "v3.html"])
