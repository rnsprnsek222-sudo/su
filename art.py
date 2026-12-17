"""직접 그린 도트 그림 (캐릭터, 배경, 영수증). 외부 이미지를 쓰지 않는다."""
import base64
import io
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

import logic

FONT = str(logic.find("fonts", "Galmuri11.ttf"))
INK = (43, 30, 48)

FACE = [(5, 4, 10, 8, "skin"), (6, 6, 6, 6, "ink"), (9, 6, 9, 6, "ink")]
BODY = [(4, 9, 11, 13, "robe"), (3, 9, 3, 12, "robe"), (12, 9, 12, 12, "robe"), (3, 13, 3, 13, "skin"),
        (12, 13, 12, 13, "skin"), (4, 11, 11, 11, "belt"), (5, 14, 6, 15, "ink"), (9, 14, 10, 15, "ink")]
GAT = [(5, 0, 10, 3, "hat"), (2, 3, 13, 3, "hat"), (5, 2, 10, 2, "band")]
SPEC = {
    "eosa": dict(robe=(40, 90, 160), belt=(230, 180, 50), hat=INK, band=(120, 100, 130),
                 extra=GAT + [(13, 8, 14, 9, "gold"), (13, 10, 13, 12, "brown")]),
    "seori": dict(robe=(60, 130, 90), belt=INK, hat=INK, band=(60, 130, 90),
                  extra=[(5, 1, 10, 3, "hat"), (3, 3, 12, 3, "hat"), (13, 9, 14, 13, "paper")]),
    "seonbi": dict(robe=(240, 236, 225), belt=(216, 30, 76), hat=INK, band=(216, 30, 76),
                   extra=GAT + [(13, 10, 15, 12, "gold"), (14, 9, 14, 9, "gold")]),
    "hunjang": dict(robe=(120, 80, 60), belt=INK, hat=INK, band=INK,
                    extra=[(4, 1, 11, 3, "hat"), (6, 0, 9, 0, "hat"), (6, 8, 9, 10, "white"), (13, 5, 13, 13, "brown")]),
    "panseo": dict(robe=(190, 30, 60), belt=(230, 180, 50), hat=INK, band=(230, 180, 50),
                   extra=[(5, 0, 10, 3, "hat"), (1, 2, 4, 2, "hat"), (11, 2, 14, 2, "hat"), (6, 11, 9, 12, "gold")]),
    "jumo": dict(robe=(235, 120, 140), belt=(255, 255, 255), hat=(70, 45, 40), band=(216, 30, 76),
                 extra=[(4, 2, 11, 4, "hat"), (6, 0, 9, 1, "hat"), (4, 4, 4, 7, "hat"), (11, 4, 11, 7, "hat"),
                        (6, 1, 9, 1, "band"), (6, 8, 9, 8, "red"), (5, 11, 10, 13, "white")]),
}
BASE = dict(skin=(250, 205, 165), ink=INK, gold=(240, 185, 40), brown=(140, 90, 50), white=(255, 255, 255),
            paper=(250, 240, 210), red=(200, 40, 50))


def sprite(name, scale=8):
    spec = SPEC[name]
    pal = {**BASE, **{k: v for k, v in spec.items() if k != "extra"}}
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x0, y0, x1, y1, c in FACE + BODY + spec["extra"]:
        d.rectangle([x0, y0, x1, y1], fill=pal[c])
    out = Image.new("RGBA", (18, 18), (0, 0, 0, 0))   # 1픽셀 외곽선
    mask = im.split()[3]
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        out.paste(Image.new("RGBA", (16, 16), INK + (255,)), (dx, dy), mask)
    out.alpha_composite(im, (1, 1))
    return out.resize((18 * scale, 18 * scale), Image.NEAREST)


@lru_cache(maxsize=8)
def scene(theme, hero="eosa"):
    W, H = 240, 72
    rnd = random.Random(7)
    im = Image.new("RGBA", (W, H), {"kr": (158, 208, 214), "jp": (250, 214, 222), "eu": (168, 196, 236)}[theme])
    d = ImageDraw.Draw(im)
    for x, y in [(14, 9), (90, 5), (172, 13), (214, 6)]:            # 구름
        d.rectangle([x, y + 3, x + 24, y + 8], fill=(235, 244, 240))
        d.rectangle([x + 5, y, x + 17, y + 4], fill=(235, 244, 240))
    for cx, h in [(30, 26), (100, 34), (190, 28), (235, 20)]:        # 먼 산
        for i in range(h // 2):
            d.rectangle([cx - i * 3 - 3, 60 - h + i * 2, cx + i * 3 + 3, 61 - h + i * 2], fill=(130, 165, 185))

    def roof(x, y, w, color):
        d.rectangle([x + 4, y, x + w - 4, y + 2], fill=color)
        d.rectangle([x + 1, y + 3, x + w - 1, y + 5], fill=color)
        d.rectangle([x - 2, y + 4, x + 1, y + 5], fill=color)
        d.rectangle([x + w - 1, y + 4, x + w + 2, y + 5], fill=color)

    def tree(x, leaf):
        d.rectangle([x, 46, x + 3, 60], fill=(110, 72, 52))
        for ox, oy, w, h in [(-9, 36, 22, 10), (-5, 31, 14, 6), (-12, 43, 10, 6)]:
            d.rectangle([x + ox, oy, x + ox + w, oy + h], fill=leaf)

    if theme == "kr":
        for x, w in [(150, 48), (204, 30)]:
            d.rectangle([x + 4, 47, x + w - 4, 60], fill=(238, 226, 200))
            for px in range(x + 6, x + w - 6, 10):
                d.rectangle([px, 50, px + 5, 60], fill=(150, 90, 60))
            roof(x, 41, w, (62, 70, 90))
        tree(20, (70, 120, 80))
        tree(226, (70, 120, 80))
    elif theme == "jp":
        for i, w in enumerate([42, 32, 22]):
            d.rectangle([180 - w // 2 + 4, 50 - i * 11, 180 + w // 2 - 4, 60 - i * 11], fill=(238, 226, 200))
            roof(180 - w // 2, 44 - i * 11, w, (150, 50, 60))
        for x in (20, 224):
            tree(x, (240, 150, 175))
        d.rectangle([58, 42, 84, 44], fill=(200, 50, 50))
        for x in (62, 78):
            d.rectangle([x, 42, x + 2, 60], fill=(200, 50, 50))
    else:
        d.rectangle([158, 36, 214, 60], fill=(214, 196, 170))
        for x in (152, 208):
            d.rectangle([x, 26, x + 12, 60], fill=(226, 210, 186))
            for i in range(7):
                d.rectangle([x + i, 25 - i, x + 12 - i, 25 - i], fill=(110, 80, 140))
        for x in range(168, 204, 12):
            d.rectangle([x, 44, x + 5, 52], fill=(90, 70, 100))
        tree(22, (90, 140, 90))
    d.rectangle([0, 60, W, 63], fill=(150, 176, 60))                  # 잔디와 돌길
    d.rectangle([0, 64, W, H], fill=(150, 112, 78))
    for row, y in enumerate((64, 68)):
        for x in range(-6 * row, W, 13):
            d.rectangle([x, y, x + 11, y + 2], fill=(196, 188, 150) if rnd.random() < .7 else (172, 164, 130))
    im.alpha_composite(sprite(hero, 1), (92, 43))
    for x in (114, 123, 132):                                          # 엽전
        d.ellipse([x, 53, x + 6, 59], fill=(240, 185, 40), outline=INK)
        d.point((x + 3, 56), fill=INK)
    return im.resize((W * 5, H * 5), Image.NEAREST)


def data_uri(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def wrap(d, text, font, width):
    lines, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=font) > width:
            lines.append(cur)
            cur = ch.lstrip()
        else:
            cur += ch
    return lines + [cur]


def receipt(name, rank, balance, spent, piggy, trip_days, worst, coach, coach_img, quote, day):
    im = Image.new("RGB", (540, 960), (250, 241, 214))
    d = ImageDraw.Draw(im)
    f = lambda s: ImageFont.truetype(FONT, s)

    def center(y, text, size, color=INK):
        d.text((270, y), text, font=f(size), fill=color, anchor="ma")

    d.rectangle([14, 14, 525, 945], outline=INK, width=6)
    center(48, "엽전 사수대", 44, (200, 30, 70))
    center(110, f"친구 감시 영수증 · {day:%Y.%m.%d}", 22)
    y = 165
    for label, value in [("이름", name), ("현재 등급", rank), ("남은 잔액", f"{balance:,}원"),
                         ("이번 달 지출", f"{spent:,}원"), ("여행 저금통", f"{piggy:,}원({trip_days:.1f}일)")]:
        d.text((46, y), label, font=f(22), fill=INK)
        d.text((494, y), value, font=f(22), fill=INK, anchor="ra")
        y += 46
    d.line([46, y + 4, 494, y + 4], fill=INK, width=3)
    center(y + 24, "가장 아쉬운 지출", 22, (200, 30, 70))
    for i, line in enumerate(wrap(d, worst, f(22), 440)[:2]):
        center(y + 60 + i * 30, line, 22)
    big = sprite(coach_img, 8)
    im.paste(big, (198, 535), big)
    center(690, coach, 22)
    for i, line in enumerate(wrap(d, quote, f(22), 440)[:5]):
        center(725 + i * 30, line, 22)
    d.rectangle([420, 570, 496, 646], outline=(200, 30, 40), width=5)
    d.text((458, 608), "친구\n확인", font=f(22), fill=(200, 30, 40), anchor="mm", align="center")
    center(876, "친구야.. 잘하고 있지?", 24, (200, 30, 70))
    center(915, "엽전 사수대 (예시 서비스)", 11)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()
