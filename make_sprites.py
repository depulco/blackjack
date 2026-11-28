"""Génère les sprites PNG dans assets/ (à relancer seulement pour les modifier).
Nécessite Pillow ; le jeu, lui, n'a besoin que de pygame."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import pygame

from blackjack import RANKS, SUITS

OUT = Path(__file__).parent / "assets"
W, H, K = 200, 280, 3                    # dessiné en 3x puis réduit (anti-crénelage)
RED, BLACK = (190, 30, 45), (25, 25, 30)
GOLD, CREAM = (212, 165, 55), (252, 250, 244)
# police fournie avec pygame : même rendu sur toutes les machines
FONT = str(Path(pygame.__file__).parent / "freesansbold.ttf")

# positions des symboles sur les cartes de 2 à 10 (en fraction de la carte)
L, C, R = .37, .5, .63
PIPS = {
    2: [(C, .22), (C, .78)],
    3: [(C, .22), (C, .5), (C, .78)],
    4: [(L, .22), (R, .22), (L, .78), (R, .78)],
}
PIPS[5] = PIPS[4] + [(C, .5)]
PIPS[6] = PIPS[4] + [(L, .5), (R, .5)]
PIPS[7] = PIPS[6] + [(C, .36)]
PIPS[8] = PIPS[7] + [(C, .64)]
PIPS[9] = [(x, y) for x in (L, R) for y in (.2, .4, .6, .8)] + [(C, .5)]
PIPS[10] = [(x, y) for x in (L, R) for y in (.2, .4, .6, .8)] + [(C, .3), (C, .7)]


def suit_image(suit, size):
    """Dessine un symbole avec des formes simples."""
    s = size * K
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    color = RED if suit in "HD" else BLACK

    def circle(x, y, r):
        d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=color)

    def poly(*pts):
        d.polygon([(x * s, y * s) for x, y in pts], fill=color)

    if suit == "D":
        poly((.5, .02), (.87, .5), (.5, .98), (.13, .5))
    elif suit == "H":
        circle(.29, .32, .25); circle(.71, .32, .25)
        poly((.065, .43), (.5, .30), (.935, .43), (.5, .96))
    elif suit == "S":
        circle(.29, .56, .22); circle(.71, .56, .22)
        poly((.5, .02), (.915, .48), (.5, .66), (.085, .48))
        poly((.5, .55), (.66, .97), (.34, .97))
    else:                                   # trèfle
        circle(.5, .27, .22); circle(.27, .58, .22); circle(.73, .58, .22)
        circle(.5, .52, .12)
        poly((.5, .5), (.66, .97), (.34, .97))
    return img.resize((size, size), Image.LANCZOS)


def paste(card, img, cx, cy, flip=False):
    if flip:
        img = img.rotate(180)
    card.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))


def blank(fill):
    img = Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle(
        [0, 0, W * K - 1, H * K - 1], 16 * K, fill=fill,
        outline=(110, 110, 115), width=2 * K)
    return img.resize((W, H), Image.LANCZOS)


def text_image(text, size, color):
    font = ImageFont.truetype(FONT, size)
    box = font.getbbox(text)
    img = Image.new("RGBA", (box[2] - box[0] + 4, box[3] - box[1] + 4), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((2 - box[0], 2 - box[1]), text, font=font, fill=color)
    return img


def make_card(rank, suit):
    card = blank(CREAM)
    color = RED if suit in "HD" else BLACK

    corner = Image.new("RGBA", (48, 76), (0, 0, 0, 0))
    paste(corner, text_image(rank, 34 if rank == "10" else 38, color), 24, 20)
    paste(corner, suit_image(suit, 28), 24, 58)
    paste(card, corner, 28, 48)
    paste(card, corner, W - 28, H - 48, flip=True)

    if rank == "A":
        paste(card, suit_image(suit, 100), W / 2, H / 2)
    elif rank in "JQK":
        d = ImageDraw.Draw(card)
        d.rounded_rectangle([48, 48, W - 49, H - 49], 8, fill=(244, 230, 196),
                            outline=GOLD, width=4)
        # couronne
        d.polygon([(66, 118), (62, 76), (82, 98), (100, 68), (118, 98),
                   (138, 76), (134, 118)], fill=GOLD, outline=BLACK)
        for x, y in ((62, 76), (100, 68), (138, 76)):
            d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=RED)
        paste(card, text_image(rank, 66, color), W / 2, 164)
        paste(card, suit_image(suit, 34), W / 2, 210)
    else:
        for x, y in PIPS[int(rank)]:
            paste(card, suit_image(suit, 36), x * W, y * H, flip=y > .5)
    return card


def make_back():
    card = blank(CREAM)
    inner = Image.new("RGBA", (W - 24, H - 24), (125, 22, 40, 255))
    d = ImageDraw.Draw(inner)
    for k in range(-H, W + H, 18):
        d.line([(k, 0), (k + H, H)], fill=GOLD, width=2)
        d.line([(k, H), (k + H, 0)], fill=GOLD, width=2)
    d.rectangle([0, 0, W - 25, H - 25], outline=GOLD, width=5)
    card.alpha_composite(inner, (12, 12))
    return card


def make_chip(value, color):
    s = 80 * K
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([0, 0, s - 1, s - 1], fill=color)
    for start in range(0, 360, 60):
        d.pieslice([0, 0, s - 1, s - 1], start, start + 22, fill=CREAM)
    d.ellipse([s * .15, s * .15, s * .85, s * .85], fill=color, outline=CREAM, width=3 * K)
    img = img.resize((80, 80), Image.LANCZOS)
    paste(img, text_image(str(value), 26, (255, 255, 255)), 40, 40)
    return img


if __name__ == "__main__":
    (OUT / "cards").mkdir(parents=True, exist_ok=True)
    (OUT / "chips").mkdir(exist_ok=True)
    for s in SUITS:
        for r in RANKS:
            make_card(r, s).save(OUT / "cards" / f"{r}{s}.png")
    make_back().save(OUT / "cards" / "back.png")
    for v, c in {1: (110, 115, 125), 5: (180, 35, 45), 25: (30, 120, 70),
                 100: (30, 30, 35)}.items():
        make_chip(v, c).save(OUT / "chips" / f"{v}.png")
