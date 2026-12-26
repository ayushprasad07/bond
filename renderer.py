"""Glyph atlas and fast frame rendering (Pillow + NumPy)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = ["/System/Library/Fonts/Menlo.ttc", "C:/Windows/Fonts/consola.ttf",
         "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf", "cour.ttf"]

def load_font(size):
    for name in FONTS:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    raise RuntimeError("No monospaced font found. Install DejaVu Sans Mono.")

class GlyphRenderer:
    def __init__(self, chars, cell_width, word=False):
        font = load_font(max(5, round(cell_width / 0.6)))
        self.cw = max(3, round(font.getlength("M")))
        self.ch = max(5, sum(font.getmetrics()))
        def glyph(c, scale=1.0, stroke=0):
            f = font if scale == 1.0 else load_font(max(4, round(font.size * scale)))
            img = Image.new("L", (self.cw, self.ch), 0)
            ImageDraw.Draw(img).text((self.cw / 2, self.ch / 2), c, fill=255, font=f,
                                     anchor="mm", stroke_width=stroke, stroke_fill=255)
            # Threshold so pixels are strictly black or white.
            return np.where(np.array(img) > 80, 255, 0).astype(np.uint8)

        if word:  # blank, then the word at four weights: small to bold
            styles = [(0.6, 0), (0.8, 0), (1.0, 0), (1.05, 1)]
            glyphs = [glyph(" ")] + [glyph(c, *st) for st in styles for c in chars]
        else:
            glyphs = sorted((glyph(c) for c in dict.fromkeys(" " + chars)),
                            key=lambda g: g.mean())  # order by real ink density
        self.atlas = np.stack(glyphs)

    def render(self, indices):
        rows, cols = indices.shape
        return self.atlas[indices].transpose(0, 2, 1, 3).reshape(rows * self.ch, cols * self.cw)
