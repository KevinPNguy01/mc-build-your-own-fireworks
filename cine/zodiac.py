"""Turns pictures into flat firework shells: the twelve zodiac kanji (Yu Mincho) and flat versions of the animals
(Segoe UI Emoji, the colour emoji font that ships with Windows; the 3D animals come from cine/zodiac3d.py).

Every outline and every boundary between two colour areas becomes a line of stars, and the areas themselves get a
lighter fill, each star in the nearest firework colour. Output: cine/shapes/<name>.json, read by the cinematic
renderer's "image" shell ({"shape": "image", "file": "cine/shapes/dragon.json"}).

Run: python cine/zodiac.py
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "shapes")
EMOJI_FONT = "C:/Windows/Fonts/seguiemj.ttf"
KANJI_FONT = "C:/Windows/Fonts/yumindb.ttf"

SIGNS = [("rat", "🐀", "子"), ("ox", "🐂", "丑"), ("tiger", "🐅", "寅"), ("rabbit", "🐇", "卯"), ("dragon", "🐉", "辰"),
         ("snake", "🐍", "巳"), ("horse", "🐎", "午"), ("goat", "🐐", "未"), ("monkey", "🐒", "申"), ("rooster", "🐓", "酉"),
         ("dog", "🐕", "戌"), ("pig", "🐖", "亥")]

# firework colour names the renderer understands, with the colour each one ends up as in the sky
PALETTE = {
    "white": (225, 228, 230), "orange": (235, 110, 20), "magenta": (190, 70, 180), "light_blue": (70, 160, 215),
    "yellow": (245, 190, 40), "lime": (110, 185, 40), "pink": (225, 120, 160), "light_gray": (150, 150, 145),
    "cyan": (40, 140, 155), "purple": (125, 55, 175), "blue": (70, 75, 170), "brown": (130, 90, 60),
    "green": (100, 120, 60), "red": (175, 50, 45), "gold": (246, 208, 62),
}
NAMES = list(PALETTE)


def nearest(rgb):
    """Nearest firework colour, or None for black (the emoji outlines and eyes become gaps between colours)."""
    r, g, b = rgb
    hi, lo = max(rgb), min(rgb)
    if hi < 70:
        return None
    if hi - lo < 28:
        return NAMES.index("white" if hi > 170 else "light_gray")
    return min(range(len(NAMES)), key=lambda i: (PALETTE[NAMES[i]][0] - r) ** 2 * 2 + (PALETTE[NAMES[i]][1] - g) ** 2 * 3
               + (PALETTE[NAMES[i]][2] - b) ** 2)


def render(ch, font_path, size, color=True):
    font = ImageFont.truetype(font_path, size)
    im = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if color:
        d.text((size // 4, size // 4), ch, font=font, embedded_color=True)
    else:
        d.text((size // 4, size // 4), ch, font=font, fill=(255, 255, 255, 255))
    return im.crop(im.getbbox())


def shell(im, cells, fill_every=3, mono=None):
    """Grid of `cells` across the wider side. Each cell: edge star, fill star or nothing."""
    w, h = im.size
    step = max(w, h) / cells
    gw, gh = int(w / step) + 1, int(h / step) + 1
    px = im.load()
    label = {}
    for gy in range(gh):
        for gx in range(gw):
            # sample the cell's pixels: opaque ones vote for a colour
            votes = {}
            n = 0
            for sy in range(3):
                for sx in range(3):
                    x = min(w - 1, int((gx + (sx + 0.5) / 3) * step))
                    y = min(h - 1, int((gy + (sy + 0.5) / 3) * step))
                    p = px[x, y]
                    if p[3] > 250:
                        c = mono if mono is not None else nearest(p[:3])
                        if c is not None:
                            votes[c] = votes.get(c, 0) + 1
                            n += 1
            if n >= 5:
                label[(gx, gy)] = max(votes, key=votes.get)
    points = []
    for (gx, gy), c in label.items():
        edge = False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            o = label.get((gx + dx, gy + dy))
            if o is None or o != c:
                edge = True
                break
        if edge or (gx + 2 * gy) % fill_every == 0:
            points.append([gx, gh - 1 - gy, c])
    used = sorted({p[2] for p in points})
    remap = {c: i for i, c in enumerate(used)}
    return {"w": gw, "h": gh, "colors": [NAMES[c] for c in used], "points": [[x, y, remap[c]] for x, y, c in points]}


def main():
    os.makedirs(OUT, exist_ok=True)
    preview = Image.new("RGB", (6 * 180, 4 * 180), (8, 10, 20))
    draw = ImageDraw.Draw(preview)
    for i, (name, emoji, kanji) in enumerate(SIGNS):
        # the animals themselves are 3D now (cine/zodiac3d.py); the flat emoji versions are kept as *_flat
        for j, (key, im, cells, mono) in enumerate(((name + "_flat", render(emoji, EMOJI_FONT, 400), 150, None),
                                                     (name + "_kanji", render(kanji, KANJI_FONT, 400, color=False), 110, None))):
            data = shell(im, cells, fill_every=3 if j == 0 else 4, mono=NAMES.index("gold") if j == 1 else None)
            with open(os.path.join(OUT, key + ".json"), "w") as fh:
                json.dump(data, fh, separators=(",", ":"))
            # preview tile
            ox, oy = (i % 6) * 180, (i // 6 + 2 * j) * 180
            s = 170 / max(data["w"], data["h"])
            for x, y, c in data["points"]:
                col = PALETTE[data["colors"][c]]
                cx, cy = ox + 5 + x * s, oy + 5 + (data["h"] - 1 - y) * s
                draw.ellipse((cx - 0.9, cy - 0.9, cx + 0.9, cy + 0.9), fill=col)
            print(key, len(data["points"]), "stars", data["w"], "x", data["h"], data["colors"])
    preview.save(os.path.join(OUT, "preview.png"))


if __name__ == "__main__":
    main()
