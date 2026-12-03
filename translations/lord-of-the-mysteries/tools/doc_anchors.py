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
    'title': ('Lord of the Mysteries', 3),
    'subtitle': ('Vol. 1: Clown — Hinglish anuvaad', 25),
    'credits': ('Hindi-first · Roman script · Converter', 58),
    'contents': ('Contents', 97),
    'front-cover': ('Front Cover', 106),
    'full-cover': ('Full Cover', 118),
    'copyright': ('Copyright', 129),
    'synopsis': ('Synopsis', 139),
    'chapters-index': ('End of Volume', 148),
    'chapter-1': ('Chapter 1: Crimson', 600),
    'chapter-2': ('Chapter 2: Situation', 11025),
    'chapter-3': ('Chapter 3: Melissa', 23876),
    'chapter-4': ('Chapter 4: Divination', 36589),
    'chapter-5': ('Chapter 5: Ritual', 51416),
    'chapter-6': ('Chapter 6: Beyonder', 65138),
    'chapter-7': ('Chapter 7: Code Names', 78327),
    'chapter-8': ('Chapter 8: A New Era', 91065),
    'chapter-9': ('Chapter 9: The Notebook', 107143),
    'chapter-10': ('Chapter 10: The Norm', 120471),
    'chapter-11': ('Chapter 11: Real Culinary Skills', 132067),
    'chapter-12': ('Chapter 12: Here Again', 143413),
    'chapter-13': ('Chapter 13: Nighthawk', 153985),
    'chapter-14': ('Chapter 14: The Medium', 165084),
    'chapter-15': ('Chapter 15: The Invitation', 179500),
    'end-of-volume': ('End of Volume', 190101),
    'pathways-guide': ('Pathways Guide', 190014),
    'pathway-twilight': ('Twilight Giant Pathway', 190032),
    'pathway-death': ('Death Pathway', 190055),
    'pathway-darkness': ('Darkness Pathway', 190072),
    'image-gallery': ('Image Gallery', 190092),
    'to-be-continued': ('To Be Continued — Faceless', 190304),
    'last-mark': ('·', 190333),
}

# last line of the body, used to sanity-check the very end of the tab
DOC_END = 190440


def paragraph_end(text: str, start: int) -> int:
    """end index of the paragraph that starts at `start` (newline included)."""
    return start + len(text) + 1


def demo():
    return {'anchors': {k: {'text': t, 'start': s} for k, (t, s) in ANCHORS.items()},
            'doc_end': DOC_END}


if __name__ == '__main__':
    print(json.dumps(demo(), ensure_ascii=False, indent=1))
