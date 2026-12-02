#!/usr/bin/env python3
"""Live-index helpers for the Google Doc (docs ground truth = find_text).

The Doc has drifted away from every offline plan: the front matter was
rewritten, and each of the 20 inserted plates adds one character, so a plan
index can be off by anything from 0 to 19. Arithmetic is therefore never used
to place an edit -- every run is located with find_text, and these helpers turn
that answer into paragraph/italic ranges.

Usage (from translations/lord-of-the-mysteries):
    python3 tools/doc_anchors.py            # print the anchor table as JSON
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# find_text-verified live starts (UTF-16 index of the first character).
ANCHORS = {
    'title': ('Lord of the Mysteries', 2),
    'subtitle': ('Vol. 1: Clown — Hinglish anuvaad', 24),
    'credits': ('Hindi-first · Roman script · Converter', 57),
    'contents': ('Contents', 96),
    'front-cover': ('Front Cover', 105),
    'full-cover': ('Full Cover', 117),
    'copyright': ('Copyright', 128),
    'synopsis': ('Synopsis', 138),
    'chapters-index': ('End of Volume', 147),
    'chapter-1': ('Chapter 1: Crimson', 506),
    'chapter-2': ('Chapter 2: Situation', 10931),
    'chapter-3': ('Chapter 3: Melissa', 23782),
    'chapter-4': ('Chapter 4: Divination', 36495),
    'chapter-5': ('Chapter 5: Ritual', 51322),
    'chapter-6': ('Chapter 6: Beyonder', 65044),
    'chapter-7': ('Chapter 7: Code Names', 78233),
    'chapter-8': ('Chapter 8: A New Era', 90971),
    'chapter-9': ('Chapter 9: The Notebook', 107049),
    'chapter-10': ('Chapter 10: The Norm', 120377),
    'end-of-volume': ('End of Volume', 131973),
    'pathways-guide': ('Pathways Guide', 131988),
    'pathway-twilight': ('Twilight Giant Pathway', 132006),
    'pathway-death': ('Death Pathway', 132029),
    'pathway-darkness': ('Darkness Pathway', 132046),
    'image-gallery': ('Image Gallery', 132066),
    'to-be-continued': ('To Be Continued — Faceless', 132278),
    'last-mark': ('·', 132307),
}

# last line of the body, used to sanity-check the very end of the tab
DOC_END = 132312


def paragraph_end(text: str, start: int) -> int:
    """end index of the paragraph that starts at `start` (newline included)."""
    return start + len(text) + 1


def demo():
    return {'anchors': {k: {'text': t, 'start': s} for k, (t, s) in ANCHORS.items()},
            'doc_end': DOC_END}


if __name__ == '__main__':
    print(json.dumps(demo(), ensure_ascii=False, indent=1))
