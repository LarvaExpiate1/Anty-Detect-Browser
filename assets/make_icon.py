"""Generates assets/icon.ico (run once; the .ico is committed)."""
from pathlib import Path

from PIL import Image, ImageDraw

S = 1024


def make() -> Image.Image:
    grad = Image.new("RGBA", (S, S))
    px = grad.load()
    a, b = (124, 140, 255), (176, 108, 255)
    for y in range(S):
        for x in range(S):
            t = (x + y) / (2 * S)
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.28), fill=255)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)
    # stylised dolphin/fin from the in-app logo (32-unit viewBox scaled up)
    k = S / 32
    pts = [(9, 20.5), (11, 15.5), (14, 12.2), (18.6, 11), (21.3, 11.6), (23, 13.3), (20.4, 13.1),
           (18, 14.5), (21, 15.2), (22.5, 17.5), (18.5, 16.4), (14.3, 17.5), (11.5, 19.3)]
    ImageDraw.Draw(img).polygon([(x * k, y * k) for x, y in pts], fill=(255, 255, 255, 255))
    return img


if __name__ == "__main__":
    out = Path(__file__).with_name("icon.ico")
    make().save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    make().resize((256, 256), Image.LANCZOS).save(out.with_name("icon.png"))
    print("written", out)
