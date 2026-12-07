#!/usr/bin/env python3
"""Audit the live Doc against book/expected.txt -- sections 21-25 ka format + content gate.

Why: batch 5 ke baad user ne bataya ki Ch 21-25 "sahi format" me nahi hain. Root
cause do tarah ka tha (bug-finding Phase 1):

  1. CONTENT  -- payload (book/docs-batch5-body.txt) 58,954 chars, live Doc me
                 Ch21..Ch25 58,952 -> do characters kam (kahin ek paragraph
                 chhota / ek space gayab). Isko arithmetic se guess nahi karte,
                 paragraph-anchor se pin karte hain.
  2. FORMAT   -- batch 1-20 ke chapter headings Rye 10.5pt, bold=FALSE hain
                 (docs-applied.json type_requests), batch 5 me 17pt bold Rye
                 chala gaya -> 21-25 ka look baaki book se alag.
                 Footnote bhi 8pt devanagari-muted hona chahiye.

This script only *measures*; koi edit nahi karta. `--plan` se requests deta hai.

Usage (from translations/lord-of-the-mysteries):
    python3 tools/audit_doc.py anchors          # paragraph anchors for find_text
    python3 tools/audit_doc.py verify            # local checks (payload vs expected)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / 'book'

# live chapter heading starts (find_text, verified 2026-12-01)
LIVE = {'21': 259585, '22': 271044, '23': 281553, '24': 293417, '25': 306046,
        'end-of-volume': 318537, 'to-be-continued': 318842, 'tab-end': 318872}

# Chapter 21's last body paragraph starts the back matter: the "End of Volume"
# heading at 318539 is preceded by one empty paragraph at 318537.
LIVE_BODY_END = 318537

# Sentinels that must sit at delta 0 against LIVE['21'] + payload offset.
# Every one of these was checked by find_text against the live Doc; they are the
# regression gate for "content missing" reports (a real gap moves these).
PROBES = [
    ('Us pal Klein', 259632),                          # Ch 21 first paragraph
    ('Transmigrator, Emperor Roselle', 259872),        # Ch 21 early
    ('Kya pata diary ke baaki hisse kahan hon', 266932),
    ('Yeh silsila tab tak chala jab tak Old Neil', 267096),
    ('Bullets par wahi peel', 267536),
    ('Seedhiyon ke sire tak', 270788),                 # Ch 21 last paragraph
    ('Jab Klein Zouteland se neeche', 281574),         # Ch 23 first paragraph
    ('Good afternoon, Mentor.', 303424),               # Ch 24 opens
    ('Unhone aise dikhaya jaise kuch mehsoos nahi hua', 313652),
    ('Ek bhakt ke taur par, chhutti ke din', 314057),  # Ch 25, last chapter
    ('Apni cane saamne wali pew', 315525),
    ('Klein ne sar hilaya aur apna top hat utaara', 318271),
    ('1. Old Testament ke Ayub 24:8', 318491),         # last footnote
]

# The reference look, read off the live Doc in chapters 1-20 (find_text +
# get_document): every body chapter heading is HEADING_1 / centred /
# pageBreakBefore, Rye 13.0 pt, bold=FALSE, crimson. 10.5 pt is the *Contents
# row* size, not the body chapter size -- do not confuse the two.
CHAPTER_STYLE = {'fontFamily': 'Rye', 'weight': 400, 'bold': False,
                 'fontSizePt': 13.0, 'color': 'crimson',
                 'namedStyleType': 'HEADING_1', 'alignment': 'CENTER',
                 'pageBreakBefore': True}
CONTENTS_ROW_STYLE = {'fontFamily': 'Rye', 'fontSizePt': 10.5, 'bold': False}
FOOTNOTE_STYLE = {'fontSizePt': 8.0, 'color': 'muted'}


def batch5():
    payload = (BOOK / 'docs-batch5-body.txt').read_text()
    manifest = json.loads((BOOK / 'docs-batch5.json').read_text())
    return payload, manifest


def paragraphs(text):
    """(start, text) for every paragraph of a payload; starts are 0-based."""
    out, i = [], 0
    for line in text.split('\n'):
        out.append((i, line))
        i += len(line) + 1
    if out and out[-1][1] == '':
        out.pop()
    return out


def anchors():
    payload, man = batch5()
    paras = paragraphs(payload)
    rows = []
    # man['headings'] holds *payload offsets*, not paragraph indices: map each
    # one to the paragraph that contains it before indexing the list.
    def para_of(offset):
        return max(k for k, (start, _) in enumerate(paras) if start <= offset)

    picks = [0, 1, 5, 10, 20, 30, 40, 50, 60, 66, 67]
    for h in man['headings'][1:]:
        picks.extend([para_of(h), para_of(h) + 1])
    picks.append(len(paras) - 1)
    for idx in sorted(set(picks)):
        start, text = paras[idx]
        rows.append({'para': idx, 'payload_offset': start,
                     'live_index_estimate': LIVE['21'] + start,
                     'head': text[:64]})
    return rows


def verify():
    payload, man = batch5()
    expected = (BOOK / 'expected.txt').read_text()
    exp_span = expected[expected.index('Chapter 21: An Old Friend', 1000):
                        expected.index('End of Volume', 1000)]
    live_span = LIVE_BODY_END - LIVE['21']
    probe_rows = []
    for text, live in PROBES:
        off = payload.find(text)
        probe_rows.append({'text': text, 'payload_offset': off,
                           'predicted': None if off < 0 else LIVE['21'] + off,
                           'live': live,
                           'delta': None if off < 0 else live - (LIVE['21'] + off)})
    report = {
        'payload_chars': len(payload),
        'expected_chars': len(exp_span),
        'live_chars': live_span,
        'delta_payload_vs_live': len(payload) - live_span,
        'probes': probe_rows,
        'ok_all_probes_delta_zero': all(r['delta'] == 0 for r in probe_rows),
        'ok_expected_matches_payload': len(payload) == len(exp_span),
        'ok_live_matches_payload': len(payload) == live_span,
        'live': LIVE,
        'chapter_style_target': CHAPTER_STYLE,
        'footnote_style_target': FOOTNOTE_STYLE,
        'italics': len(man['ital']),
        'headings': [LIVE['21'] + h for h in man['headings']],
    }
    return report


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'verify'
    if mode == 'anchors':
        print(json.dumps(anchors(), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(verify(), ensure_ascii=False, indent=1))
