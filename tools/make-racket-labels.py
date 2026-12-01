#!/usr/bin/env python3
"""Avery 5160 QR label sheet for the String Theory racket log.

Three QR codes per label, side by side, each with its racket number reverse-printed
in the middle of the code. Cut the label into thirds on the hairlines and you get one
small sticker per racket.

Grid geometry is lifted from the known-good Homebox sheet
(homebox-labels-100-129-avery5160.pdf), which already prints in register on this
printer and this label stock.

By default it fills all 30 label positions. Pass --cell to print only certain
positions, which is what you want when re-using a partly-stripped sheet.

Usage:
    python3 tools/make-racket-labels.py 19 20 21
    python3 tools/make-racket-labels.py 19 20 21 --cell 9,1
    python3 tools/make-racket-labels.py 19 20 21 -o qrcodes/racket-labels.pdf
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

BASE_URL = "https://doveryai.github.io/stringtheory"

# --- Avery 5160, in points. Measured off the Homebox sheet's content stream. ---
PAGE_W, PAGE_H = letter          # 612 x 792
LABEL_W, LABEL_H = 189.0, 72.0   # 2.625" x 1"
COL_X = (13.5, 211.5, 409.5)     # left edge of each column (198pt pitch)
ROW_TOP_0 = 756.0                # top edge of the first row (0.5" top margin)
ROW_PITCH = 72.0
N_ROWS = 10

# --- Label interior ---
PAD_X = 6.0          # white space between the die-cut edge and the outer QRs
GUTTER_MODULES = 8   # white space between neighboring QRs, in QR modules
EC_LEVEL = "H"       # needed so the number in the middle doesn't kill the code
CUT_GUIDES = True
CUT_GRAY = 0.72

# --- Number reversed out of the QR center ---
NUM_FONT = "Helvetica-Bold"
NUM_SIZE = 9.5
NUM_PAD_X = 3.0
NUM_PAD_Y = 2.2


def qr_matrix(payload, ec=EC_LEVEL):
    """Module matrix from qrencode. -s 1 -m 0 makes one pixel equal one module."""
    if not shutil.which("qrencode"):
        sys.exit("qrencode not found (apt install qrencode)")
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "qr.png"
        subprocess.run(
            ["qrencode", "-s", "1", "-m", "0", "-l", ec, "-o", str(png), payload],
            check=True,
        )
        img = Image.open(png).convert("RGBA").convert("L")
        w, h = img.size
        px = img.load()
        return [[px[x, y] < 128 for x in range(w)] for y in range(h)], w


def draw_qr(c, matrix, n, x, y, size):
    """Draw the matrix as vector rects, merging horizontal runs."""
    m = size / n
    c.setFillGray(0)
    for row in range(n):
        run = None
        for col in range(n + 1):
            on = col < n and matrix[row][col]
            if on and run is None:
                run = col
            elif not on and run is not None:
                c.rect(
                    x + run * m,
                    y + size - (row + 1) * m,
                    (col - run) * m,
                    m,
                    stroke=0,
                    fill=1,
                )
                run = None


def draw_number(c, text, cx, cy):
    """Knock the racket number out of the middle of the code on a white patch."""
    tw = c.stringWidth(text, NUM_FONT, NUM_SIZE)
    bw = tw + 2 * NUM_PAD_X
    bh = NUM_SIZE * 0.72 + 2 * NUM_PAD_Y
    c.setFillGray(1)
    c.rect(cx - bw / 2, cy - bh / 2, bw, bh, stroke=0, fill=1)
    c.setFillGray(0)
    c.setFont(NUM_FONT, NUM_SIZE)
    c.drawCentredString(cx, cy - NUM_SIZE * 0.72 / 2, text)


def build(rackets, out_path, cells=None):
    codes = []
    for r in rackets:
        payload = f"{BASE_URL}/racket{r}.html"
        matrix, n = qr_matrix(payload)
        codes.append((str(r), matrix, n, payload))

    # Size the QRs so three fit across the label with a gutter of GUTTER_MODULES
    # modules. Sharing quiet zone between neighbors buys a bigger module than
    # baking a full 4-module margin into each code would.
    n_max = max(c[2] for c in codes)
    usable = LABEL_W - 2 * PAD_X
    qr_size = usable / (3 + 2 * GUTTER_MODULES / n_max)
    gutter = qr_size * GUTTER_MODULES / n_max
    module = qr_size / n_max

    if qr_size > LABEL_H - 8:
        qr_size = LABEL_H - 8

    print(f"modules: {n_max}  qr: {qr_size:.2f}pt ({qr_size/72:.3f}in)")
    print(f"module: {module:.3f}pt = {module/72*25.4:.3f} mm  gutter: {gutter:.2f}pt")
    for num, _, _, payload in codes:
        print(f"  racket {num}: {payload}")

    c = canvas.Canvas(str(out_path), pagesize=(PAGE_W, PAGE_H))
    c.setTitle("String Theory racket QR labels (Avery 5160)")

    row_w = 3 * qr_size + 2 * gutter
    targets = cells or [(r, c) for r in range(1, N_ROWS + 1) for c in (1, 2, 3)]
    for row_n, col_n in targets:
        top = ROW_TOP_0 - (row_n - 1) * ROW_PITCH
        qr_y = top - LABEL_H / 2 - qr_size / 2
        for col_x in (COL_X[col_n - 1],):
            x0 = col_x + (LABEL_W - row_w) / 2
            for i, (num, matrix, n, _) in enumerate(codes):
                x = x0 + i * (qr_size + gutter)
                draw_qr(c, matrix, n, x, qr_y, qr_size)
                draw_number(c, num, x + qr_size / 2, qr_y + qr_size / 2)
                if CUT_GUIDES and i < len(codes) - 1:
                    gx = x + qr_size + gutter / 2
                    c.setStrokeGray(CUT_GRAY)
                    c.setLineWidth(0.25)
                    c.setDash(1.5, 1.5)
                    c.line(gx, top - LABEL_H + 3, gx, top - 3)
                    c.setDash()
    c.showPage()
    c.save()
    print(f"labels: {len(targets)} at " + ", ".join(f"r{r}c{c}" for r, c in targets))
    print(f"wrote {out_path}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rackets", nargs="+", help="racket numbers, left to right")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument(
        "--cell",
        action="append",
        metavar="ROW,COL",
        help="print only this label position (1-indexed, repeatable); "
        "default is all 30",
    )
    args = ap.parse_args()

    cells = None
    if args.cell:
        cells = []
        for spec in args.cell:
            try:
                r, c = (int(v) for v in spec.split(","))
            except ValueError:
                sys.exit(f"bad --cell {spec!r}, want ROW,COL like 9,1")
            if not 1 <= r <= N_ROWS or not 1 <= c <= 3:
                sys.exit(f"--cell {spec} out of range (rows 1-{N_ROWS}, cols 1-3)")
            cells.append((r, c))

    if len(args.rackets) != 3:
        sys.exit("this layout expects exactly 3 rackets per label")

    stem = f"racket-labels-{'-'.join(args.rackets)}"
    if cells:
        stem += "-" + "-".join(f"r{r}c{c}" for r, c in cells)
    out = Path(args.out or f"qrcodes/{stem}-avery5160.pdf")
    out.parent.mkdir(parents=True, exist_ok=True)
    build(args.rackets, out, cells)


if __name__ == "__main__":
    main()
