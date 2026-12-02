#!/usr/bin/env python3
"""Render a translated chapter without letting its shape drift.

Takes the extracted source JSON plus a translations JSON whose entries line up
with the source blocks one-to-one, and emits markdown carrying the source's own
structure: heading levels, whole-paragraph italics, footnotes.

Usage:
    python3 build_chapter.py <source.json> <translations.json> <out.md>
"""
import json
import sys


def render(source, translations):
    if len(source) != len(translations):
        raise SystemExit(
            f'block count mismatch: source {len(source)} '
            f'vs translations {len(translations)}')
    lines = []
    for i, (block, text) in enumerate(zip(source, translations)):
        text = (text or '').strip()
        if not text:
            raise SystemExit(f'block #{i} is empty')
        if block['type'] == 'heading':
            lines.append(f'# {text}')
        elif block['type'] == 'footnote':
            lines.append(text)
        elif block.get('italic'):
            # em tag, not *asterisks*: a paragraph may itself contain
            # censored words like F**k, which would break markdown emphasis
            lines.append(f'<em>{text}</em>')
        else:
            lines.append(text)
    return '\n\n'.join(lines) + '\n'


def main(src, trans, out):
    source = json.load(open(src, encoding='utf-8'))
    translations = json.load(open(trans, encoding='utf-8'))
    rendered = render(source, translations)
    open(out, 'w', encoding='utf-8').write(rendered)
    print(f'wrote {out}: {len(source)} blocks')


if __name__ == '__main__':
    main(*sys.argv[1:4])
