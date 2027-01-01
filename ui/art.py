"""Build the original app icon and local instance markers."""

from pathlib import Path
from random import Random

from PIL import Image, ImageDraw

out = Path(__file__).parent


def rgb(c):
    return tuple(bytes.fromhex(c[1:])) if isinstance(c, str) else c


def mix(a, b, k):
    return tuple(round(v + (w - v) * min(1, max(k, 0))) for v, w in zip(rgb(a), rgb(b)))


def cube(top, left, right, seed):
    block = Image.new("RGBA", (64, 64))
    p = ImageDraw.Draw(block)
    r = Random(seed)
    for row in range(8):
        for col in range(8):
            x = 32 + 4 * (col - row)
            y = 2 + 2 * (col + row)
            color = mix(
                top, "#ffffff" if r.random() < 0.6 else "#70533f", r.random() * 0.28
            )
            p.polygon([(x, y), (x + 4, y + 2), (x, y + 4), (x - 4, y + 2)], fill=color)
    for side in range(2):
        for col in range(8):
            moss = r.randint(1, 3)
            for row in range(7):
                x = col * 4 + side * 32
                y = 18 + row * 4 + (col * 2 if side == 0 else 16 - col * 2)
                c = left if not side else right
                if row < moss:
                    c = mix(top, "#56432b", 0.21 if not side else 0.48)
                color = mix(
                    c, "#fffed6" if r.random() < 0.5 else "#4e3428", r.random() * 0.25
                )
                offset = 2 if not side else -2
                p.polygon(
                    [(x, y), (x + 4, y + offset), (x + 4, y + offset + 4), (x, y + 4)],
                    fill=color,
                )
    return block


for n, palette in enumerate(
    [
        ("#a4bb66", "#b47f4b", "#7d5131"),
        ("#efb15d", "#cc7742", "#995133"),
        ("#eba99b", "#c07c66", "#885344"),
        ("#bbbd8c", "#918459", "#79623e"),
    ]
):
    b = cube(*palette, n + 3)
    b.save(out / f"block{n}.png")

# Cottonap's orange tabby. Keep the silhouette readable at taskbar sizes.
logo = Image.new("RGBA", (512, 512))
draw = ImageDraw.Draw(logo)
ink, ginger, cream, stripe = "#643a27", "#ffba67", "#fff0ce", "#c86732"
for mirror in (False, True):

    def ear(points, fill, side=mirror):
        draw.polygon([(512 - x if side else x, y) for x, y in points], fill)

    ear([(42, 261), (55, 50), (65, 31), (88, 34), (227, 126)], stripe)
    ear([(55, 237), (70, 64), (78, 51), (92, 54), (199, 128)], ginger)
    ear([(85, 193), (90, 89), (100, 85), (180, 147)], "#ec8660")
draw.rounded_rectangle(
    (16, 104, 496, 466), radius=178, fill=ginger, outline=stripe, width=14
)
for x, h in ((191, 183), (256, 211), (321, 183)):
    draw.rounded_rectangle((x - 18, 110, x + 18, h), radius=18, fill=stripe)
draw.ellipse((69, 313, 443, 453), fill=cream)
for x in (153, 359):
    draw.arc((x - 48, 213, x + 48, 303), 17, 163, ink, 18)
    draw.ellipse((x - 26, 316, x + 26, 337), "#f6956f")
for x in (232, 280):
    draw.arc((x - 28, 318, x + 28, 369), 0, 180, ink, 10)
draw.polygon([(231, 318), (281, 318), (256, 345)], ink)
logo = logo.resize((256, 256), Image.Resampling.LANCZOS)
logo.save(out / "cottonap.png")
logo.save(out / "cottonap.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])

# Mianmian's original 64x64 classic skin atlas. Each cuboid has a top, base and four sides.
skin = Image.new("RGBA", (64, 64))
palette = dict(
    zip(
        "ocdwpbtnsgryk",
        (
            "#efa357",
            "#ffbf74",
            "#bc6939",
            "#fff0ce",
            "#f8a099",
            "#4c2d24",
            "#965335",
            "#ffdda4",
            "#617354",
            "#94ac76",
            "#c4d399",
            "#ffcc56",
            "#3d503d",
        ),
        strict=True,
    )
)


def pixels(x, y, rows):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != ".":
                skin.putpixel((x + i, y + j), (*rgb(palette[c]), 255))


def cloth(x, y, w, d, rows):
    pixels(x + d, y, [rows[0] * (w * 2)] * d)
    pixels(x + d + w, y, [rows[-1] * w] * d)
    pixels(x, y + d, [color * (2 * w + 2 * d) for color in rows])


cloth(0, 0, 8, 8, "occocnww")
pixels(
    8,
    8,
    [
        "oocddcoo",
        "cocddcoc",
        "cccooccc",
        "cbccccbc",
        "cbcttcbc",
        "ppwddwpp",
        "owwbbwwo",
        "cwwwwwwc",
    ],
)
pixels(
    0,
    8,
    [
        "oodddooo",
        "ccccccco",
        "ooodddco",
        "doocccco",
        "cccccocc",
        "oooddccc",
        "owwwwwww",
        "wwwwwwww",
    ],
)
pixels(
    16,
    8,
    [
        "ooodddoo",
        "occccccc",
        "ocdddooo",
        "occccood",
        "ccoccccc",
        "cccddooo",
        "wwwwwwwo",
        "wwwwwwww",
    ],
)
pixels(
    24,
    8,
    [
        "oocddcoo",
        "oocddcoo",
        "oooccooo",
        "ddoooood",
        "cooddooc",
        "ooddddoo",
        "cooooooc",
        "cwwwwwwc",
    ],
)
pixels(40, 8, ["dpo..opd", "opp..ppo", ".oo..oo."])
cloth(16, 16, 8, 4, "wwwwggrrgsss")
pixels(
    20,
    20,
    [
        "wgwwwwgw",
        "wgwwwwgw",
        "wsywwysw",
        "wsggggsw",
        "sgyrrygs",
        "sggrrgss",
        "sggrrgss",
        "sgggggss",
        "srrrrrrs",
        "sggggggs",
        "sggssggs",
        "skkkkkks",
    ],
)
pixels(
    32,
    20,
    [
        "wggwwggw",
        "wwggggww",
        "wwsggsww",
        "wsggggsw",
        "sggrrggs",
        "sggyyggs",
        "sggyyggs",
        "sggrrggs",
        "srrrrrrs",
        "sggggggs",
        "sggssggs",
        "skkkkkks",
    ],
)
for x, y in ((40, 16), (32, 48)):
    cloth(x, y, 4, 4, "twwtwttnocco")
    pixels(
        x + 4,
        y + 4,
        [
            "wwww",
            "wwtw",
            "twww",
            "tttt",
            "wwww",
            "tttw",
            "nnnn",
            "occc",
            "dooo",
            "owww",
            "wwww",
            "wttw",
        ],
    )
for x, y in ((0, 16), (16, 48)):
    cloth(x, y, 4, 4, "sgggssskttnb")
    pixels(
        x + 4,
        y + 4,
        [
            "sggs",
            "sggs",
            "sggs",
            "sggs",
            "gssg",
            "grrg",
            "gggs",
            "kkkk",
            "wwww",
            "tnnt",
            "nttn",
            "bbbb",
        ],
    )
skin.save(out / "mianmian.png")
