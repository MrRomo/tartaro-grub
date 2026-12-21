#!/usr/bin/env python3
"""Builds the "mrromo" GRUB theme for tartaro: the cyber-romo splash as a boot menu.

usage, on a Mac (the rain uses its Hiragino font): make_theme.py OUT_DIR ASSETS_DIR
ASSETS_DIR holds logo-v2.png, logo-v1.png, ubuntu.svg, GeistMono.ttf, Orbitrox-Black.otf.

Secure Boot makes GRUB refuse any font that is not inside its signed image, so every text here is
drawn into the pictures. A menu entry's name is part of its icon (icons/<class>.png). GRUB still
writes its own copy of the title after the icon, so that copy has the color of the entry's box.

GRUB cannot scale a menu nor tell a script its resolution, so the theme holds two full sets of parts,
each drawn for its size. The 1080p set is in the middle of the screen, whatever its size. The 1440p
set lies over it and hides it, but its height on the screen is a constant less 700% of the screen's:
right at 1440, and past the bottom of anything lower. GRUB brings what is past the bottom back as a
strip of 32 pixels, and the status bar covers that strip.
"""
import random
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from svgpathtools import parse_path

OUT, ASSETS = Path(sys.argv[1]), Path(sys.argv[2])
W, H = 2560, 1440
YELLOW, BLUE, CYAN = (255, 238, 0), (0, 168, 255), (0, 212, 255)
HEAD = {YELLOW: (255, 251, 214), BLUE: (220, 244, 255)}
BG = (2, 3, 8)
GOLD_RAMP = [(0, (255, 246, 160)), (0.4, (255, 230, 0)), (1, (255, 160, 0))]
BLUE_RAMP = [(0, (165, 242, 255)), (0.4, (0, 212, 255)), (1, (0, 98, 255))]
KANA = "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc"
GLYPHS = "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ0123456789MR0X524D:=*+<>|"

TIERS = {"1440": 1, "1080": 0.75}      # top one first, with its scale; multiples of 4 stay whole
STRIP = 32                             # what GRUB leaves of a part past the bottom: the status bar

# The panel and what is in it, in pixels of the 2560x1440 background.
PX, PY, PW, PH = 800, 312, 960, 816
MX, MW = PX + 100, PW - 200           # the menu's column
MENU_Y, ITEM_H, ITEM_GAP = 696, 76, 12
BAR_Y, BAR_H, SEGS, SEG_GAP = 1008, 8, 48, 4
CAP_W, CAP_E = 20, 152                 # an entry's left and right ends
BOX, BOX_ON = (3, 9, 22), (28, 27, 8)  # an entry's fill, plain and selected
TITLE_W = 80                           # the least width GRUB keeps for its copy of a title
BAR_BOX = 28                           # the least height GRUB gives a progress bar


def geist(size, weight=400):
    font = ImageFont.truetype(str(ASSETS / "GeistMono.ttf"), size)
    font.set_variation_by_axes([weight])
    return font


def title(size):
    return ImageFont.truetype(str(ASSETS / "Orbitrox-Black.otf"), size)


def ramp(size, stops):
    w, h = size
    col = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if t <= b:
                k = (t - a) / (b - a)
                col.putpixel((0, y), tuple(round(p + (q - p) * k) for p, q in zip(ca, cb)))
                break
    return col.resize((w, h))


def spaced(draw, xy, text, font, fill, gap=0, anchor="l"):
    """Text with letter spacing; anchor l, m or r of its baseline-free middle line."""
    width = sum(font.getlength(c) for c in text) + gap * (len(text) - 1)
    x = xy[0] - {"l": 0, "m": width / 2, "r": width}[anchor]
    for c in text:
        draw.text((x, xy[1]), c, font=font, fill=fill, anchor="lm")
        x += font.getlength(c) + gap
    return width


def rain(seed):
    rnd = random.Random(seed)
    img = Image.new("RGBA", (W, H), BG + (255,))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    lane, line = 28, 24
    kana, mono = ImageFont.truetype(KANA, 18), geist(18, 400)
    for i in range(W // lane + 1):
        y = rnd.uniform(-24 * line, 10 * line)
        while y < H:
            n = rnd.randint(7, 24)
            color = YELLOW if rnd.random() < 0.42 else BLUE
            fade = rnd.choice([0.85, 0.65, 0.45, 0.3])
            for j in range(n):
                last = j == n - 1
                ch = rnd.choice(GLYPHS)
                a = 1 if last else (0.10 + ((j + 1) / n) ** 1.7 * 0.72)
                draw.text((i * lane + lane / 2, y + j * line), ch,
                          font=mono if ch.isascii() else kana, anchor="mm",
                          fill=(HEAD[color] if last else color) + (round(255 * a * fade),))
            y += (n + rnd.uniform(3, 22)) * line
    glow = layer.filter(ImageFilter.GaussianBlur(5))
    glow.putalpha(glow.getchannel("A").point(lambda v: round(v * 0.4)))
    img.alpha_composite(glow)
    img.alpha_composite(layer)
    over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(over)
    draw.rectangle((0, 1010, W, 1130), fill=BLUE + (9,))         # the scan beam
    for y in range(0, H, 4):
        draw.line((0, y, W, y), fill=(0, 0, 0, 80))               # scanlines
    img.alpha_composite(over)
    return img


def cut_box(size, cut, outline, fill, width=2):
    """A box without its top-left and bottom-right corners."""
    s = 4
    w, h = size[0] * s, size[1] * s
    c, m = cut * s, width * s / 2
    pts = [(c + m, m), (w - m, m), (w - m, h - c - m), (w - c - m, h - m), (m, h - m), (m, c + m)]
    img = Image.new("RGBA", (w, h), outline[:3] + (0,))
    draw = ImageDraw.Draw(img)
    draw.polygon(pts, fill=fill)
    draw.line(pts + pts[:2], fill=outline, width=width * s, joint="curve")
    return img.resize(size, Image.LANCZOS)


def add_logo(img, name, width, top, halo=0):
    logo = Image.open(ASSETS / name).convert("RGBA")
    logo = logo.crop(logo.getbbox())
    logo = logo.resize((width, round(width * logo.height / logo.width)), Image.LANCZOS)
    x = (W - width) // 2
    if halo:
        pad = 80
        glow = Image.new("RGBA", (width + 2 * pad, logo.height + 2 * pad), (0, 0, 0, 0))
        glow.alpha_composite(logo, (pad, pad))
        glow = glow.filter(ImageFilter.GaussianBlur(22))
        glow.putalpha(glow.getchannel("A").point(lambda v: round(v * halo)))
        img.alpha_composite(glow, (x - pad, top - pad))
    img.alpha_composite(logo, (x, top))
    return top + logo.height


def segments(k):
    gap = SEG_GAP * k
    seg = (MW * k - gap * (SEGS - 1)) / SEGS
    return [(round(i * (seg + gap)), round(i * (seg + gap) + seg)) for i in range(SEGS)]


def scaled(img, k):
    return img if k == 1 else img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)


def background(main):
    img = rain(7 if main else 11)
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle((PX, PY, PX + PW, PY + PH), 10, fill=BG + (232,),
                                            outline=BLUE + (64,), width=2)
    img.alpha_composite(plate)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    small, left, right = geist(16), PX + 40, PX + PW - 40
    draw.text((left, PY + 32), "TARTARO // NEURAL LINK" if main else "TARTARO // RECOVERY LINK",
              font=small, fill=BLUE + (180,), anchor="lm")
    draw.text((right, PY + 32), "0x3404A1BE", font=small, fill=YELLOW + (190,), anchor="rm")

    # The logo's own frame: a bracket, two tags, and the line under it.
    y = PY + 64
    draw.line([(left + 2, y + 28), (left + 2, y), (left + 30, y)], fill=CYAN + (255,), width=3)
    draw.polygon([(left + 52, y + 20), (left + 56, y + 11), (left + 74, y + 11), (left + 70, y + 20)], fill=YELLOW + (255,))
    spaced(draw, (left + 84, y + 16), "SYS // ONLINE" if main else "SYS // RECOVERY", geist(15, 600), CYAN + (255,), 3)
    spaced(draw, (right - 24, y + 16), "0x524D", geist(15, 600), YELLOW + (255,), 3, "r")
    if main:
        add_logo(img, "logo-v2.png", 640, PY + 98, 0.34)
    else:
        add_logo(img, "logo-v1.png", 640, PY + 106)
    y = PY + 276
    draw.line((left + 60, y, left + 220, y), fill=YELLOW + (255,), width=4)
    for k in range(3):
        draw.line((left + 228 + k * 16, y, left + 238 + k * 16, y), fill=YELLOW + (255,), width=4)
    draw.line((left + 282, y, right - 104, y), fill=BLUE + (220,), width=2)
    draw.line((right - 98, y, right - 62, y), fill=CYAN + (255,), width=4)
    draw.line([(right - 2, y - 14), (right - 2, y + 12), (right - 30, y + 12)], fill=YELLOW + (255,), width=3)

    # The machine's name, yellow over an offset blue copy.
    font, y, gap = title(34), PY + 332, 18
    width = sum(font.getlength(c) for c in "TARTARO") + 6 * gap
    spaced(draw, (W / 2 + 2, y + 2), "TARTARO", font, BLUE + (190,), gap, "m")
    spaced(draw, (W / 2, y), "TARTARO", font, YELLOW + (255,), gap, "m")
    for side in (-1, 1):
        a, b = W / 2 + side * (width / 2 + 32), W / 2 + side * (MW / 2)
        draw.line((a + side * 40, y, b, y), fill=BLUE + (90,), width=1)
        for k in range(3):
            x = a + side * k * 12
            draw.polygon([(x - 3, y + 6), (x + 1, y - 6), (x + 5, y - 6), (x + 1, y + 6)], fill=CYAN + (240 - 75 * k,))

    if main:
        spaced(draw, (MX, BAR_Y - 24), "AUTOBOOT", geist(15, 500), BLUE + (200,), 3)

    keys = [("↑↓", "SELECT"), ("ENTER", "BOOT"), ("E", "EDIT"), ("C", "CONSOLE")] if main else \
           [("↑↓", "SELECT"), ("ENTER", "BOOT"), ("ESC", "BACK")]
    bold, label, y = geist(15, 600), geist(15), PY + PH - 48
    total = sum(bold.getlength(k) + 24 + label.getlength(v) + 34 for k, v in keys) - 34
    x = (W - total) / 2
    for key, what in keys:
        kw = bold.getlength(key)
        draw.rounded_rectangle((x, y - 13, x + kw + 14, y + 13), 4, outline=YELLOW + (120,), width=1)
        draw.text((x + 7, y), key, font=bold, fill=YELLOW + (235,), anchor="lm")
        draw.text((x + kw + 24, y), what, font=label, fill=BLUE + (200,), anchor="lm")
        x += kw + 24 + label.getlength(what) + 34

    # Corners of the screen. Small plates keep the text apart from the rain.
    rnd = random.Random(3)
    draw.rectangle((W - 190, 24, W - 24, 80), fill=BG + (225,))
    draw.text((W - 36, 40), "TARTARO.SYS", font=small, fill=YELLOW + (200,), anchor="rm")
    draw.text((W - 36, 64), "SYS // ONLINE" if main else "SYS // RECOVERY", font=small, fill=BLUE + (170,), anchor="rm")
    draw.rectangle((24, H - 140, 280, H - 56), fill=BG + (225,))
    for k in range(3):
        draw.text((36, H - 122 + k * 24), "".join(rnd.choice("0123456789ABCDEF") for _ in range(24)),
                  font=small, fill=BLUE + (130,), anchor="lm")
    img.alpha_composite(layer)
    for tier, k in TIERS.items():
        face = scaled(img, k).convert("RGB")
        if main:
            draw = ImageDraw.Draw(face, "RGBA")
            for a, b in segments(k):
                draw.rectangle((MX * k + a, BAR_Y * k, MX * k + b - 1, (BAR_Y + BAR_H) * k - 1), fill=BLUE + (46,))
        face.save(OUT / f"{'main' if main else 'advanced'}-{tier}.png", optimize=True)


def svg_mask(size):
    """The Ubuntu circle of friends from its SVG path, as a mask."""
    s, d = 8, re.search(r' d="([^"]+)"', (ASSETS / "ubuntu.svg").read_text()).group(1)
    mask = Image.new("L", (size * s, size * s), 0)
    draw = ImageDraw.Draw(mask)
    for sub in parse_path(d).continuous_subpaths():
        pts = [seg.point(t / 24) for seg in sub for t in range(24)]
        draw.polygon([(p.real * size * s / 24, p.imag * size * s / 24) for p in pts], fill=255)
    return mask.resize((size, size), Image.LANCZOS)


def windows_mask(size):
    mask = Image.new("L", (size * 4, size * 4), 0)
    draw = ImageDraw.Draw(mask)
    a, g = size * 4, round(size * 4 * 0.03)
    for x in (0, 1):
        for y in (0, 1):
            x0, y0 = x * (a // 2 + g), y * (a // 2 + g)
            draw.rounded_rectangle((x0, y0, x0 + a // 2 - g - 1, y0 + a // 2 - g - 1), 8, fill=255)
    return mask.resize((size, size), Image.LANCZOS)


def sliders_mask(size):
    """The advanced options' mark: three slider rails."""
    mask = Image.new("L", (size * 4, size * 4), 0)
    draw, a = ImageDraw.Draw(mask), size * 4
    for k, at in enumerate((0.68, 0.3, 0.55)):
        y = a * (0.2 + 0.3 * k)
        draw.rounded_rectangle((0, y - a * 0.035, a, y + a * 0.035), 8, fill=255)
        draw.rectangle((a * at - a * 0.07, y - a * 0.12, a * at + a * 0.07, y + a * 0.12), fill=255)
    return mask.resize((size, size), Image.LANCZOS)


ICON_W, LOGO_W = 480, 44               # with TITLE_W, an icon still fits between the ends at 1080


def entry(cls, mask, stops, name, note):
    """One entry's face: the system's logo, its name and a small note, as wide as the entry."""
    img = Image.new("RGBA", (ICON_W, ITEM_H), (255, 255, 255, 0))
    size = mask.width
    x, y = 16 + (LOGO_W - size) // 2, (ITEM_H - size) // 2
    shape = Image.new("L", (ICON_W, ITEM_H), 0)
    shape.paste(mask, (x, y))
    glow = Image.new("RGBA", img.size, stops[1][1] + (0,))
    glow.putalpha(shape.filter(ImageFilter.GaussianBlur(8)).point(lambda v: round(v * 0.4)))
    img.alpha_composite(glow)
    face = ramp((size, size), stops).convert("RGBA")
    face.putalpha(mask)
    img.alpha_composite(face, (x, y))
    layer = Image.new("RGBA", img.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(layer)
    x = 16 + LOGO_W + 20
    draw.line((x, 20, x, ITEM_H - 20), fill=stops[1][1] + (100,), width=1)
    draw.text((x + 20, 29), name, font=title(24), fill=(240, 249, 255, 255), anchor="lm")
    spaced(draw, (x + 21, 54), note, geist(14, 500), stops[1][1] + (205,), 1)
    img.alpha_composite(layer)
    img.save(OUT / "icons" / f"{cls}.png")


def entry_box(prefix, selected):
    """An entry's box, cut in three: the ends at their real size, the middle one stretchable."""
    size = (MW, ITEM_H)
    if selected:
        img = cut_box(size, 14, YELLOW + (255,), BOX_ON + (255,), 2)
        draw = ImageDraw.Draw(img)
        draw.rectangle((6, 24, 9, ITEM_H - 16), fill=YELLOW + (255,))
        x, y = MW - 124, ITEM_H / 2
        spaced(draw, (x, y), "ENTER", geist(15, 700), YELLOW + (255,), 3)
        for k in range(3):
            c = x + 70 + k * 12
            draw.line([(c, y - 7), (c + 7, y), (c, y + 7)], fill=YELLOW + (255 - 65 * (2 - k),), width=2, joint="curve")
    else:
        img = cut_box(size, 14, BLUE + (100,), BOX + (255,), 2)
    for tier, k in TIERS.items():
        face, w, e = scaled(img, k), round(CAP_W * k), round((MW - CAP_E) * k)
        for part, a, b in (("w", 0, w), ("c", 400, 408), ("e", e, face.width)):
            face.crop((a, 0, b, face.height)).save(OUT / f"{prefix}{tier}_{part}.png")


def flat(name, size, color):
    Image.new("RGBA", size, color).save(OUT / name)


def frame(prefix, edge, fill, t=2, pad=0):
    """A stretchable box with a border of t pixels and pad pixels of room at its sides."""
    w = t + pad + 8 + pad + t
    img = Image.new("RGBA", (w, 2 * t + 8), edge)
    img.paste(fill, (t, t, w - t, t + 8))
    xs, ys = (0, t + pad, w - t - pad, w), (0, t, t + 8, 2 * t + 8)
    for j, row in enumerate((("nw", "n", "ne"), ("w", "c", "e"), ("sw", "s", "se"))):
        for i, part in enumerate(row):
            img.crop((xs[i], ys[j], xs[i + 1], ys[j + 1])).save(OUT / f"{prefix}_{part}.png")


def bar():
    flat("bar_c.png", (8, BAR_H), (3, 46, 72, 255))
    flat("fill_c.png", (8, BAR_H), YELLOW + (255,))
    for tier, k in TIERS.items():
        h = round(BAR_H * k)
        mask, at = Image.new("RGBA", (round(MW * k), BAR_BOX), BG + (255,)), (BAR_BOX - h) // 2
        draw = ImageDraw.Draw(mask)
        for a, b in segments(k):
            draw.rectangle((a, at, b - 1, at + h - 1), fill=BG + (0,))
        mask.save(OUT / f"gaps{tier}.png")


def hexa(color):
    return "#%02x%02x%02x" % color


def pct(value, whole):
    """GRUB reads whole percents only."""
    return f"{round(value * 100 / whole)}%"


HEADER = """# mrromo: tartaro's boot menu. Built by make_theme.py; edit that, not this.
title-text: ""
desktop-image: "%s"
desktop-image-scale-method: "stretch"
desktop-color: "#020308"
terminal-font: "Unifont Regular 16"
terminal-box: "term_*.png"
terminal-left: "10%%"
terminal-top: "10%%"
terminal-width: "80%%"
terminal-height: "80%%"
terminal-border: "0"
"""


def rows(top, height):
    """The advanced options' menu: plain rows, right for any screen."""
    return f"""
+ boot_menu {{
  left = {pct(MX, W)}
  width = {pct(MW, W)}
  top = {pct(top, H)}
  height = {pct(height, H)}
  item_font = "Unifont Regular 16"
  item_color = "#7fd0ff"
  selected_item_color = "#ffee00"
  item_height = 32
  item_spacing = 6
  item_padding = 0
  icon_width = 0
  icon_height = 0
  item_icon_space = 0
  item_pixmap_style = "row_*.png"
  selected_item_pixmap_style = "rowsel_*.png"
  scrollbar = true
  scrollbar_width = 8
  scrollbar_thumb = "fill_*.png"
  scrollbar_frame = "bar_*.png"
}}
"""


def place(x, y, tier, k):
    """A tier's place for a point of the 2560x1440 design."""
    left = f"  left = 50%{round((x - W / 2) * k):+d}\n"
    if tier == "1440":
        return left + f"  top = -700%{round(y + 7 * H):+d}\n"
    return left + f"  top = 50%{round((y - H / 2) * k):+d}\n"


def backdrop(name, tier, k):
    return f"""
+ image {{
{place(0, 0, tier, k)}  width = {round(W * k)}
  height = {round(H * k)}
  file = "{name}-{tier}.png"
}}
"""


def tier_parts(tier, k):
    bar = place(MX, BAR_Y + BAR_H / 2 - BAR_BOX / 2 / k, tier, k) + f"  width = {round(MW * k)}\n  height = {BAR_BOX}\n"
    return f"""
+ boot_menu {{
{place(MX, MENU_Y, tier, k)}  width = {round(MW * k)}
  height = {round((3 * ITEM_H + 2 * ITEM_GAP) * k) + 4}
  item_font = "Unifont Regular 16"
  item_color = "{hexa(BOX)}"
  selected_item_color = "{hexa(BOX_ON)}"
  item_height = {round(ITEM_H * k)}
  item_spacing = {round(ITEM_GAP * k)}
  item_padding = 0
  icon_width = {round(ICON_W * k)}
  icon_height = {round(ITEM_H * k)}
  item_icon_space = 0
  item_pixmap_style = "item{tier}_*.png"
  selected_item_pixmap_style = "select{tier}_*.png"
  scrollbar = false
}}

+ label {{
  id = "__timeout__"
{place(MX, BAR_Y - 24 - 8 / k, tier, k)}  width = {round(MW * k)}
  align = "right"
  font = "Unifont Regular 16"
  color = "#ffee00"
  text = "T-MINUS %d s"
}}

+ image {{
{bar}  file = "gaps{tier}.png"
}}

+ progress_bar {{
  id = "__timeout__"
{bar}  bar_style = "bar_*.png"
  highlight_style = "fill_*.png"
  text = ""
}}
"""


def status_bar():
    """The bar's pictures, and its parts for a theme: a band and a text at each end."""
    band = Image.new("RGBA", (8, STRIP), (5, 11, 26, 255))
    band.paste((0, 60, 92, 255), (0, 0, 8, 1))
    band.save(OUT / "status.png")
    for side, text, color, anchor in (("left", "MRROMO.SYS", YELLOW, "lm"), ("right", "TARTARO.LOCAL", BLUE, "rm")):
        img = Image.new("RGBA", (240, STRIP), color + (0,))
        ImageDraw.Draw(img).text((20 if side == "left" else 220, STRIP / 2 + 1), text, font=geist(14, 500),
                                 fill=color + (225,), anchor=anchor)
        img.save(OUT / f"status-{side}.png")
    return "".join(f"""
+ image {{
  left = {left}
  top = 100%-{STRIP}
  width = {width}
  height = {STRIP}
  file = "status{name}.png"
}}
""" for name, left, width in (("-left", 0, 240), ("-right", "100%-240", 240), ("", 0, "100%")))


def themes():
    # GRUB paints a theme's last component first: what goes on top comes before.
    status = status_bar()
    (OUT / "theme.txt").write_text(
        HEADER % "main-1440.png" + status
        + "".join(tier_parts(tier, k) + backdrop("main", tier, k) for tier, k in TIERS.items()))
    (OUT / "advanced.txt").write_text(
        HEADER % "advanced-1440.png" + status + rows(MENU_Y - 8, BAR_Y + 20 - MENU_Y)
        + "".join(backdrop("advanced", tier, k) for tier, k in TIERS.items()))


def main():
    (OUT / "icons").mkdir(parents=True, exist_ok=True)
    background(True)
    background(False)
    entry("tartaro-ubuntu", svg_mask(44), GOLD_RAMP, "Ubuntu server 26.04", "SYS.01 // LINUX KERNEL")
    entry("tartaro-windows", windows_mask(38), BLUE_RAMP, "Windows 11", "SYS.02 // WINDOWS BOOT MANAGER")
    entry("tartaro-advanced", sliders_mask(38), BLUE_RAMP, "Advanced options", "SYS.03 // KERNELS + RECOVERY + UEFI")
    entry_box("item", False)
    entry_box("select", True)
    frame("row", BLUE + (90,), BOX + (255,), pad=14)
    frame("rowsel", YELLOW + (255,), BOX_ON + (255,), pad=14)
    frame("term", BLUE + (200,), BG + (244,), 3, pad=12)
    bar()
    themes()


main()
