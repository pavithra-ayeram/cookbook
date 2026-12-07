"""Draw the illustrated dish images used by the demo seed data.

    pip install Pillow
    python scripts/generate_seed_images.py

Output: backend/seed_data/images/*.jpg  (800x600).  They are simple illustrations,
not photographs - swap any file for a real photo using the same filename and re-run
`python -m backend.seed` to see it in the app.
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent.parent / "backend" / "seed_data" / "images"
W, H, S = 800, 600, 2                       # final size, supersampling factor
CX, CY = W * S // 2, H * S // 2 + 20


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def canvas(top, bottom):
    img = Image.new("RGB", (W * S, H * S))
    d = ImageDraw.Draw(img)
    t, b = rgb(top), rgb(bottom)
    for y in range(H * S):
        k = y / (H * S)
        d.line([(0, y), (W * S, y)], fill=tuple(int(t[i] + (b[i] - t[i]) * k) for i in range(3)))
    return img, d


def circle(d, cx, cy, r, fill, outline=None, width=0):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=outline, width=width)


def oval(d, cx, cy, rx, ry, fill, outline=None, width=0):
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline, width=width)


def scatter(d, rnd, cx, cy, radius, n, draw_one):
    for _ in range(n):
        a, r = rnd.uniform(0, 2 * math.pi), radius * math.sqrt(rnd.random())
        draw_one(cx + r * math.cos(a), cy + r * math.sin(a), rnd)


def shadow(img, box_fn, blur=26, offset=18):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    box_fn(ImageDraw.Draw(layer), offset)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    img.paste(layer, (0, 0), layer)


def plate(img, d, r=470, cy=None, rim="#f4f1ec"):
    cy = cy or CY
    shadow(img, lambda dd, o: circle(dd, CX + o, cy + o, r, (0, 0, 0, 90)))
    d = ImageDraw.Draw(img)
    circle(d, CX, cy, r, rgb(rim), outline=rgb("#d9d4cb"), width=6)
    circle(d, CX, cy, int(r * 0.80), rgb("#fbfaf8"), outline=rgb("#e6e1d8"), width=4)
    return d


def bowl(img, d, r, inner, cy=None):
    cy = cy or CY
    shadow(img, lambda dd, o: circle(dd, CX + o, cy + o, r, (0, 0, 0, 100)))
    d = ImageDraw.Draw(img)
    circle(d, CX, cy, r, rgb("#f1ede6"), outline=rgb("#cfc8bb"), width=6)
    circle(d, CX, cy, int(r * 0.88), rgb("#e4dfd6"))
    circle(d, CX, cy, int(r * 0.82), rgb(inner))
    return d


def finish(img, name):
    OUT.mkdir(parents=True, exist_ok=True)
    img = img.resize((W, H), Image.LANCZOS)
    img.save(OUT / f"{name}.jpg", quality=84, optimize=True)


# ------------------------------------------------------------------ the dishes
def garlic_butter_pasta():
    rnd = random.Random(1)
    img, d = canvas("#d9b48a", "#b98c5e")
    d = plate(img, d)
    for i in range(34):                                    # twirled spaghetti
        r = 330 - i * 7
        off = rnd.randint(-14, 14)
        d.arc([CX - r + off, CY - r * 0.82, CX + r + off, CY + r * 0.82], rnd.randint(0, 120), rnd.randint(200, 360),
              fill=rgb(rnd.choice(["#f0cf7a", "#e9c364", "#f6dc93"])), width=17)
    scatter(d, rnd, CX, CY, 290, 70, lambda x, y, r: oval(d, x, y, 16, 9, rgb("#f8efd2")))      # garlic
    scatter(d, rnd, CX, CY, 300, 90, lambda x, y, r: circle(d, x, y, 7, rgb("#4f8a3a")))        # parsley
    scatter(d, rnd, CX, CY, 260, 40, lambda x, y, r: oval(d, x, y, 18, 6, rgb("#fffdf5")))      # parmesan
    return img


def mug_omelette():
    rnd = random.Random(2)
    img, d = canvas("#bfd8e6", "#8fb5cc")
    shadow(img, lambda dd, o: dd.rounded_rectangle([CX - 300 + o, 440 + o, CX + 300 + o, 1000 + o], 60, fill=(0, 0, 0, 100)))
    d = ImageDraw.Draw(img)
    d.arc([CX + 190, 560, CX + 470, 860], 270, 90, fill=rgb("#f6f3ee"), width=56)               # handle
    d.rounded_rectangle([CX - 320, 520, CX + 320, 1040], 70, fill=rgb("#f6f3ee"), outline=rgb("#d5cfc4"), width=6)
    d.rounded_rectangle([CX - 320, 700, CX + 320, 820], 0, fill=rgb("#e7604f"))
    oval(d, CX, 520, 320, 60, rgb("#e8e2d8"))
    for dx, dy, rx, ry in [(0, -70, 290, 120), (-120, -120, 150, 90), (110, -130, 160, 100)]:    # fluffy omelette
        oval(d, CX + dx, 470 + dy + 40, rx, ry, rgb("#f7d34a"), outline=rgb("#e5b92d"), width=5)
    scatter(d, rnd, CX, 440, 190, 24, lambda x, y, r: d.rectangle([x - 11, y - 11, x + 11, y + 11], fill=rgb(rnd.choice(["#d9362f", "#59a63a", "#f0a22b"]))))
    scatter(d, rnd, CX, 420, 200, 30, lambda x, y, r: circle(d, x, y, 6, rgb("#2f7d2b")))
    for sx in (-100, 20, 140):                                                                  # steam
        d.arc([CX + sx - 40, 140, CX + sx + 40, 300], 90, 270, fill=(255, 255, 255), width=10)
        d.arc([CX + sx - 40, 280, CX + sx + 40, 400], 270, 450, fill=(255, 255, 255), width=10)
    return img


def tray_bake():
    rnd = random.Random(3)
    img, d = canvas("#cdb79a", "#a89272")
    shadow(img, lambda dd, o: dd.rounded_rectangle([160 + o, 150 + o, 1440 + o, 1060 + o], 50, fill=(0, 0, 0, 110)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([160, 150, 1440, 1060], 50, fill=rgb("#4a4a4f"), outline=rgb("#2f2f33"), width=10)
    d.rounded_rectangle([220, 210, 1380, 1000], 30, fill=rgb("#5a5a60"))
    for _ in range(26):                                                                         # carrots
        x, y, a = rnd.randint(300, 1280), rnd.randint(280, 920), rnd.uniform(0, math.pi)
        dx, dy = math.cos(a) * 80, math.sin(a) * 80
        d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=rgb("#e8782a"), width=34)
        d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=rgb("#f09a4e"), width=14)
    for _ in range(30):                                                                         # potatoes
        x, y = rnd.randint(280, 1300), rnd.randint(260, 940)
        d.rounded_rectangle([x - 42, y - 42, x + 42, y + 42], 16, fill=rgb("#d9a85c"), outline=rgb("#b98a3d"), width=5)
        d.rounded_rectangle([x - 26, y - 26, x + 20, y + 14], 10, fill=rgb("#ebc47e"))
    for _ in range(14):                                                                         # red onion
        x, y = rnd.randint(300, 1280), rnd.randint(280, 920)
        d.arc([x - 36, y - 36, x + 36, y + 36], 20, 300, fill=rgb("#9b3d7a"), width=14)
    scatter(d, rnd, CX, CY, 560, 80, lambda x, y, r: circle(d, x, y, 7, rgb("#4f8a3a")))
    return img


def tomato_soup():
    rnd = random.Random(4)
    img, d = canvas("#cfd8dc", "#a7b4ba")
    d = bowl(img, d, 470, "#d8452e")
    circle(d, CX, CY, 300, rgb("#e0583a"))
    for i in range(3):                                                                          # cream swirl
        d.arc([CX - 210 + i * 40, CY - 210 + i * 40, CX + 210 - i * 40, CY + 210 - i * 40], 200 + i * 60, 520 + i * 60, fill=rgb("#fbeee0"), width=18)
    for dx, dy, a in [(-30, -10, 20), (40, 20, 130), (0, 50, 250)]:                              # basil
        x, y = CX + dx, CY + dy
        d.polygon([(x + math.cos(math.radians(a + t)) * r, y + math.sin(math.radians(a + t)) * r * 0.55)
                   for t, r in [(0, 90), (30, 55), (60, 30), (180, 20), (300, 30), (330, 55)]], fill=rgb("#3f8f3a"))
    scatter(d, rnd, CX, CY, 230, 12, lambda x, y, r: d.rounded_rectangle([x - 18, y - 18, x + 18, y + 18], 6, fill=rgb("#d9a85c")))
    scatter(d, rnd, CX, CY, 260, 40, lambda x, y, r: circle(d, x, y, 4, rgb("#2d2d2d")))
    return img


def fried_rice():
    rnd = random.Random(5)
    img, d = canvas("#d8c3a5", "#b79f7c")
    d = bowl(img, d, 460, "#f3ecdd")
    scatter(d, rnd, CX, CY, 330, 650, lambda x, y, r: oval(d, x, y, 17, 7, rgb(rnd.choice(["#fffaf0", "#f1e6cc", "#e0cfa4"])), outline=rgb("#d9c9a2")))
    scatter(d, rnd, CX, CY, 320, 80, lambda x, y, r: circle(d, x, y, 10, rgb("#4ea33d")))        # peas
    scatter(d, rnd, CX, CY, 320, 45, lambda x, y, r: d.rectangle([x - 11, y - 11, x + 11, y + 11], fill=rgb("#ee8a2d")))
    scatter(d, rnd, CX, CY, 320, 38, lambda x, y, r: d.rounded_rectangle([x - 24, y - 14, x + 24, y + 14], 8, fill=rgb("#f6d44b")))
    scatter(d, rnd, CX, CY, 320, 30, lambda x, y, r: d.arc([x - 14, y - 14, x + 14, y + 14], 0, 300, fill=rgb("#6bbd4f"), width=6))
    return img


def margherita_pizza():
    rnd = random.Random(6)
    img, d = canvas("#6b4a2f", "#4d321e")
    for y in range(0, H * S, 90):                                                               # wooden table
        d.line([(0, y), (W * S, y)], fill=rgb("#5a3d27"), width=6)
    shadow(img, lambda dd, o: circle(dd, CX + o, CY + o, 480, (0, 0, 0, 130)))
    d = ImageDraw.Draw(img)
    circle(d, CX, CY, 480, rgb("#c99a64"), outline=rgb("#a87b48"), width=6)
    circle(d, CX, CY, 440, rgb("#e3b878"))
    circle(d, CX, CY, 380, rgb("#d4412b"))
    scatter(d, rnd, CX, CY, 340, 26, lambda x, y, r: oval(d, x, y, rnd.randint(48, 78), rnd.randint(34, 55), rgb("#fbf3dc")))   # mozzarella
    for _ in range(7):                                                                          # tomato slices
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(60, 280)
        circle(d, CX + r * math.cos(a), CY + r * math.sin(a), 36, rgb("#c72a22"), outline=rgb("#8e1a14"), width=4)
    for _ in range(8):                                                                          # basil
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(40, 300)
        oval(d, CX + r * math.cos(a), CY + r * math.sin(a), 34, 18, rgb("#3a8a35"))
    for i in range(8):                                                                          # slice lines
        a = math.radians(i * 45 + 22)
        d.line([(CX, CY), (CX + 440 * math.cos(a), CY + 440 * math.sin(a))], fill=rgb("#b9803f"), width=5)
    return img


def greek_salad():
    rnd = random.Random(7)
    img, d = canvas("#d7e3d0", "#b4c8a9")
    d = bowl(img, d, 470, "#eef3e8")
    scatter(d, rnd, CX, CY, 320, 16, lambda x, y, r: (circle(d, x, y, 50, rgb("#b8dc9a"), outline=rgb("#4f8a3a"), width=9), circle(d, x, y, 22, rgb("#dff0cc"))))
    scatter(d, rnd, CX, CY, 320, 14, lambda x, y, r: d.pieslice([x - 56, y - 56, x + 56, y + 56], rnd.randint(0, 300), rnd.randint(0, 300) + 70, fill=rgb("#da3b2c")))
    scatter(d, rnd, CX, CY, 330, 18, lambda x, y, r: d.arc([x - 38, y - 38, x + 38, y + 38], rnd.randint(0, 180), rnd.randint(200, 360), fill=rgb("#a64a8b"), width=11))
    scatter(d, rnd, CX, CY, 320, 12, lambda x, y, r: oval(d, x, y, 30, 22, rgb("#3a2b3a")))
    scatter(d, rnd, CX, CY, 320, 12, lambda x, y, r: d.rectangle([x - 34, y - 34, x + 34, y + 34], fill=rgb("#fbf8ef"), outline=rgb("#e4dfcf"), width=4))
    scatter(d, rnd, CX, CY, 340, 70, lambda x, y, r: circle(d, x, y, 5, rgb("#5a8a2f")))
    return img


def pancakes():
    rnd = random.Random(8)
    img, d = canvas("#e8d5c0", "#c9ae93")
    d = plate(img, d, r=470, cy=CY + 60)
    for i in range(5):                                                                          # stack of pancakes
        y = CY + 150 - i * 62
        oval(d, CX, y + 24, 290, 74, rgb("#b97a3a"))
        oval(d, CX, y, 290, 74, rgb("#e0a661"), outline=rgb("#b97a3a"), width=6)
    oval(d, CX, CY - 180, 280, 70, rgb("#eab774"))
    d.polygon([(CX - 260, CY - 180), (CX - 230, CY - 100), (CX - 190, CY - 175)], fill=rgb("#b5651d"))    # syrup
    oval(d, CX, CY - 170, 190, 44, rgb("#b5651d"))
    for x, h in [(-210, 150), (-110, 110), (60, 170), (170, 120), (250, 90)]:
        d.rounded_rectangle([CX + x - 26, CY - 180, CX + x + 26, CY - 180 + h], 24, fill=rgb("#b5651d"))
    d.rounded_rectangle([CX - 55, CY - 250, CX + 55, CY - 190], 10, fill=rgb("#fbe38a"), outline=rgb("#e5c85a"), width=4)  # butter
    for dx, dy in [(-150, -230), (120, -215), (-20, -140), (190, -160), (-230, -150)]:
        circle(d, CX + dx, CY + dy, 24, rgb("#3b4aa0"), outline=rgb("#2a357a"), width=4)
    return img


def chickpea_curry():
    rnd = random.Random(9)
    img, d = canvas("#d9c7a8", "#b9a07c")
    d = bowl(img, d, 440, "#d9822b", cy=CY - 10)
    circle(d, CX, CY - 10, 300, rgb("#e69a3c"))
    scatter(d, rnd, CX, CY - 10, 270, 60, lambda x, y, r: circle(d, x, y, 28, rgb("#e0b872"), outline=rgb("#c4964d"), width=5))
    scatter(d, rnd, CX, CY - 10, 280, 30, lambda x, y, r: oval(d, x, y, 36, 16, rgb("#2f7d2b")))      # spinach
    scatter(d, rnd, CX, CY - 10, 280, 80, lambda x, y, r: circle(d, x, y, 6, rgb("#5aa84a")))          # cilantro
    d.arc([CX - 120, CY - 140, CX + 120, CY + 110], 200, 330, fill=rgb("#fbf3dc"), width=16)           # coconut swirl
    oval(d, CX + 280, CY + 250, 120, 80, rgb("#fffaf0"), outline=rgb("#e2d9c4"), width=5)                # rice
    scatter(d, rnd, CX + 280, CY + 250, 90, 40, lambda x, y, r: oval(d, x, y, 12, 5, rgb("#efe5cb")))
    d.pieslice([CX - 440, CY + 200, CX - 300, CY + 340], 180, 270, fill=rgb("#8bc34a"))                 # lime
    return img


def peanut_noodles():
    rnd = random.Random(10)
    img, d = canvas("#c9d6e2", "#9fb2c4")
    d = bowl(img, d, 450, "#d9a66a")
    for i in range(46):
        r = 320 - i * 5
        o = rnd.randint(-30, 30)
        d.arc([CX - r + o, CY - r * 0.9, CX + r + o, CY + r * 0.9], rnd.randint(0, 180), rnd.randint(200, 360), fill=rgb(rnd.choice(["#ecc88a", "#e2b872", "#f3d9a2"])), width=13)
    scatter(d, rnd, CX, CY, 290, 35, lambda x, y, r: oval(d, x, y, 18, 14, rgb("#9a6a35"), outline=rgb("#6e4a22"), width=3))
    scatter(d, rnd, CX, CY, 290, 28, lambda x, y, r: d.arc([x - 14, y - 14, x + 14, y + 14], 0, 330, fill=rgb("#6bbd4f"), width=6))
    scatter(d, rnd, CX, CY, 260, 8, lambda x, y, r: d.arc([x - 22, y - 22, x + 22, y + 22], 0, 330, fill=rgb("#c8332a"), width=5))
    d.line([(CX + 300, CY - 330), (CX + 520, CY + 330)], fill=rgb("#8a5a2b"), width=16)                # chopsticks
    d.line([(CX + 350, CY - 340), (CX + 580, CY + 300)], fill=rgb("#8a5a2b"), width=16)
    return img


def avocado_toast():
    rnd = random.Random(11)
    img, d = canvas("#e9dcc7", "#cdbb9d")
    d = plate(img, d)
    for dx, dy, a in [(-130, -40, -8), (150, 70, 6)]:
        x, y = CX + dx, CY + dy
        shadow(img, lambda dd, o: dd.rounded_rectangle([x - 230 + o, y - 190 + o, x + 230 + o, y + 190 + o], 60, fill=(0, 0, 0, 70)), blur=14, offset=8)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([x - 230, y - 190, x + 230, y + 190], 60, fill=rgb("#d6a45e"), outline=rgb("#b07c34"), width=8)
        d.rounded_rectangle([x - 200, y - 160, x + 200, y + 160], 40, fill=rgb("#f0cf90"))
        d.rounded_rectangle([x - 175, y - 135, x + 175, y + 135], 50, fill=rgb("#8fbf4f"))
        for _ in range(6):
            circle(d, x + rnd.randint(-130, 130), y + rnd.randint(-100, 100), rnd.randint(30, 55), rgb("#a6d05f"))
        scatter(d, rnd, x, y, 130, 14, lambda px, py, r: circle(d, px, py, 4, rgb("#c8332a")))
    circle(d, CX + 160, CY + 60, 82, rgb("#fffdf8"), outline=rgb("#ece6d8"), width=4)                  # fried egg
    circle(d, CX + 160, CY + 60, 38, rgb("#f4b81f"))
    circle(d, CX + 148, CY + 48, 12, rgb("#fde58a"))
    return img


def banana_smoothie():
    rnd = random.Random(12)
    img, d = canvas("#f3e3c3", "#e0c79b")
    shadow(img, lambda dd, o: dd.polygon([(CX - 250 + o, 200 + o), (CX + 250 + o, 200 + o), (CX + 200 + o, 1060 + o), (CX - 200 + o, 1060 + o)], fill=(0, 0, 0, 90)))
    d = ImageDraw.Draw(img)
    d.polygon([(CX - 250, 200), (CX + 250, 200), (CX + 200, 1060), (CX - 200, 1060)], fill=rgb("#f3f8fb"), outline=rgb("#c9d6de"))
    d.polygon([(CX - 238, 330), (CX + 238, 330), (CX + 190, 1040), (CX - 190, 1040)], fill=rgb("#f6e6b4"))
    d.polygon([(CX - 238, 330), (CX + 238, 330), (CX + 232, 380), (CX - 232, 380)], fill=rgb("#fbf1cf"))
    scatter(d, rnd, CX, 700, 150, 70, lambda x, y, r: circle(d, x, y, 4, rgb("#b98a4a")))               # oats
    d.polygon([(CX - 205, 470), (CX - 140, 460), (CX - 150, 980), (CX - 185, 980)], fill=(255, 255, 255))   # glass shine
    d.line([(CX + 70, 120), (CX + 150, 880)], fill=rgb("#e0524a"), width=30)                              # straw
    d.line([(CX + 70, 120), (CX + 20, 90)], fill=rgb("#e0524a"), width=30)
    circle(d, CX + 190, 250, 70, rgb("#f6d44b"), outline=rgb("#d9b32a"), width=8)                          # banana slice on rim
    circle(d, CX + 190, 250, 28, rgb("#fbeaa0"))
    oval(d, 330, 960, 130, 36, rgb("#f6d44b"), outline=rgb("#d9b32a"), width=6)
    oval(d, 1290, 980, 120, 36, rgb("#f6d44b"), outline=rgb("#d9b32a"), width=6)
    return img


DISHES = {
    "seedgarlicbutterpasta": garlic_butter_pasta,
    "seedmugomelette": mug_omelette,
    "seedroastedveggietraybake": tray_bake,
    "seedtomatobasilsoup": tomato_soup,
    "seedeggfriedrice": fried_rice,
    "seedmargheritapizza": margherita_pizza,
    "seedgreeksalad": greek_salad,
    "seedfluffypancakes": pancakes,
    "seedchickpeacoconutcurry": chickpea_curry,
    "seedpeanutnoodles": peanut_noodles,
    "seedavocadotoastegg": avocado_toast,
    "seedbananaoatsmoothie": banana_smoothie,
}

if __name__ == "__main__":
    for name, fn in DISHES.items():
        finish(fn(), name)
        print("wrote", name + ".jpg")
