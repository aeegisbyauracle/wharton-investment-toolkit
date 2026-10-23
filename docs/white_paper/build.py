"""Render white_paper.md to white_paper.html (figures embedded) after splicing appendix fragments.

Usage: python build.py   (needs the `markdown` package; run build_assets.py first)
PDF: google-chrome --headless --print-to-pdf=white_paper.pdf white_paper.html
"""

import base64
import re
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
text = (HERE / "white_paper.md").read_text()
text = re.sub(
    r"<!--include:(\w+)-->",
    lambda m: (HERE / "fragments" / f"{m.group(1)}.md").read_text(),
    text,
)

# python-markdown needs a blank line before a list that follows a paragraph line
text = re.sub(r"(?m)^([^\n\-\d\s|>#`].*)\n(?=(- |\d+\. ))", r"\1\n\n", text)
text = text.replace("Competition Trading Notes**\nData", "Competition Trading Notes**\n\nData")
html = markdown.markdown(text, extensions=["tables", "sane_lists", "fenced_code"])


def embed(m):
    p = HERE / m.group(1)
    b64 = base64.b64encode(p.read_bytes()).decode()
    return f'src="data:image/png;base64,{b64}"'


html = re.sub(r'src="(figures/[^"]+)"', embed, html)

page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Gao Portfolio Technical White Paper</title>
<style>
@page {{ size: Letter; margin: 0.8in 0.75in; }}
body {{ font: 10.5pt/1.45 Georgia, 'Times New Roman', serif; color: #1a1a1a; max-width: 7.2in; margin: 0 auto; }}
h1 {{ font-size: 20pt; line-height: 1.2; margin-bottom: 4pt; }}
h2 {{ font-size: 14pt; border-bottom: 1px solid #bbb; padding-bottom: 2pt; margin-top: 22pt; break-after: avoid; }}
h3 {{ font-size: 11.5pt; margin-top: 14pt; break-after: avoid; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: 8pt 0; break-inside: avoid; }}
th, td {{ border: 1px solid #ccc; padding: 2.5pt 4pt; text-align: left; vertical-align: top; }}
th {{ background: #f0f0f0; }}
blockquote {{ background: #f6f4ee; border-left: 3px solid #b08d3c; margin: 8pt 0; padding: 4pt 10pt; font-size: 9.5pt; }}
img {{ max-width: 100%; display: block; margin: 8pt auto 2pt; }}
em {{ color: #333; }}
code {{ font-size: 9pt; background: #f2f2f2; padding: 0 2px; }}
pre {{ background: #f6f6f6; padding: 6pt 10pt; font-size: 9.5pt; overflow-x: auto; }}
pre code {{ background: none; }}
hr {{ border: none; border-top: 1px solid #ddd; }}
.appendix-wide table {{ font-size: 7.4pt; }}
</style></head><body>
{html}
</body></html>
"""
(HERE / "white_paper.html").write_text(page)
print("wrote", HERE / "white_paper.html", len(page))
