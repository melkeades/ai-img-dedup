"""Flat graphics as they come out of a vector program: logos, icons, charts, text, maps, line art, patterns, gradients, screens, emoji."""
import colorsys, math, random
from PIL import Image, ImageDraw, ImageFont
W, H, K = 2000, 1400, 2
KINDS = ("logo", "icons", "chart", "text", "map", "lines", "pattern", "gradient", "screen", "emoji")
UNSEEN = ("screen", "emoji")  # never used for training
WORDS = "vector north acme studio signal harbor delta market report energy cloud garden system future office travel music coffee number quality river simple modern global".split()

def draw(kind, seed):
    r = random.Random(f"{kind}{seed}"); hue = r.random(); col = lambda: tuple(int(255 * c) for c in colorsys.hsv_to_rgb((hue + r.choice((0, .08, .5, .58, .33))) % 1, r.uniform(.45, .95), r.uniform(.35, .95)))
    dark = r.random() < .3; bg = (24, 26, 32) if dark else r.choice([(255, 255, 255), (255, 255, 255), (246, 242, 232), (235, 241, 250)]); ink = (240, 240, 240) if dark else (25, 25, 30)
    im = Image.new("RGB", (W * K, H * K), bg); d = ImageDraw.Draw(im); font = lambda s, b=True: ImageFont.truetype(r.choice(["arialbd.ttf", "georgiab.ttf", "verdanab.ttf"] if b else ["arial.ttf", "georgia.ttf", "verdana.ttf", "consola.ttf"]), int(s * K))
    S = lambda *v: [x * K for x in v]
    def shape(x, y, s, c):
        t = r.randrange(7); box = S(x, y, x + s, y + s); w = max(3, int(s * r.uniform(.05, .16))) * K
        if t == 0: d.ellipse(box, fill=c)
        elif t == 1: d.ellipse(box, outline=c, width=w)
        elif t == 2: d.rounded_rectangle(box, s * K * r.uniform(.05, .35), fill=c)
        elif t == 3: d.regular_polygon((*S(x + s / 2, y + s / 2), s * K / 2), r.choice((3, 5, 6)), r.randrange(60), fill=c)
        elif t == 4: d.arc(box, r.randrange(180), 180 + r.randrange(180), fill=c, width=w)
        elif t == 5: d.pieslice(box, r.randrange(180), 180 + r.randrange(170), fill=c)
        else:
            p = [(x + s / 2 + s / 2 * (1 if i % 2 else .45) * math.cos(i * math.pi / 5), y + s / 2 + s / 2 * (1 if i % 2 else .45) * math.sin(i * math.pi / 5)) for i in range(10)]; d.polygon([S(*q) for q in map(tuple, p)] and [tuple(S(*q)) for q in p], fill=c)
    if kind == "logo":
        for _ in range(r.randint(2, 5)): s = r.uniform(300, 750); shape(r.uniform(100, W - s - 100), r.uniform(80, H - s - 250), s, col())
        d.text(S(r.uniform(150, 700), H - 330), r.choice(WORDS).upper(), font=font(r.uniform(140, 230)), fill=ink)
    elif kind == "icons":
        n = r.choice((4, 5, 6, 8)); s = W / n
        for i in range(n):
            for j in range(int(H / s)): shape(i * s + s * .2, j * s + s * .2, s * .6, col())
    elif kind == "chart":
        n = r.randint(5, 12); s = 1600 / n; pts = []
        for j in range(5): d.line(S(200, 1150 - j * 200, 1850, 1150 - j * 200), fill=(150, 150, 150), width=2 * K)
        for i in range(n): h = r.uniform(80, 850); d.rectangle(S(220 + i * s, 1150 - h, 220 + i * s + s * .65, 1150), fill=col()); d.text(S(220 + i * s, 1170), str(r.randrange(10, 99)), font=font(44, False), fill=ink); pts.append(tuple(S(220 + i * s, 1150 - r.uniform(100, 900))))
        d.line(pts, fill=col(), width=8 * K, joint="curve"); d.text(S(200, 70), " ".join(r.sample(WORDS, 3)).title(), font=font(84), fill=ink)
    elif kind == "text":
        y = 90; d.text(S(120, y), " ".join(r.sample(WORDS, 3)).title(), font=font(100), fill=ink); y += 170; f = font(r.uniform(34, 52), False)
        while y < H - 100: d.text(S(120, y), " ".join(r.choices(WORDS, k=r.randint(5, 9))), font=f, fill=ink); y += 72
    elif kind == "map":
        for _ in range(9): x, y = r.uniform(0, W), r.uniform(0, H); d.polygon([tuple(S(x + r.uniform(200, 480) * math.cos(a / 9 * 6.283), y + r.uniform(200, 480) * math.sin(a / 9 * 6.283))) for a in range(9)], fill=col())
        for _ in range(14): p = [tuple(S(r.uniform(0, W), r.uniform(0, H))) for _ in range(3)]; d.line(p, fill=(255, 255, 255), width=r.randint(6, 22) * K, joint="curve")
        for _ in range(12): d.text(S(r.uniform(50, W - 400), r.uniform(50, H - 80)), r.choice(WORDS).title(), font=font(46), fill=ink)
    elif kind == "lines":
        for _ in range(r.randint(18, 45)):
            a, b, c, e = r.uniform(80, 500), r.uniform(80, 400), r.uniform(1, 5), r.uniform(0, 6); x, y = r.uniform(300, W - 300), r.uniform(200, H - 200)
            d.line([tuple(S(x + a * math.cos(t / 40), y + b * math.sin(c * t / 40 + e))) for t in range(252)], fill=ink if r.random() < .6 else col(), width=r.randint(2, 9) * K, joint="curve")
    elif kind == "pattern":
        s = r.uniform(70, 170); two = col(), col(); t = r.randrange(3)
        for i in range(int(W / s) + 1):
            for j in range(int(H / s) + 1): b = S(i * s, j * s, i * s + s * .8, j * s + s * .8); c = two[(i * 7 + j * 3 + r.randrange(2)) % 2]; d.ellipse(b, fill=c) if t == 0 else d.rectangle(b, fill=c) if t == 1 else d.line(S(i * s, j * s, i * s + s, j * s + (s if r.random() < .5 else -s)), fill=c, width=int(s * .16) * K)
    elif kind == "gradient":
        a, b = col(), col(); g = Image.linear_gradient("L").resize(im.size).rotate(r.choice((0, 180))); im.paste(Image.composite(Image.new("RGB", im.size, a), Image.new("RGB", im.size, b), g)); d = ImageDraw.Draw(im)
        for _ in range(r.randint(4, 9)): s = r.uniform(150, 600); shape(r.uniform(0, W - s), r.uniform(0, H - s), s, col())
    elif kind == "screen":
        d.rectangle(S(0, 0, W, 90), fill=col()); d.rectangle(S(0, 90, 360, H), fill=tuple(int(c * .93) for c in bg)); f = font(34, False)
        for i in range(14): d.text(S(50, 140 + i * 82), r.choice(WORDS).title(), font=f, fill=ink)
        for i in range(3):
            for j in range(3): x, y = 420 + i * 520, 140 + j * 415; d.rounded_rectangle(S(x, y, x + 480, y + 375), 18 * K, outline=(150, 150, 150), width=3 * K); shape(x + 30, y + 30, 130, col()); [d.text(S(x + 30, y + 190 + q * 50), " ".join(r.choices(WORDS, k=2)), font=f, fill=ink) for q in range(3)]
    elif kind == "emoji":
        f = ImageFont.truetype("seguiemj.ttf", 300 * K); e = r.sample("😀🚀🎨🍕🎧🐱🌍⚽🎸🚗🌈🔥💡📷🎁🏠🍎🐶", 12); [d.text(S(90 + i % 4 * 480, 30 + i // 4 * 450), c, font=f, embedded_color=True) for i, c in enumerate(e)]
    return im.resize((W, H), Image.LANCZOS)
