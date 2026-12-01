#!/usr/bin/env python3
"""Build the chapter -> page map for a page-ranged translation batch plan."""
import json
import re
import sys

from pypdf import PdfReader


def main(path, out):
    reader = PdfReader(path)
    chapters = []
    for idx, page in enumerate(reader.pages, start=1):
        rows = []

        def visitor(text, cm, tm, fontdict, fontsize):
            if text.strip():
                rows.append((round(fontsize, 1), text))

        page.extract_text(visitor_text=visitor)
        # a real chapter opening is set in the display face; the table of
        # contents repeats every title in body size, so filter on size
        for size, text in rows:
            line = re.sub(r'\s+', ' ', text.replace('\xa0', ' ')).strip()
            m = re.match(r'^(Chapter\s+\d+)\s*:\s*(.+)$', line, re.I)
            if m and size >= 14:
                chapters.append({
                    'chapter': int(m.group(1).split()[1]),
                    'title': m.group(2).strip(),
                    'page': idx,
                })
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump({'total_pages': len(reader.pages),
                   'chapters': chapters}, fh, ensure_ascii=False, indent=1)
    print(f'{len(chapters)} chapters, {len(reader.pages)} pages')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
