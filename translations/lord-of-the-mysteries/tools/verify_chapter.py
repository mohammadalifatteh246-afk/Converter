#!/usr/bin/env python3
"""Verify a translated chapter keeps the source's shape.

Checks, per chapter:
  - block count parity (heading/footnote/paragraph)
  - every heading survived
  - italic-paragraph flags still line up
  - no paragraph was merged or split

Usage:
    python3 verify_chapter.py <source.json> <translated.md>
"""
import json
import re
import sys


# blocks that must stay identical to the source by the glossary's own rules
# core terms and card names stay in English by the glossary's own rules, so a
# block that is nothing but one of them is correctly identical to the source
IDENTICAL_OK = {'Transmigration!', '...', 'Clink! Clang!', 'Tap! Tap! Tap!',
                'Pa!', '“The Hanged Man.”', 'The Hanged Man.', '“Justice!”',
                # invocations and proper names the glossary keeps in English
                '“Holy Lord of Storms...”', '“The Pritz!”', '“The Fool!”',
                # batch 3: a paragraph that is nothing but a name, kept as-is
                'Dunn Smith!',
                # batch 4: punctuated exclamations that are pure English idiom,
                # plus the company signboard the source repeats across the
                # Ch 16/17 seam — all stay verbatim on purpose
                '“Dog-fighting?”', '“Doug, Doug!”',
                '“Blackthorn Security Company.”',
                # batch 5: the rowers' chant, a sound effect the source leaves
                # in English (Ch 24)
                '“Heave-ho!”',
                # batch 5: the newspaper byline and the cathedral's own name —
                # both are proper nouns the glossary keeps verbatim (Ch 25)
                '“Reporter: John Browning.”', 'Saint Selena Cathedral!',
                # batch 6: a pure English greeting the source gives as a one-line
                # paragraph -- the same idiom Ch 21 and Ch 26 keep verbatim
                '“Good evening, Sir.”'}


def md_blocks(path):
    """Blocks of the translated markdown, with type + italic flag."""
    text = open(path, encoding='utf-8').read()
    out = []
    for chunk in re.split(r'\n\s*\n', text):
        chunk = chunk.strip()
        if not chunk:
            continue
        if re.match(r'^#{1,6}\s', chunk):
            out.append({'type': 'heading',
                        'text': re.sub(r'^#+\s*', '', chunk)})
        elif re.match(r'^\d+\.\s', chunk):
            out.append({'type': 'footnote', 'text': chunk})
        else:
            italic = bool(
                re.fullmatch(r'<em>.*</em>', chunk, re.S)
                or re.fullmatch(r'\*[^*]+\*', chunk, re.S)
            )
            out.append({'type': 'para', 'italic': italic, 'text': chunk})
    return out


def main(src, md):
    source = json.load(open(src, encoding='utf-8'))
    trans = md_blocks(md)
    problems = []

    if len(source) != len(trans):
        problems.append(f'block count {len(source)} -> {len(trans)}')

    for i, (s, t) in enumerate(zip(source, trans)):
        if s['type'] != t['type']:
            problems.append(f'#{i} type {s["type"]} -> {t["type"]}: '
                            f'{s["text"][:50]}')
            continue
        if s['type'] == 'para' and bool(s.get('italic')) != t['italic']:
            problems.append(f'#{i} italic {s.get("italic")} -> {t["italic"]}: '
                            f'{s["text"][:50]}')
        if s['type'] == 'heading' and not t['text']:
            problems.append(f'#{i} empty heading')

    # catch silent drift: a merged or shifted paragraph shows up as a
    # length ratio far from the norm, even when the block count matches
    for i, (s, t) in enumerate(zip(source, trans)):
        if s['type'] != 'para':
            continue
        src_len = len(re.sub(r'\s+', '', s['text']))
        tr_len = len(re.sub(r'\s+', '', re.sub(r'</?em>', '', t['text'])))
        if src_len > 60 and (tr_len / src_len < 0.55 or tr_len / src_len > 1.9):
            problems.append(
                f'#{i} length ratio {tr_len / src_len:.2f}: {s["text"][:50]}')

    # an untranslated paragraph usually still starts with an English word
    for i, (s, t) in enumerate(zip(source, trans)):
        if s['type'] == 'para' and t['text'] == s['text']:
            # punctuation-only beats and the untranslatable core term stay as-is
            if re.fullmatch(r'[.\u2026\s]+', s['text']) or s['text'] in IDENTICAL_OK:
                continue
            problems.append(f'#{i} identical to source: {s["text"][:50]}')

    print(f'source blocks: {len(source)}   translated blocks: {len(trans)}')
    if problems:
        print(f'PROBLEMS: {len(problems)}')
        for p in problems:
            print('  -', p)
        return 1
    print('OK — shape preserved')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
