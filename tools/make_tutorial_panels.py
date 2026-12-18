"""Builds the tutorial panel images used by tutorial/tutorial.py.

    python tools/make_tutorial_panels.py

Reads  tools/tutorial_panel_source.png  (your "LOOK AROUND" sample frame)
Writes assets/textures/ui/tutorial/step_01.png ... step_11.png and complete.png

It keeps your frame and header, clears the sample content, then draws each step's
title, hint, icons and "STEP n / 11" in the same style. To change a step, edit
STEPS below and run it again - or just paint over any step_XX.png by hand.
Needs: pip install pillow
"""
import os
import random

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "tutorial_panel_source.png")
FONT = os.path.join(ROOT, "tools", "fonts", "PressStart2P-Regular.ttf")
OUT = os.path.join(ROOT, "assets", "textures", "ui", "tutorial")

CENTER_X = 416          # middle of the panel interior
ORANGE = ((255, 190, 20), (240, 110, 0))
GRAY = ((235, 235, 235), (170, 170, 170))
YELLOW = ((255, 215, 30), (240, 150, 0))
GREEN = ((150, 255, 110), (30, 170, 40))

# (title, hint, icon name)
STEPS = [
    ("LOOK AROUND", "MOVE YOUR MOUSE TO LOOK AROUND.", "look"),
    ("MOVE", "WALK FORWARD WITH W A S D.", "wasd"),
    ("SPRINT", "HOLD SHIFT WHILE MOVING TO SPRINT.", "sprint"),
    ("JUMP", "PRESS SPACE TO JUMP.", "jump"),
    ("SHOOT", "LEFT CLICK TO FIRE. DESTROY THE 3 TARGETS.", "shoot"),
    ("SWITCH WEAPON", "PRESS Q OR SCROLL TO SWITCH TO YOUR FISTS.", "switch"),
    ("PUNCH", "WALK UP TO THE TARGET AND PUNCH IT.", "punch"),
    ("AMMO", "AMMO IS LOW. WALK INTO THE AMMO PICKUP.", "ammo"),
    ("HEALTH", "HEALTH IS LOW. WALK INTO THE HEALTH PICKUP.", "health"),
    ("FIGHT", "A REAL IMP IS COMING. KILL IT FIRST!", "imp"),
    ("EXIT", "WALK TO THE EXIT AT THE END OF THE HALL.", "exit"),
]

src = Image.open(SRC).convert("RGBA")


def font(size):
    return ImageFont.truetype(FONT, int(size))


# ------------------------------------------------------------------ frame
def mirror_tile(patch, size):
    """Fill a (w, h) image by repeating `patch`, mirroring every other tile."""
    w, h = size
    pw, ph = patch.size
    out = Image.new("RGBA", size)
    for j in range(0, h // ph + 1):
        for i in range(0, w // pw + 1):
            t = patch
            if i % 2:
                t = t.transpose(Image.FLIP_LEFT_RIGHT)
            if j % 2:
                t = t.transpose(Image.FLIP_TOP_BOTTOM)
            out.paste(t, (i * pw, j * ph))
    return out


def noise_fill(box, patch_box):
    """Dark flat fill with the same average colour and grain as a clean patch."""
    patch = src.crop(patch_box).convert("RGB")
    px = list(patch.get_flattened_data()) if hasattr(patch, 'get_flattened_data') else list(patch.getdata())
    mean = [sum(c[k] for c in px) / len(px) for k in range(3)]
    sd = [(sum((c[k] - mean[k]) ** 2 for c in px) / len(px)) ** 0.5 for k in range(3)]
    w, h = box[2] - box[0], box[3] - box[1]
    rnd = random.Random(7)
    img = Image.new("RGBA", (w, h))
    data = []
    for _ in range(w * h):
        n = rnd.gauss(0, 1)
        data.append(tuple(max(0, min(255, int(mean[k] + n * sd[k]))) for k in range(3)) + (255,))
    img.putdata(data)
    return img


def build_frame():
    """Your panel with the sample title, hint, icon and step texts removed."""
    f = src.copy()
    clean = src.crop((72, 195, 266, 275))            # empty interior, left of the arrow
    for box in ((64, 80, 770, 275), (112, 275, 720, 321)):
        size = (box[2] - box[0], box[3] - box[1])
        f.paste(mirror_tile(clean, size), box[:2])
    f.paste(noise_fill((96, 331, 340, 359), (308, 331, 340, 359)), (96, 331))   # "STEP 1 / 11"
    f.paste(noise_fill((545, 331, 748, 359), (536, 331, 580, 359)), (545, 331))   # "NEXT"
    return f


# ------------------------------------------------------------------ text
def gradient(size, top, bottom):
    w, h = size
    g = Image.new("RGBA", size)
    d = ImageDraw.Draw(g)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3)) + (255,))
    return g


def text_img(text, size, colors, outline=4, bold=1):
    """Chunky outlined text with a vertical colour gradient (your title style)."""
    fnt = font(size)
    l, t, r, b = fnt.getbbox(text, stroke_width=outline + bold)
    pad = 2
    w, h = r - l + pad * 2, b - t + pad * 2
    pos = (pad - l, pad - t)
    shadow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(shadow).text(pos, text, font=fnt, fill=255, stroke_width=outline + bold, stroke_fill=255)
    fill = Image.new("L", (w, h), 0)
    ImageDraw.Draw(fill).text(pos, text, font=fnt, fill=255, stroke_width=bold, stroke_fill=255)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(Image.new("RGBA", (w, h), (0, 0, 0, 255)), (0, 0), shadow)
    out.paste(gradient((w, h), *colors), (0, 0), fill)
    return out


def fit_text(text, max_w, start, colors, min_size=14, outline=3, bold=0):
    size = start
    while True:
        img = text_img(text, size, colors, outline, bold)
        if img.width <= max_w or size <= min_size:
            return img
        size -= 1


def paste_center(canvas, img, cx, cy):
    canvas.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


def wrap_two_lines(text):
    words = text.split()
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        score = abs(len(a) - len(b))
        if best is None or score < best[0]:
            best = (score, a, b)
    return best[1], best[2]


# ------------------------------------------------------------------ icons
SS = 4  # supersampling for smooth shapes


def canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def finish(img):
    return img.resize((img.width // SS, img.height // SS), Image.LANCZOS)


def rrect(d, box, r, fill, outline=(0, 0, 0, 255), width=3):
    b = [v * SS for v in box]
    d.rounded_rectangle(b, radius=r * SS, fill=outline)
    d.rounded_rectangle([b[0] + width * SS, b[1] + width * SS, b[2] - width * SS, b[3] - width * SS],
                        radius=max(1, (r - width)) * SS, fill=fill)


def keycap(label, w, h, size=None, hot=False):
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    top, bottom = ((255, 90, 70), (190, 20, 20)) if hot else ((238, 238, 238), (165, 165, 165))
    rrect(d, (0, 0, w, h), 9, bottom)
    face = gradient((int((w - 8) * SS), int((h - 12) * SS)), top, bottom).convert("RGBA")
    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, face.width - 1, face.height - 1], radius=6 * SS, fill=255)
    img.paste(face, (4 * SS, 4 * SS), mask)
    out = finish(img)
    size = size or (h * 0.42)
    fnt = font(size)
    t = Image.new("RGBA", out.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(t)
    l, tp, r, b = fnt.getbbox(label)
    ink = (255, 255, 255, 255) if hot else (35, 35, 35, 255)
    td.text(((w - (r - l)) / 2 - l, (h - 8 - (b - tp)) / 2 - tp + 2), label, font=fnt, fill=ink)
    out.alpha_composite(t)
    return out


def mouse(left_click=False, scroll=False):
    """Your mouse art. left_click lights the left button, scroll keeps the red wheel."""
    m = src.crop((372, 200, 462, 313)).copy()
    px = m.load()
    for y in range(m.height):
        for x in range(m.width):
            r, g, b, a = px[x, y]
            ox, oy = x + 372, y + 200
            if left_click:
                if 379 <= ox <= 407 and 208 <= oy <= 251 and abs(r - g) < 12 and r > 120:
                    px[x, y] = (min(255, int(r * 1.1)), int(g * 0.08), int(b * 0.08), a)
                elif 409 <= ox <= 427 and 208 <= oy <= 251 and r > 150 and g < 90:   # wheel back to grey
                    px[x, y] = (150, 150, 150, a)
    return m


def arrow(direction, color=(235, 25, 20, 255), w=40, h=46):
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    pts = [(w / 2, 2), (w - 2, h / 2 + 2), (w * 0.68, h / 2 + 2), (w * 0.68, h - 2),
           (w * 0.32, h - 2), (w * 0.32, h / 2 + 2), (2, h / 2 + 2)]
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=color, outline=(0, 0, 0, 255), width=3 * SS)
    out = finish(img)
    return out if direction == "up" else out.transpose(Image.FLIP_TOP_BOTTOM)


def target_icon(s=104):
    img = canvas(s, s)
    d = ImageDraw.Draw(img)
    cols = [(0, 0, 0), (225, 25, 20), (245, 245, 245), (225, 25, 20), (245, 245, 245), (225, 25, 20)]
    for i, c in enumerate(cols):
        r = (s / 2) * (1 - i * 0.17)
        d.ellipse([(s / 2 - r) * SS, (s / 2 - r) * SS, (s / 2 + r) * SS, (s / 2 + r) * SS], fill=c + (255,))
    return finish(img)


def dummy_icon():
    w, h = 74, 104
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    rrect(d, (4, 2, w - 4, h - 2), 8, (200, 30, 30, 255), width=4)
    cx, cy, r = w / 2, h / 2, 17
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=(0, 0, 0, 255))
    r -= 3
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=(250, 250, 250, 255))
    return finish(img)


def ammo_icon(s=100):
    img = canvas(s, s)
    d = ImageDraw.Draw(img)
    rrect(d, (2, 2, s - 2, s - 2), 8, (232, 188, 36, 255), width=4)
    rrect(d, (s * 0.24, s * 0.24, s * 0.76, s * 0.76), 4, (255, 226, 90, 255), outline=(120, 80, 0, 255), width=4)
    return finish(img)


def health_icon(s=100):
    img = canvas(s, s)
    d = ImageDraw.Draw(img)
    rrect(d, (2, 2, s - 2, s - 2), 10, (240, 240, 240, 255), width=4)
    arm, t = s * 0.62, s * 0.11
    c = s / 2
    d.rectangle([(c - t) * SS, (c - arm / 2) * SS, (c + t) * SS, (c + arm / 2) * SS], fill=(215, 25, 25, 255))
    d.rectangle([(c - arm / 2) * SS, (c - t) * SS, (c + arm / 2) * SS, (c + t) * SS], fill=(215, 25, 25, 255))
    return finish(img)


def imp_icon(s=112):
    img = canvas(s, s)
    d = ImageDraw.Draw(img)
    k = (0, 0, 0, 255)
    for sx in (1, -1):    # horns
        x0 = s / 2 + sx * s * 0.30
        d.polygon([(x0 * SS, s * 0.30 * SS), ((x0 + sx * s * 0.16) * SS, s * 0.02 * SS),
                   ((x0 - sx * s * 0.05) * SS, s * 0.46 * SS)], fill=(150, 20, 15, 255), outline=k, width=3 * SS)
    d.ellipse([s * 0.14 * SS, s * 0.22 * SS, s * 0.86 * SS, s * 0.94 * SS], fill=(205, 45, 30, 255), outline=k, width=4 * SS)
    for sx in (1, -1):    # eyes
        cx = s / 2 + sx * s * 0.17
        d.polygon([((cx - sx * s * 0.11) * SS, s * 0.46 * SS), ((cx + sx * s * 0.11) * SS, s * 0.52 * SS),
                   ((cx + sx * s * 0.07) * SS, s * 0.60 * SS), ((cx - sx * s * 0.08) * SS, s * 0.56 * SS)],
                  fill=(255, 225, 40, 255), outline=k, width=2 * SS)
    zig = []
    for i in range(7):
        zig.append(((s * 0.30 + i * s * 0.07) * SS, (s * 0.72 + (s * 0.07 if i % 2 else 0)) * SS))
    d.line(zig, fill=(250, 250, 250, 255), width=4 * SS)
    return finish(img)


def portal_icon(s=112):
    img = canvas(s, s)
    d = ImageDraw.Draw(img)
    d.ellipse([2 * SS, 2 * SS, (s - 2) * SS, (s - 2) * SS], fill=(0, 0, 0, 255))
    rings = [(255, 120, 0), (255, 160, 10), (255, 200, 30), (255, 235, 90)]
    for i, c in enumerate(rings):
        r = (s / 2 - 5) * (1 - i * 0.22)
        d.ellipse([(s / 2 - r) * SS, (s / 2 - r) * SS, (s / 2 + r) * SS, (s / 2 + r) * SS], fill=c + (255,))
    for i, (r, a0) in enumerate(((s * 0.40, 200), (s * 0.28, 100), (s * 0.16, 20))):
        d.arc([(s / 2 - r) * SS, (s / 2 - r) * SS, (s / 2 + r) * SS, (s / 2 + r) * SS], a0, a0 + 230,
              fill=(210, 70, 0, 255), width=5 * SS)
    return finish(img)


def label(text, size=22, colors=GRAY):
    return text_img(text, size, colors, outline=3, bold=0)


def row(parts, gap=26):
    """Lay out images left to right, vertically centred, as one strip."""
    w = sum(p.width for p in parts) + gap * (len(parts) - 1)
    h = max(p.height for p in parts)
    strip = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = 0
    for p in parts:
        strip.alpha_composite(p, (x, (h - p.height) // 2))
        x += p.width + gap
    return strip


def make_icon(name):
    if name == "look":
        return src.crop((262, 198, 572, 316)).copy()
    if name == "wasd":
        k = 46
        w, a, s, d = (keycap(c, k, k, 24, hot=(c == "W")) for c in "WASD")
        strip = Image.new("RGBA", (k * 3 + 12, k * 2 + 4), (0, 0, 0, 0))
        strip.alpha_composite(w, (k + 6, 0))
        for i, key in enumerate((a, s, d)):
            strip.alpha_composite(key, (i * (k + 6), k + 4))
        return strip
    if name == "sprint":
        return row([keycap("SHIFT", 160, 56, 24, hot=True), label("+", 32), keycap("W", 56, 56, 24)], 22)
    if name == "jump":
        return keycap("SPACE", 300, 60, 24, hot=True)
    if name == "shoot":
        return row([mouse(left_click=True), arrow("up").rotate(-90, expand=True), target_icon()], 28)
    if name == "switch":
        return row([keycap("Q", 60, 60, 24, hot=True), label("OR", 24), arrow("up"), mouse(), arrow("down")], 22)
    if name == "punch":
        return row([mouse(left_click=True), arrow("up").rotate(-90, expand=True), dummy_icon()], 28)
    if name == "ammo":
        return ammo_icon()
    if name == "health":
        return health_icon()
    if name == "imp":
        return imp_icon()
    if name == "exit":
        return portal_icon()
    raise ValueError(name)


# ------------------------------------------------------------------ panels
def build_panel(frame, n):
    title, hint, icon = STEPS[n]
    p = frame.copy()
    paste_center(p, fit_text(title, 600, 48, ORANGE, outline=4, bold=2), CENTER_X, 112)

    one = fit_text(hint, 670, 20, GRAY, min_size=18)
    if len(hint) > 38 and one.width > 670 or len(hint) > 40:
        a, b = wrap_two_lines(hint)
        paste_center(p, text_img(a, 18, GRAY, 3, 0), CENTER_X, 158)
        paste_center(p, text_img(b, 18, GRAY, 3, 0), CENTER_X, 184)
        icon_y, max_icon = 254, 106
    else:
        paste_center(p, one, CENTER_X, 170)
        icon_y, max_icon = 256, 112
    ic = make_icon(icon)
    if ic.height > max_icon:
        ic = ic.resize((int(ic.width * max_icon / ic.height), max_icon), Image.LANCZOS)
    paste_center(p, ic, CENTER_X, icon_y if icon != "look" else 257)

    paste_center(p, text_img(f"STEP {n + 1} / {len(STEPS)}", 18, YELLOW, 3, 0), 218, 345)
    last = n == len(STEPS) - 1
    nxt = text_img("FINISH" if last else "NEXT", 18, YELLOW, 3, 0)
    tri = canvas(22, 26)
    ImageDraw.Draw(tri).polygon([(2 * SS, 2 * SS), (20 * SS, 13 * SS), (2 * SS, 24 * SS)], fill=(255, 190, 20, 255),
                                outline=(0, 0, 0, 255), width=3 * SS)
    tri = finish(tri)
    paste_center(p, nxt, 662 if not last else 650, 345)
    paste_center(p, tri, 738, 345)
    return p


def main():
    os.makedirs(OUT, exist_ok=True)
    frame = build_frame()
    for n in range(len(STEPS)):
        build_panel(frame, n).save(os.path.join(OUT, f"step_{n + 1:02d}.png"))
    banner = text_img("OBJECTIVE COMPLETE", 40, GREEN, outline=5, bold=1)
    banner.save(os.path.join(OUT, "complete.png"))
    print(f"wrote {len(STEPS)} panels + complete.png to {OUT}")


if __name__ == "__main__":
    main()
