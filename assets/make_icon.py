"""Generates assets/icon.ico and icon.png: the RRK Browser gem (run once; the files are committed)."""
from pathlib import Path

from PIL import Image, ImageDraw

S = 1024
# gem in a 32-unit box, the same shape as the logo in app/web/index.html
OUTLINE = [(8, 12.5), (11.8, 8), (20.2, 8), (24, 12.5), (16, 25)]
FACETS = [[(8, 12.5), (24, 12.5)], [(11.8, 8), (13.6, 12.5), (16, 8), (18.4, 12.5), (20.2, 8)],
          [(13.6, 12.5), (16, 25), (18.4, 12.5)]]


def make() -> Image.Image:
    grad = Image.new("RGBA", (S, S))
    px = grad.load()
    a, b = (124, 92, 255), (255, 86, 178)   # rare purple -> pink
    for y in range(S):
        for x in range(S):
            t = (x + y) / (2 * S)
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.28), fill=255)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)
    k = S / 32
    d = ImageDraw.Draw(img)
    d.polygon([(x * k, y * k) for x, y in OUTLINE], fill=(255, 255, 255, 255))
    # crown facet a bit darker so the gem reads at small sizes
    d.polygon([(x * k, y * k) for x, y in [(11.8, 8), (16, 8), (13.6, 12.5), (8, 12.5)]], fill=(226, 214, 255, 255))
    for line in FACETS:
        d.line([(x * k, y * k) for x, y in line], fill=(150, 110, 240, 255), width=int(S * 0.012), joint="curve")
    return img


if __name__ == "__main__":
    out = Path(__file__).with_name("icon.ico")
    img = make()
    img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    img.resize((256, 256), Image.LANCZOS).save(out.with_name("icon.png"))
    print("written", out)
