"""Check relative links in the markdown files and local resources referenced by docs/index.html and the README layout."""
import re, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; bad = []
def check(src, target):
    t = target.split("#")[0].strip()
    if not t or re.match(r"^(https?:|mailto:|data:|//)", t) or t.startswith("<") or "{" in t: return
    if not (src.parent / t).exists(): bad.append((str(src.relative_to(ROOT)), target))
for md in [ROOT / "README.md", ROOT / "DATA_AUDIT.md", ROOT / "data/README.md", ROOT / "notes/PROGRESS.md"]:
    for m in re.finditer(r"\]\(([^)\s]+)\)", md.read_text(encoding="utf-8")): check(md, m.group(1))
html = ROOT / "docs/index.html"; h = html.read_text(encoding="utf-8")
for m in re.finditer(r'(?:src|href)="([^"]+)"', h): check(html, m.group(1))
for f in ["docs/.nojekyll", "docs/data.js", "presentation/BEYOND_THE_GRID.pptx", "presentation/BEYOND_THE_GRID.pdf", "presentation/script.md", "notebooks/beyond_the_grid.ipynb",
          "LICENSE", "requirements.txt", ".gitignore", ".github/workflows/pages.yml"]:
    if not (ROOT / f).exists(): bad.append(("required file", f))
print("link check:", "OK" if not bad else bad); sys.exit(1 if bad else 0)
