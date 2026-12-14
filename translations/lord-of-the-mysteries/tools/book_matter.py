#!/usr/bin/env python3
"""Front/back matter for the Hinglish book, in the source PDF's order.

Both editions read from this one list, so the Google Doc and the PDF cannot
drift apart: page 1 of the source stays first, the pathways/gallery/character
cards/maps stay at the back, exactly where they sit in the original.

Sizes are millimetres at print scale, converted to points for the PDF (A5) and
used directly for the Doc.
"""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / 'book' / 'assets'
MM = 72 / 25.4


def mm(*v):
    return tuple(round(x * MM, 1) for x in v)


# order, file, caption, (width_mm, height_mm), keep on its own page
PLATES = [
    # ---- front matter (source p1, p3, p4, p5) ----
    ('front-cover.jpg', '', mm(110, 142), True),
    ('full-cover.jpg', 'Full Cover', mm(110, 142), True),
    ('copyright.jpg', 'Copyright', mm(110, 142), True),
    ('synopsis.jpg', 'Synopsis', mm(110, 142), True),

    # ---- back matter (source p2043-2061) ----
    ('end-of-volume.jpg', 'End of Volume', mm(110, 142), True),
    ('pathways-guide.jpg', 'Pathways Guide', mm(110, 142), True),
    ('pathway-twilight-giant.jpg', 'Twilight Giant Pathway', mm(110, 142), True),
    ('pathway-death.jpg', 'Death Pathway', mm(110, 142), True),
    ('pathway-darkness.jpg', 'Darkness Pathway', mm(110, 142), True),
    ('image-gallery.jpg', 'Image Gallery', mm(110, 142), True),
    # the gallery opens with Klein; his name is already printed on the card
    ('char-klein-fool.jpg', '', mm(110, 142), True),
    ('char-audrey.jpg', 'Audrey Hall — Justice', mm(110, 142), True),
    ('char-alger.jpg', 'Alger Wilson — The Hanged Man', mm(110, 142), True),
    ('char-derrick.jpg', 'Derrick Berg — The Sun', mm(110, 142), True),
    ('char-klein-scholar.jpg', 'Klein Moretti — Seer', mm(110, 142), True),
    ('char-klein-nighthawk.jpg', 'Klein Moretti — Nighthawk', mm(110, 142), True),
    ('char-dunn.jpg', 'Dunn Smith', mm(110, 142), True),
    # the source prints these as two-page spreads; the full spread is the
    # faithful unit, and the halves stay in book/assets/ for reference
    ('map-tingen-spread.jpg', 'Tingen City — Loen Kingdom', mm(116, 82), True),
    ('map-club-spread.jpg', 'Divination Club', mm(116, 82), True),
    ('to-be-continued.jpg', 'To Be Continued — Faceless', mm(110, 142), True),
    ('end-poster.jpg', '', mm(110, 142), True),
]


def plates():
    """[(abs path, caption, (w_pt, h_pt), own_page)]"""
    out = []
    for name, caption, size, own in PLATES:
        stem = name.rsplit('.', 1)[0]
        for ext in ('.jpg', '.png'):
            p = ASSETS / (stem + ext)
            if p.exists():
                out.append((p, caption, size, own))
                break
        else:  # pragma: no cover
            raise SystemExit(f'missing plate: {name}')
    return out


def url(name, ref):
    stem = name.rsplit('.', 1)[0]
    for ext in ('.jpg', '.png'):
        if (ASSETS / (stem + ext)).exists():
            name = stem + ext
            break
    return ('https://cdn.statically.io/gh/mohammadalifatteh246-afk/Converter/'
            f'{ref}/translations/lord-of-the-mysteries/book/assets/{name}')
