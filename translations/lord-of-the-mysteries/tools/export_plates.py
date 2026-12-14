#!/usr/bin/env python3
"""Export the original PDF's plates (covers, gallery, maps, posters) as images.

The source PDF carries its artwork in two shapes:
  * a single embedded JPEG per page (native bytes -> extracted byte-for-byte)
  * a composed page (trim, "End of Volume", map spreads, closing plate) whose
    art is vector + text, so those pages are rendered instead.

Every plate keeps the page number it came from, so placement in the Doc can be
checked against the source instead of guessed.

Usage:
    /tmp/v/bin/python tools/export_plates.py "<source pdf>"
"""
import json
import sys
from pathlib import Path

import pypdfium2 as pdfium
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'book' / 'assets'

# page -> (filename, label).  Order here is the order used in the Doc.
PLATES = [
    (1, 'front-cover.jpg', 'Front Cover'),
    (3, 'full-cover.jpg', 'Full Cover / Credits'),
    (4, 'copyright.jpg', 'Copyright'),
    (5, 'synopsis.jpg', 'Synopsis'),
    (2043, 'end-of-volume.png', 'End of Volume'),
    (2044, 'pathways-guide.jpg', 'Pathways Guide — cover'),
    (2046, 'pathway-twilight-giant.jpg', 'Pathway — Twilight Giant'),
    (2047, 'pathway-death.jpg', 'Pathway — Death'),
    (2048, 'pathway-darkness.jpg', 'Pathway — Darkness'),
    (2049, 'image-gallery.jpg', 'Image Gallery — cover'),
    (2050, 'char-klein-fool.jpg', 'Character — Klein Moretti, The Fool'),
    (2051, 'char-audrey.jpg', 'Character — Audrey Hall, Justice'),
    (2052, 'char-alger.jpg', 'Character — Alger Wilson, The Hanged Man'),
    (2053, 'char-derrick.jpg', 'Character — Derrick Berg, The Sun'),
    (2054, 'char-klein-scholar.jpg', 'Character — Klein Moretti, Seer'),
    (2055, 'char-klein-nighthawk.jpg', 'Character — Klein Moretti, Nighthawk'),
    (2056, 'char-dunn.jpg', 'Character — Dunn Smith'),
    (2057, 'map-tingen-spread.jpg', 'Map — Tingen (full spread)'),
    (2057, 'map-tingen-left.jpg', 'Map — Tingen (left half)'),
    (2057, 'map-tingen-right.jpg', 'Map — Tingen (right half)'),
    (2058, 'map-club-spread.jpg', 'Map — Divination Club (full spread)'),
    (2058, 'map-club-left.jpg', 'Map — Divination Club (left half)'),
    (2058, 'map-club-right.jpg', 'Map — Divination Club (right half)'),
    (2060, 'to-be-continued.png', 'To Be Continued — Faceless'),
    (2061, 'end-poster.png', 'End poster'),
]

# pages whose art is vector/composed and must be rendered instead of extracted
RENDER = {2043, 2060, 2061}
# two-page map spreads: the embedded art is already the full spread, so it is
# extracted at native resolution and cut down the middle (no render, no crop loss)
SPREADS = {2057, 2058}
SCALE = 2.4


def main(pdf):
    OUT.mkdir(parents=True, exist_ok=True)
    reader = PdfReader(pdf)
    doc = pdfium.PdfDocument(pdf)
    manifest = []

    for page_no, name, label in PLATES:
        dest = OUT / name
        if page_no in SPREADS:
            data = reader.pages[page_no - 1].images[0].data
            tmp = OUT / f'.spread-{page_no}.jpg'
            tmp.write_bytes(data)
            from PIL import Image
            with Image.open(tmp) as im:
                im = im.convert('RGB')
                w, h = im.size
                if name.endswith('spread.jpg'):
                    im.save(dest, quality=93)
                else:
                    box = (0, 0, w // 2, h) if name.endswith('left.jpg') \
                        else (w // 2, 0, w, h)
                    im.crop(box).save(dest, quality=93)
            tmp.unlink()
            how = 'spread half'
        elif page_no in RENDER:
            img = doc[page_no - 1].render(scale=SCALE).to_pil().convert('RGB')
            if page_no in SPREADS:
                w, h = img.size
                half = 'left' if name.endswith('left.jpg') else 'right'
                box = (0, 0, w // 2, h) if half == 'left' else (w // 2, 0, w, h)
                img = img.crop(box)
            img.save(dest, quality=92)
            how = 'rendered'
        else:
            pg = reader.pages[page_no - 1]
            data = pg.images[0].data
            dest.write_bytes(data)
            how = 'extracted'

        w, h = _size(dest)
        manifest.append({'file': f'assets/{name}', 'source_page': page_no,
                         'label': label, 'width': w, 'height': h,
                         'how': how})
        print(f'p{page_no:<5} {name:<28} {w}x{h}  {how}')

    (OUT / 'plates.json').write_text(
        json.dumps({'source_pages': '1,3,4,5,2043-2061', 'plates': manifest},
                   ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\n{len(manifest)} plates -> {OUT}')


def _size(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else
         '/tmp/arena-coding-uploads/Clown - LotM Vol. 1-compressed.pdf')
