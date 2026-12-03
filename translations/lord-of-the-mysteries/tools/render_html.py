#!/usr/bin/env python3
"""Render the translated markdown into a reading copy that mirrors the source
book's presentation: chapter headings, whole-paragraph italics, footnotes.

Usage:
    python3 render_html.py <book.md> <book.html> "<title>" "<batch label>"
"""
import html
import re
import sys

PAGE = """<!doctype html>
<html lang="hi-Latn">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{
    --ink: #1b1a17;
    --crimson: #8c1f28;
    --paper: #f7f3ea;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: #e8e2d6;
    color: var(--ink);
    font-family: "Noticia Text", Georgia, "Times New Roman", serif;
    font-size: 18px;
    line-height: 1.72;
  }}
  .sheet {{
    max-width: 44rem;
    margin: 0 auto;
    padding: 3.5rem 2.25rem 5rem;
    background: var(--paper);
    box-shadow: 0 0 24px rgba(0,0,0,.12);
  }}
  .batch {{
    font-size: .78rem;
    letter-spacing: .16em;
    text-transform: uppercase;
    color: #8a8272;
    text-align: center;
    margin-bottom: 2.4rem;
  }}
  h1 {{
    font-family: "Go 2 Old Western", Georgia, serif;
    font-size: 1.62rem;
    letter-spacing: .04em;
    text-align: center;
    color: var(--crimson);
    margin: 3.2rem 0 1.6rem;
    padding-bottom: .8rem;
    border-bottom: 1px solid #d8cfbc;
  }}
  h1:first-of-type {{ margin-top: 0; }}
  p {{ margin: 0 0 1.05rem; text-align: justify; hyphens: auto; }}
  em {{ font-style: italic; }}
  p:has(> em:only-child) {{ margin: .55rem 0; }}
  .fn {{
    font-size: .84rem;
    line-height: 1.6;
    color: #4a453c;
    border-top: 1px solid #d8cfbc;
    margin-top: 2.4rem;
    padding-top: 1rem;
  }}
  @media print {{
    body {{ background: #fff; }}
    .sheet {{ box-shadow: none; padding: 0; max-width: none; }}
  }}
</style>
</head>
<body>
<main class="sheet">
<div class="batch">{label}</div>
{body}
</main>
</body>
</html>
"""


def to_html(md):
    out = []
    for chunk in re.split(r'\n\s*\n', md.strip()):
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.startswith('# '):
            out.append(f'<h1>{html.escape(chunk[2:].strip())}</h1>')
        elif re.match(r'^\d+\.\s', chunk):
            text = html.escape(chunk)
            text = re.sub(r'^(?=&)', '', text)
            out.append(f'<p class="fn">{text}</p>')
        else:
            out.append(f'<p>{chunk}</p>')
    return '\n'.join(out)


def main(md_path, html_path, title, label):
    md = open(md_path, encoding='utf-8').read()
    body = to_html(md)
    open(html_path, 'w', encoding='utf-8').write(
        PAGE.format(title=html.escape(title), label=html.escape(label),
                    body=body))
    print(f'wrote {html_path}')


if __name__ == '__main__':
    main(*sys.argv[1:5])
