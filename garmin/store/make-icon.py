"""Draws the PrintHub icon (3 stacked print layers, fills the canvas) at any size. Usage: make-icon.py out.png size"""
import sys
from PIL import Image, ImageDraw
out, n = sys.argv[1], int(sys.argv[2])
k = 8; N = n * k
im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
m = N * 0.03                       # minimal margin
g = N * 0.05                       # gap between layers
h = (N - 2 * m - 2 * g) / 3
cols = [(0, 174, 66), (255, 152, 0), (66, 165, 245)]
for i, c in enumerate(cols):
    inset = N * 0.10 * i           # lower layers narrower, like a printed cone
    y = m + i * (h + g)
    d.rounded_rectangle([m + inset, y, N - m - inset, y + h], radius=h * 0.35, fill=c + (255,))
im.resize((n, n), Image.LANCZOS).save(out)
