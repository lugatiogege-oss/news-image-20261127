#!/usr/bin/env python3
"""Friday 27 November 2026 — THE PLANET ON ONE SHEET.

A single 1024x1024 front page with 50 verified stories, drawn with Pillow.
Layout, in order: masthead, title, region bars, field line, stat band,
three lead stories, ten small stories, a dotted world map beside two
numbered lists, and a DATE CHECK footer. Deterministic output, <= 1 MiB.

Run:  python3 draw_27.py [--out entry.png]
"""
import json
import math
import os
import sys
from collections import Counter
from PIL import Image, ImageDraw, ImageFont

PAGE = 1024
EDGE = 10
INNER = PAGE - 2 * EDGE

HEX = {
    "bg": "#2E1A1E",      # muted dark maroon (owner: RED not brown, NOT flashy)
    "panel": "#3A2024",
    "paper": "#F5EFE3",   # titles and headlines
    "gilt": "#C9A961",    # headers and sub-headline
    "mist": "#B8AD9C",    # description text
    "hair": "#5A3A3E",    # hairline rules
    "cream": "#EFE7D3",   # illustration panels
    "ink": "#2E1A1E",
    "brick": "#A83A3A",
    "steel": "#3A5E86",
    "teal": "#1F7A6B",
    "ember": "#C25E3C",
    "leaf": "#4A7A3A",
}


def rgb(hexcode):
    return tuple(int(hexcode[i:i + 2], 16) for i in (1, 3, 5))


C = {name: rgb(code) for name, code in HEX.items()}


def lighten(colour, frac=0.6):
    """Blend a region colour toward paper so datelines read on maroon."""
    return tuple(int(c + (245 - c) * frac) for c in colour)

# region key, short label for the bar, colour
REGIONS = [
    ("N. AMERICA", "N. AMERICA", "#A83A3A"),
    ("LATIN AMERICA", "LATIN AMERICA", "#C25E3C"),
    ("EUROPE", "EUROPE", "#3A5E86"),
    ("MIDDLE EAST", "MIDDLE EAST", "#7A2222"),
    ("N. AFRICA", "N. AFRICA", "#8A5A2E"),
    ("SUB-SAHARAN AFRICA", "SUB-SAH. AFRICA", "#7A7A3A"),
    ("SOUTH ASIA", "SOUTH ASIA", "#6B7A3A"),
    ("EAST & SE ASIA", "EAST & SE ASIA", "#1F7A6B"),
    ("OCEANIA", "OCEANIA", "#51707F"),
    ("GLOBAL", "GLOBAL", "#6B6B6B"),
]
REGION_COLOUR = {key: rgb(code) for key, _, code in REGIONS}
REGION_LABEL = {key: label for key, label, _ in REGIONS}

PILL_COLOUR = {"OFFICIAL": "#7A2222", "REPORTED": "#3A5E86", "CLAIM": "#C25E3C"}

FONT_DIR = "/usr/share/fonts/truetype/liberation"


def load_font(filename, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, filename), size)


def serif_b(size):
    return load_font("LiberationSerif-Bold.ttf", size)


def serif_i(size):
    return load_font("LiberationSerif-Italic.ttf", size)


def sans(size):
    return load_font("LiberationSans-Regular.ttf", size)


def sans_b(size):
    return load_font("LiberationSans-Bold.ttf", size)


# Each row: number, region, field, city, headline, description,
# why-it-matters (leads only), kicker, pill, picture kind,
# longitude, latitude, source, claim flag.
ROWS = [
    (1, "OCEANIA", "Elections", "Wellington",
     "NZ hung parliament; newcomer holds the keys",
     "Final count gives Luxon's coalition 65 of 130 seats, one short, after 484,865 special votes; Labour takes 36. Wong's Opportunity Party (7 seats) will decide the government.",
     "A newcomer party now decides who governs.",
     "WELLINGTON · ELECTIONS", "OFFICIAL", "ballot", 174.8, -41.3, "AP / Reuters", False),
    (2, "N. AMERICA", "Security", "Washington",
     "Hackers breach Air Force flagship cloud",
     "Intruders exploited a software flaw to reach the control plane of Cloud One, which holds personnel, pay and logistics data at 200+ Air Force sites. US Cyber Command was called in.",
     "The breach reached the Air Force's core cloud.",
     "WASHINGTON · SECURITY", "REPORTED", "chip", -77.04, 38.9, "Reuters", False),
    (3, "EUROPE", "Politics", "Brussels",
     "EU budget summit ends with no deal",
     "Leaders broke off the 2028–2034 budget summit without agreement; talks resume 17 December. Costa's compromise was about €1.78 trillion over seven years.",
     "Seven years of EU spending waits on December.",
     "BRUSSELS · POLITICS", "REPORTED", "summit", 4.4, 50.8, "Euronews", False),
    (4, "EUROPE", "Economy", "Berlin",
     "Bundestag passes record €556bn 2027 budget",
     "Bundestag passes a €556bn budget, 317–260, with €210.4bn new borrowing and €11.6bn for Ukraine.",
     "", "BERLIN · ECONOMY", "OFFICIAL", "deal", 13.4, 52.5, "Reuters", False),
    (5, "EUROPE", "Security", "London",
     "DWP cyber incident knocks benefits offline",
     "DWP takes services offline after a cyber incident; millions cannot reach Universal Credit, PIP or State Pension.",
     "", "LONDON · SECURITY", "REPORTED", "laptop", -0.1, 51.5, "BBC / Reuters", False),
    (6, "SUB-SAHARAN AFRICA", "Justice", "Mombasa",
     "Cult leader guilty over 123 deaths",
     "Mackenzie guilty over 123 Shakahola deaths; 29 co-accused also convicted. He is already serving 200 years.",
     "", "MOMBASA · JUSTICE", "OFFICIAL", "gavel", 39.7, -4.05, "Reuters / BBC", False),
    (7, "EAST & SE ASIA", "Justice", "New Delhi",
     "India rescues 164 trafficked SE Asians",
     "92 Indonesians and 72 Malaysians freed; 350+ phones, ~170 computers, 174 passports seized.",
     "", "NEW DELHI · JUSTICE", "OFFICIAL", "protest", 77.2, 28.6, "Reuters", False),
    (8, "EUROPE", "Security", "Ludza",
     "NATO jets scramble after drone breaches Latvia",
     "Unidentified drone in Latvia; NATO jets, Latvian interceptor respond. Alert lifted within the hour; no shootdown reported.",
     "", "LUDZA · SECURITY", "REPORTED", "jetscramble", 27.7, 56.5, "Reuters / Army Recognition", False),
    (9, "EUROPE", "War", "Kyiv",
     "Russia launches 155 drones at Ukraine",
     "Defences down or suppress 110 of 155 drones; strikes at 27 locations, nine injured in Kharkiv and Izium.",
     "", "KYIV · WAR", "REPORTED", "airstrike", 30.5, 50.4, "h.ua", False),
    (10, "EUROPE", "Politics", "Brussels",
     "€45bn Ukraine loan stalls as 24 of 27 back it",
     "EU fails to finalise the €45bn Ukraine loan; Hungary, Slovakia and Czechia hold out; Kyiv faces a €70bn gap.",
     "", "BRUSSELS · POLITICS", "REPORTED", "chart", 4.4, 50.8, "Brussels Morning / h.ua", False),
    (11, "OCEANIA", "Economy", "Canberra",
     "Australia passes 20% domestic gas law",
     "LNG exporters must reserve up to 20% of output for home use from 2028; export licensing starts 1 January 2027.",
     "", "CANBERRA · ECONOMY", "OFFICIAL", "refinery", 149.1, -35.3, "Reuters", False),
    (12, "SUB-SAHARAN AFRICA", "Health", "Kampala",
     "Uganda starts first mRNA Ebola trial",
     "Africa's first mRNA Ebola trial aims to enrol 224 volunteers, first to test the shot in children aged 1+.",
     "", "KAMPALA · HEALTH", "OFFICIAL", "virus", 32.6, 0.3, "Reuters", False),
    (13, "EAST & SE ASIA", "Security", "Taipei",
     "30 Chinese warplanes circle Taiwan",
     "30 Chinese aircraft from 09:25, 26 cross the median line; Taipei scrambles jets, ships, missiles.",
     "", "TAIPEI · SECURITY", "REPORTED", "jets", 121.6, 25.0, "Taiwan MND / FTV", False),
    (14, "EUROPE", "Defence", "Stockholm", "Five nations sign $6bn order for 430+ CV90s",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (15, "EUROPE", "Elections", "Madrid", "Spain's leaders hold final rallies before vote",
     "", "", "", "REPORTED", None, None, None, "BBC / AFP", False),
    (16, "EUROPE", "War", "St Petersburg", "Drone attack hits St Petersburg region",
     "", "", "", "REPORTED", None, None, None, "h.ua", False),
    (17, "EUROPE", "War", "Tula", "Ukraine strikes plant tied to Iskander fuel",
     "", "", "", "REPORTED", None, None, None, "h.ua", False),
    (18, "EUROPE", "War", "Nizhyn", "Russian strike on Nizhyn facility kills three, seven hurt",
     "", "", "", "REPORTED", None, None, None, "Ukrinform / Shelter", False),
    (19, "EUROPE", "Economy", "London", "STOXX 600 up 0.9% as stocks extend recovery",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (20, "EUROPE", "Defence", "Bucharest", "Romania orders 66 more Lynx vehicles for €738m",
     "", "", "", "REPORTED", None, None, None, "Rheinmetall / Reuters", False),
    (21, "N. AMERICA", "Economy", "New York", "Verizon in talks on $6bn deal to buy Fidium",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (22, "N. AMERICA", "Justice", "Newmarket", "Crown seeks 25 years for poison seller Law",
     "", "", "", "REPORTED", None, None, None, "AP", False),
    (23, "N. AMERICA", "Sport", "Toronto", "Chisholm Jr. joins Blue Jays on $34.5m deal",
     "", "", "", "REPORTED", None, None, None, "AP", False),
    (24, "N. AMERICA", "Economy", "New York", "Stocks jump to best week in over a year",
     "", "", "", "REPORTED", None, None, None, "AP", False),
    (25, "N. AMERICA", "Economy", "New York", "Black Friday shoppers buy needs, not just gifts",
     "", "", "", "REPORTED", None, None, None, "AP", False),
    (26, "LATIN AMERICA", "Security", "Mexico City", "Mexico complains to US over DEA tip line",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (27, "LATIN AMERICA", "Economy", "Rio de Janeiro", "Brazil jobless rate ties record-low 5.1%",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (28, "MIDDLE EAST", "War", "Gaza City", "Hamas chief's last son survives Gaza strike",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (29, "MIDDLE EAST", "Defence", "Islamabad", "Makkah pact chiefs meet in Islamabad",
     "", "", "", "REPORTED", None, None, None, "AP", False),
    (30, "MIDDLE EAST", "Politics", "Ankara", "Erdoğan ratifies Mecca defence pact",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (31, "N. AFRICA", "Security", "Algiers", "Algeria busts drug ring, 31 arrested",
     "", "", "", "REPORTED", None, None, None, "APS", False),
    (32, "SUB-SAHARAN AFRICA", "Security", "Lubero", "Uganda to pull troops from Lubero",
     "", "", "", "REPORTED", None, None, None, "BBC", False),
    (33, "SUB-SAHARAN AFRICA", "Health", "Geneva", "Gavi set to restore $214m malaria funding",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (34, "SUB-SAHARAN AFRICA", "Elections", "Bujumbura", "Burundi bars main rival from 2027 race",
     "", "", "", "REPORTED", None, None, None, "AFP", False),
    (35, "SUB-SAHARAN AFRICA", "Politics", "Johannesburg", "Mashaba re-elected Joburg mayor",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (36, "SOUTH ASIA", "Disaster", "Karachi", "Karachi collapse toll rises to eight",
     "", "", "", "REPORTED", None, None, None, "AP", False),
    (37, "SOUTH ASIA", "Security", "Pathankot", "BSF shoots dead Pakistani intruder",
     "", "", "", "REPORTED", None, None, None, "PTI", False),
    (38, "SOUTH ASIA", "Politics", "New Delhi", "Modi cabinet clears 50% parliament expansion, women's quota",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (39, "SOUTH ASIA", "Security", "Vadodara", "Gujarat ATS foils JeM airbase plot",
     "", "", "", "REPORTED", None, None, None, "PTI / ANI", False),
    (40, "EAST & SE ASIA", "Trade", "Hanoi", "CPTPP opens accession talks with three states",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (41, "EAST & SE ASIA", "Economy", "Kuala Lumpur", "AirAsia delays staff pay to month-end",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (42, "EAST & SE ASIA", "Politics", "Seoul", "Seoul repatriates six North Koreans by sea",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (43, "EAST & SE ASIA", "Disaster", "Bogor", "All 13 Pongkor miners identified, returned",
     "", "", "", "REPORTED", None, None, None, "detikJabar", False),
    (44, "EAST & SE ASIA", "Disaster", "Bangkok", "Bangkok refinery ordered shut until 8 Jan",
     "", "", "", "REPORTED", None, None, None, "Xinhua", False),
    (45, "OCEANIA", "Justice", "Sydney", "Patterson files final High Court appeal bid",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (46, "OCEANIA", "Environment", "Hobart", "Antarctic sea ice hits record October lows",
     "", "", "", "REPORTED", None, None, None, "AAD", False),
    (47, "OCEANIA", "Politics", "Canberra", "Vanuatu–Australia Nakamal pact in force",
     "", "", "", "REPORTED", None, None, None, "PM of Australia", False),
    (48, "GLOBAL", "Security", "Mediterranean", "Russian flotilla turns back after ship sunk",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (49, "GLOBAL", "Tech", "Washington", "US bars bandwidth provider RETN from networks",
     "", "", "", "REPORTED", None, None, None, "Reuters", False),
    (50, "GLOBAL", "Environment", "Blacksburg", "Sinking African cities put 7m at risk by 2050",
     "", "", "", "REPORTED", None, None, None, "BBC", False),
]

STATS = [
    ("65", "seats — NZ coalition one short"),
    ("164", "trafficked workers rescued in Delhi"),
    ("€556bn", "German 2027 budget passed"),
    ("155", "Russian drones launched at Ukraine"),
    ("5.1%", "Brazil jobless rate, ties record low"),
]

SUBHEAD = ("NZ hung parliament leaves newcomer kingmaker · Hackers breach Air Force cloud · "
           "EU budget summit ends with no deal")

EXCLUDED = ("26 Nov: Thanksgiving storm, Gaza strikes kill 10, Nvidia chip halt, ECB chief pick, "
            "Bangkok blast, Depardieu trial, Norse Atlantic grounding, UK–EU summit deal, Tryzub laser report · "
            "25 Nov: US tariffs, Cairo fire, Miss Universe, Shenzhou · 24 Nov: Huawei, Sinner, "
            "Tidal ban · 22 Nov: Russian corvette sunk in Benghazi")

SOURCES_LINE = ("Sources: Reuters, AP, BBC, Euronews, AFP, APS, PTI/ANI, Xinhua, AAD, h.ua, FTV, "
                "Taiwan MND, detikJabar, Brussels Morning, Army Recognition, Ukrinform, Shelter, "
                "Rheinmetall, PM of Australia.")

# ---------------------------------------------------------------- helpers

def split_lines(draw, text, face, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w pixels."""
    out, current = [], ""
    for word in text.split():
        trial = (current + " " + word).strip()
        if draw.textlength(trial, font=face) <= max_w or not current:
            current = trial
        else:
            out.append(current)
            current = word
    if current:
        out.append(current)
    return out


def shrink_to_fit(draw, text, make_face, max_w, start=12, floor=8):
    """Largest face from make_face (a size -> font factory) fitting max_w."""
    size = start
    while size > floor and draw.textlength(text, font=make_face(size)) > max_w:
        size -= 1
    return make_face(size)


def paint_lines(draw, lines, x, y, face, colour, gap=None):
    step = gap if gap is not None else int(face.size * 1.25)
    for line in lines:
        draw.text((x, y), line, font=face, fill=colour)
        y += step
    return y


def cut_short(draw, text, face, max_w):
    if draw.textlength(text, font=face) <= max_w:
        return text
    while text and draw.textlength(text + "…", font=face) > max_w:
        text = text[:-1]
    return text + "…"


def disc_number(draw, cx, cy, num, radius=8, colour=None, glyph=10):
    colour = colour or C["brick"]
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                 fill=colour, outline=C["paper"], width=1)
    face = sans_b(glyph)
    label = str(num)
    wide = draw.textlength(label, font=face)
    draw.text((cx - wide / 2, cy - glyph / 2 - 1), label, font=face, fill=C["paper"])


def tag(draw, x, y, text, colour, size=9):
    face = sans_b(size)
    wide = int(draw.textlength(text, font=face)) + 10
    tall = size + 7
    draw.rounded_rectangle([x, y, x + wide, y + tall], radius=tall // 2, fill=colour)
    draw.text((x + 5, y + 2), text, font=face, fill=C["paper"])
    return wide


def star_points(cx, cy, outer, inner=0.4):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = outer if i % 2 == 0 else outer * inner
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return pts


# ------------------------------------------------------- flat illustrations
# Every picture is drawn from fractions of its own box (u = width, v = height),
# so the same kind works in a 328-wide lead box and a 194-wide small box.

def picture(draw, kind, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=C["cream"])
    u, v = w / 100.0, h / 100.0
    px = lambda fx: x + fx * u
    py = lambda fy: y + fy * v
    dark = (46, 42, 40)
    mid = (70, 60, 52)
    if kind == "storm":
        # thunderhead, bolt, rain, a leaning power pole
        draw.ellipse([px(4), py(8), px(38), py(38)], fill=(58, 52, 48))
        draw.ellipse([px(26), py(2), px(62), py(34)], fill=dark)
        draw.ellipse([px(52), py(12), px(82), py(40)], fill=(58, 52, 48))
        draw.polygon([(px(36), py(38)), (px(28), py(64)), (px(36), py(64)),
                      (px(30), py(92)), (px(44), py(58)), (px(37), py(58))],
                     fill=(214, 164, 60))
        for i in range(4):
            rx = px(70 + i * 7)
            draw.line([rx, py(50), rx - 3 * u, py(66)], fill=(120, 130, 145), width=2)
        draw.line([px(88), py(30), px(88), py(100)], fill=dark, width=5)
        draw.line([px(78), py(42), px(98), py(42)], fill=dark, width=4)
    elif kind == "gaza":
        # dusk skyline, drifting smoke, a small drone
        draw.rectangle([x, y, x + w, py(48)], fill=(232, 214, 178))
        draw.rectangle([x, py(48), x + w, y + h], fill=(214, 190, 150))
        for bx, bw, bh in [(4, 14, 38), (22, 10, 54), (36, 16, 32), (56, 9, 46),
                           (68, 13, 26), (84, 10, 42), (96, 12, 28)]:
            draw.rectangle([px(bx), py(100 - bh), px(bx + bw), y + h], fill=mid)
        for cx, cy, r in [(48, 28, 7), (55, 16, 9), (62, 8, 6), (68, 2, 4)]:
            draw.ellipse([px(cx - r), py(cy - r), px(cx + r), py(cy + r)],
                         fill=(120, 110, 100))
        draw.line([px(82), py(12), px(96), py(12)], fill=dark, width=2)
        draw.ellipse([px(87), py(8), px(91), py(16)], fill=dark)
    elif kind == "eu":
        # blue disc with a ring of stars, coins, a loan card
        cx, cy, r = px(20), py(50), min(w, h) * 0.36
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(36, 62, 120))
        for i in range(12):
            ang = -math.pi / 2 + i * math.pi / 6
            sx, sy = cx + r * 0.7 * math.cos(ang), cy + r * 0.7 * math.sin(ang)
            draw.polygon(star_points(sx, sy, r * 0.14), fill=(232, 190, 90))
        for ox, oy in [(58, 62), (66, 74), (58, 86)]:
            draw.ellipse([px(ox), py(oy), px(ox + 16), py(oy + 10)],
                         fill=(214, 164, 60), outline=(168, 122, 40), width=1)
        draw.rounded_rectangle([px(76), py(26), px(97), py(78)], radius=6,
                               fill=C["paper"], outline=(150, 130, 100), width=1)
        draw.text((px(79), py(34)), "€45bn", font=sans_b(16), fill=C["brick"])
        draw.text((px(79), py(58)), "LOAN", font=sans_b(8), fill=(90, 80, 70))
    elif kind == "mall":
        # shopping centre, flame, smoke
        draw.rectangle([x, y, x + w, y + h], fill=(200, 205, 212))
        draw.rectangle([px(8), py(24), px(72), y + h], fill=(58, 60, 66))
        for i in range(4):
            draw.rectangle([px(14 + i * 14), py(32), px(22 + i * 14), py(42)],
                           fill=(214, 180, 90))
        draw.polygon([(px(50), py(6)), (px(44), py(30)), (px(56), py(30))],
                     fill=(214, 120, 50))
        for cx, cy, r in [(70, 16, 5), (76, 8, 6), (82, 18, 4)]:
            draw.ellipse([px(cx - r), py(cy - r), px(cx + r), py(cy + r)],
                         fill=(90, 85, 80))
    elif kind == "ballot":
        # paper going into a ballot box
        draw.rectangle([px(30), py(10), px(66), py(42)], fill=C["paper"],
                       outline=(90, 80, 70), width=1)
        draw.line([px(40), py(10), px(56), py(10)], fill=dark, width=3)
        draw.polygon([(px(38), py(4)), (px(46), py(18)), (px(43), py(18)),
                      (px(38), py(10))], fill=C["leaf"])
        draw.rectangle([px(10), py(36), px(90), py(94)], fill=C["steel"])
        draw.rectangle([px(10), py(36), px(90), py(46)], fill=(36, 62, 100))
        draw.line([px(26), py(32), px(74), py(32)], fill=(20, 30, 44), width=3)
    elif kind == "virus":
        # spiked virus ball and a first-aid cross
        cx, cy, r = px(42), py(50), min(w, h) * 0.17
        for i in range(12):
            ang = i * math.pi / 6
            draw.line([cx + r * math.cos(ang), cy + r * math.sin(ang),
                       cx + (r + 8) * math.cos(ang), cy + (r + 8) * math.sin(ang)],
                      fill=(138, 40, 40), width=2)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=C["brick"])
        gx, gy = px(78), py(8)
        draw.ellipse([gx, gy, gx + 18 * u, gy + 34 * v], fill=C["paper"],
                     outline=C["leaf"], width=2)
        draw.rectangle([gx + 8 * u, gy + 7 * v, gx + 10 * u, gy + 27 * v], fill=C["leaf"])
        draw.rectangle([gx + 3 * u, gy + 15 * v, gx + 15 * u, gy + 19 * v], fill=C["leaf"])
    elif kind == "tanker":
        # tanker, wave lines, blast star
        draw.rectangle([x, y, x + w, y + h], fill=(180, 195, 205))
        draw.polygon([(px(6), py(32)), (px(62), py(32)), (px(56), py(46)),
                      (px(10), py(46))], fill=dark)
        draw.rectangle([px(44), py(20), px(56), py(32)], fill=(90, 80, 70))
        for i in range(4):
            draw.line([px(3), py(52 + i * 3), px(97), py(52 + i * 3)],
                      fill=(120, 135, 150), width=1)
        ex, ey = px(76), py(18)
        for i in range(8):
            ang = i * math.pi / 4
            draw.line([ex, ey, ex + 16 * math.cos(ang), ey + 16 * math.sin(ang)],
                      fill=(214, 120, 50), width=3)
        draw.ellipse([ex - 7, ey - 7, ex + 7, ey + 7], fill=(214, 164, 60))
    elif kind == "airstrike":
        # night skyline, blast, smoke curls
        draw.rectangle([x, y, x + w, y + h], fill=(56, 44, 50))
        for bx, bw, bh in [(3, 18, 22), (24, 13, 30), (40, 20, 18), (64, 12, 26),
                           (80, 16, 20)]:
            draw.rectangle([px(bx), py(100 - bh), px(bx + bw), y + h], fill=(28, 24, 26))
        ex, ey = px(76), py(22)
        for i in range(8):
            ang = i * math.pi / 4
            draw.line([ex, ey, ex + 15 * math.cos(ang), ey + 15 * math.sin(ang)],
                      fill=(214, 120, 50), width=3)
        draw.ellipse([ex - 8, ey - 8, ex + 8, ey + 8], fill=(232, 190, 90))
        for cx, cy, r in [(84, 12, 3), (89, 9, 4), (93, 14, 3)]:
            draw.ellipse([px(cx - r), py(cy - r), px(cx + r), py(cy + r)],
                         fill=(130, 118, 110))
    elif kind == "chart":
        # descending bars with a red down arrow
        for bx, bh in [(12, 34), (30, 26), (48, 18), (66, 10)]:
            draw.rectangle([px(bx), py(100 - 8 - bh), px(bx + 14), py(92)], fill=C["steel"])
        draw.line([px(6), py(92), px(94), py(92)], fill=(90, 80, 70), width=2)
        draw.line([px(80), py(6), px(92), py(34)], fill=C["brick"], width=3)
        draw.polygon([(px(92), py(34)), (px(85), py(29)), (px(89), py(21))], fill=C["brick"])
    elif kind == "boat":
        # small crowded boat under a low sun
        draw.rectangle([x, y, x + w, py(30)], fill=(214, 200, 160))
        draw.ellipse([px(72), py(6), px(86), py(34)], fill=(232, 190, 90))
        draw.rectangle([x, py(30), x + w, y + h], fill=(70, 110, 150))
        for i in range(3):
            draw.arc([px(-5 + i * 32), py(40), px(26 + i * 32), py(56)], 0, 180,
                     fill=C["paper"], width=2)
        draw.polygon([(px(20), py(28)), (px(78), py(28)), (px(70), py(42)),
                      (px(28), py(42))], fill=dark)
        for bx in (30, 40, 50, 60, 70):
            draw.ellipse([px(bx), py(18), px(bx + 4), py(26)], fill=dark)
    elif kind == "chip":
        # AI chip beside server racks
        draw.rectangle([px(8), py(8), px(48), py(92)], fill=(28, 52, 40))
        for i in range(4):
            draw.line([px(8), py(16 + i * 10), px(2), py(16 + i * 10)],
                      fill=(214, 164, 60), width=2)
            draw.line([px(48), py(16 + i * 10), px(54), py(16 + i * 10)],
                      fill=(214, 164, 60), width=2)
        draw.rectangle([px(17), py(18), px(39), py(82)], fill=(46, 90, 66))
        draw.text((px(22), py(22)), "AI", font=sans_b(14), fill=C["paper"])
        for i in range(3):
            draw.rectangle([px(60), py(8 + i * 16), px(92), py(20 + i * 16)],
                           fill=(58, 60, 66), outline=(120, 120, 120), width=1)
            draw.ellipse([px(63), py(12 + i * 16), px(66), py(18 + i * 16)],
                         fill=(74, 180, 100))
    elif kind == "satellite":
        # night sky, Earth arc, three satellites
        draw.rectangle([x, y, x + w, y + h], fill=(28, 34, 60))
        for sx, sy in [(10, 10), (30, 22), (76, 8), (90, 26), (56, 14)]:
            draw.ellipse([px(sx), py(sy), px(sx + 1), py(sy + 1)], fill=C["paper"])
        draw.ellipse([px(-16), py(74), px(116), py(160)], fill=(58, 94, 160))
        draw.arc([px(-16), py(74), px(116), py(160)], 180, 360,
                 fill=(120, 160, 210), width=2)
        draw.rectangle([px(-16), py(100), px(116), py(162)], fill=C["bg"])
        for sx, sy in [(18, 16), (60, 8), (80, 30)]:
            draw.rectangle([px(sx - 4), py(sy - 2), px(sx - 1), py(sy + 2)],
                           fill=(200, 200, 200))
            draw.rectangle([px(sx + 1), py(sy - 2), px(sx + 4), py(sy + 2)],
                           fill=(200, 200, 200))
            draw.rectangle([px(sx - 1), py(sy - 2), px(sx + 1), py(sy + 2)],
                           fill=C["paper"])
    elif kind == "music":
        # quaver and a crossed-out AI chip
        draw.text((px(8), py(6)), "♪", font=serif_b(34), fill=dark)
        draw.rectangle([px(56), py(10), px(86), py(44)], fill=(58, 60, 66))
        draw.text((px(63), py(16)), "AI", font=sans_b(16), fill=C["paper"])
        draw.ellipse([px(52), py(4), px(90), py(50)], outline=C["brick"], width=4)
        draw.line([px(54), py(46), px(88), py(8)], fill=C["brick"], width=4)
    elif kind == "deal":
        # folded contract, dollar sign, rising arrow, coins
        draw.rectangle([px(6), py(8), px(50), py(92)], fill=C["paper"],
                       outline=(150, 130, 100), width=1)
        draw.polygon([(px(50), py(8)), (px(50), py(20)), (px(44), py(8))],
                     fill=(200, 185, 150))
        for i in range(3):
            draw.line([px(10), py(18 + i * 9), px(40), py(18 + i * 9)],
                      fill=(150, 140, 120), width=2)
        draw.text((px(11), py(72)), "$", font=sans_b(22), fill=C["brick"])
        draw.line([px(60), py(90), px(86), py(12)], fill=C["leaf"], width=3)
        draw.polygon([(px(86), py(12)), (px(79), py(12)), (px(84), py(26))], fill=C["leaf"])
        draw.ellipse([px(74), py(86), px(82), py(92)], fill=(214, 164, 60),
                     outline=(168, 122, 40), width=1)
        draw.ellipse([px(84), py(86), px(92), py(92)], fill=(214, 164, 60),
                     outline=(168, 122, 40), width=1)
    elif kind == "grounded":
        # airliner under a red no-fly ring
        draw.rectangle([x, y, x + w, y + h], fill=(186, 202, 218))
        for cx, cy, r in [(16, 12, 4), (84, 10, 4), (62, 42, 3)]:
            draw.ellipse([px(cx - r), py(cy - r), px(cx + r), py(cy + r)],
                         fill=(220, 228, 235))
        draw.rounded_rectangle([px(20), py(20), px(78), py(34)], radius=7, fill=C["paper"])
        draw.polygon([(px(78), py(22)), (px(88), py(26)), (px(78), py(32))], fill=C["paper"])
        draw.polygon([(px(24), py(20)), (px(30), py(8)), (px(34), py(20))],
                     fill=(220, 225, 230))
        draw.polygon([(px(46), py(34)), (px(56), py(48)), (px(60), py(34))],
                     fill=(220, 225, 230))
        for wx in (30, 38, 46, 54, 62):
            draw.rectangle([px(wx), py(24), px(wx + 3), py(28)], fill=C["steel"])
        cx, cy, r = px(52), py(28), min(w, h) * 0.24
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=C["brick"], width=4)
        draw.line([cx - r * 0.7, cy + r * 0.7, cx + r * 0.7, cy - r * 0.7],
                  fill=C["brick"], width=4)
    elif kind == "court":
        # courthouse pediment, columns, plinth
        draw.polygon([(px(10), py(10)), (px(48), py(10)), (px(88), py(10)),
                      (px(88), py(20)), (px(10), py(20))], fill=(90, 80, 70))
        draw.polygon([(px(30), py(2)), (px(66), py(2)), (px(48), py(10))],
                     fill=mid)
        for cx in (20, 40, 60, 80):
            draw.rectangle([px(cx - 3), py(22), px(cx + 3), py(44)], fill=(120, 110, 96))
        draw.rectangle([px(10), py(44), px(88), py(50)], fill=(90, 80, 70))
        draw.rectangle([px(36), py(52), px(62), py(56)], fill=dark)
    elif kind == "refinery":
        # cracking towers, flame, smoke
        draw.rectangle([x, y, x + w, y + h], fill=(214, 200, 170))
        for bx, bw, bh in [(8, 13, 40), (26, 10, 48), (42, 15, 34), (62, 11, 44)]:
            draw.rectangle([px(bx), py(100 - bh), px(bx + bw), y + h], fill=(70, 66, 60))
        draw.polygon([(px(74), py(8)), (px(67), py(30)), (px(81), py(30))],
                     fill=(214, 120, 50))
        draw.polygon([(px(74), py(16)), (px(69), py(30)), (px(79), py(30))],
                     fill=(232, 190, 90))
        for cx, cy, r in [(62, 10, 5), (68, 6, 6)]:
            draw.ellipse([px(cx - r), py(cy - r), px(cx + r), py(cy + r)],
                         fill=(90, 85, 80))
    elif kind == "quake":
        # cracked earth, leaning blocks, warning mark
        draw.rectangle([x, y, x + w, y + h], fill=(214, 200, 170))
        for bx, bw, bh in [(7, 17, 44), (28, 14, 58), (46, 20, 36), (70, 13, 50)]:
            draw.rectangle([px(bx), py(100 - bh), px(bx + bw), y + h], fill=(70, 66, 60))
        draw.line([px(5), py(94), px(36), py(78), px(60), py(90), px(92), py(74)],
                  fill=dark, width=3)
        draw.ellipse([px(76), py(8), px(90), py(36)], outline=C["brick"], width=3)
        draw.text((px(81), py(13)), "!", font=sans_b(20), fill=C["brick"])
    elif kind == "flood":
        # rooftops above rising water
        draw.rectangle([x, y, x + w, y + h], fill=(214, 200, 160))
        for hx in (10, 42, 72):
            draw.rectangle([px(hx), py(20), px(hx + 22), py(52)], fill=(120, 100, 80))
            draw.polygon([(px(hx - 2), py(20)), (px(hx + 11), py(6)),
                          (px(hx + 24), py(20))], fill=(90, 70, 60))
        draw.rectangle([x, py(52), x + w, y + h], fill=(70, 110, 150))
        for i in range(3):
            draw.arc([px(-5 + i * 32), py(58), px(26 + i * 32), py(74)], 0, 180,
                     fill=C["paper"], width=2)
    elif kind == "fire":
        # flame over rooftops at dusk
        draw.rectangle([x, y, x + w, y + h], fill=(56, 44, 50))
        for bx, bw, bh in [(5, 22, 26), (31, 18, 34), (53, 24, 22), (81, 15, 30)]:
            draw.rectangle([px(bx), py(100 - bh), px(bx + bw), y + h], fill=(28, 24, 26))
        draw.polygon([(px(46), py(10)), (px(38), py(44)), (px(54), py(44))],
                     fill=(214, 120, 50))
        draw.polygon([(px(46), py(22)), (px(41), py(44)), (px(51), py(44))],
                     fill=(232, 190, 90))
        for cx, cy, r in [(66, 12, 4), (72, 6, 5), (78, 14, 4)]:
            draw.ellipse([px(cx - r), py(cy - r), px(cx + r), py(cy + r)],
                         fill=(130, 118, 110))
    elif kind == "protest":
        # placards above a crowd
        draw.rectangle([x, y, x + w, y + h], fill=(214, 200, 160))
        for px0, ph in [(16, 40), (46, 48), (76, 38)]:
            draw.rectangle([px(px0), py(14), px(px0 + 18), py(14 + ph)], fill=C["paper"],
                           outline=(90, 80, 70), width=1)
            draw.line([px(px0 + 9), py(14 + ph), px(px0 + 9), py(88)], fill=(70, 62, 56),
                      width=3)
        for bx in (12, 25, 38, 51, 64, 77, 88):
            draw.ellipse([px(bx), py(66), px(bx + 7), py(80)], fill=dark)
            draw.rectangle([px(bx - 1), py(80), px(bx + 8), py(100)], fill=C["steel"])
    elif kind == "summit":
        # three flags over a round table
        draw.rectangle([x, y, x + w, y + h], fill=(214, 200, 160))
        for fx, col in [(20, C["steel"]), (46, C["brick"]), (72, C["teal"])]:
            draw.line([px(fx), py(8), px(fx), py(44)], fill=(70, 62, 56), width=3)
            draw.polygon([(px(fx), py(8)), (px(fx + 13), py(14)), (px(fx), py(20))],
                         fill=col)
        draw.ellipse([px(10), py(48), px(90), py(66)], fill=(90, 80, 70))
        draw.rectangle([px(30), py(66), px(70), py(92)], fill=(70, 62, 56))
    elif kind == "rocket":
        # rocket climbing past stars
        draw.rectangle([x, y, x + w, y + h], fill=(28, 34, 60))
        for sx, sy in [(10, 10), (30, 22), (76, 8), (90, 26), (56, 14)]:
            draw.ellipse([px(sx), py(sy), px(sx + 1), py(sy + 1)], fill=C["paper"])
        draw.polygon([(px(48), py(8)), (px(41), py(34)), (px(55), py(34))], fill=C["brick"])
        draw.rectangle([px(41), py(34), px(55), py(66)], fill=C["paper"])
        draw.polygon([(px(41), py(50)), (px(34), py(66)), (px(41), py(66))], fill=C["brick"])
        draw.polygon([(px(55), py(50)), (px(62), py(66)), (px(55), py(66))], fill=C["brick"])
        draw.ellipse([px(45), py(40), px(51), py(50)], fill=C["steel"])
        draw.polygon([(px(44), py(66)), (px(40), py(88)), (px(48), py(88))],
                     fill=(214, 164, 60))
        draw.polygon([(px(52), py(66)), (px(48), py(88)), (px(56), py(88))],
                     fill=(214, 120, 50))
    elif kind == "laptop":
        # laptop showing a warning, with a benefits card beside it
        draw.rectangle([x, y, x + w, y + h], fill=(214, 200, 160))
        draw.rectangle([px(8), py(12), px(60), py(60)], fill=(28, 34, 60))
        draw.rectangle([px(12), py(16), px(56), py(56)], fill=(58, 94, 160))
        draw.polygon([(px(34), py(22)), (px(24), py(46)), (px(44), py(46))],
                     fill=(232, 190, 90))
        draw.rectangle([px(33), py(30), px(35), py(38)], fill=(28, 34, 60))
        draw.ellipse([px(33), py(40), px(35), py(42)], fill=(28, 34, 60))
        draw.polygon([(px(4), py(60)), (px(64), py(60)), (px(70), py(70)),
                      (px(0), py(70))], fill=(70, 66, 60))
        draw.rounded_rectangle([px(64), py(58), px(96), py(90)], radius=4,
                               fill=C["paper"], outline=(150, 130, 100), width=1)
        draw.rectangle([px(64), py(58), px(96), py(66)], fill=C["steel"])
        draw.line([px(68), py(72), px(92), py(72)], fill=(150, 140, 120), width=2)
        draw.line([px(68), py(78), px(86), py(78)], fill=(150, 140, 120), width=2)
        draw.line([px(68), py(84), px(90), py(84)], fill=(150, 140, 120), width=2)
    elif kind == "gavel":
        # judge's gavel striking its sound block
        draw.rectangle([x, y, x + w, y + h], fill=(214, 200, 160))
        draw.rectangle([px(56), py(70), px(94), py(80)], fill=(120, 90, 60))
        draw.ellipse([px(54), py(78), px(96), py(90)], fill=(90, 70, 50))
        draw.line([px(20), py(82), px(58), py(34)], fill=(90, 70, 50), width=6)
        draw.rectangle([px(46), py(16), px(76), py(36)], fill=(70, 52, 36))
        draw.rectangle([px(42), py(12), px(48), py(40)], fill=(90, 70, 50))
        draw.rectangle([px(74), py(12), px(80), py(40)], fill=(90, 70, 50))
        for i in range(3):
            draw.line([px(84 + i * 4), py(18 + i * 6), px(88 + i * 4), py(22 + i * 6)],
                      fill=(120, 110, 96), width=2)
    elif kind == "jets":
        # two warplanes in flight, sky and cloud only, no prohibition sign
        draw.rectangle([x, y, x + w, y + h], fill=(186, 202, 218))
        for cx, cy, r in [(16, 12, 4), (84, 10, 4), (62, 42, 3), (28, 74, 4)]:
            draw.ellipse([px(cx - r), py(cy - r), px(cx + r), py(cy + r)],
                         fill=(220, 228, 235))
        draw.rounded_rectangle([px(12), py(28), px(46), py(38)], radius=5, fill=C["paper"])
        draw.polygon([(px(46), py(28)), (px(56), py(33)), (px(46), py(38))], fill=C["paper"])
        draw.polygon([(px(20), py(28)), (px(26), py(16)), (px(30), py(28))],
                     fill=(220, 225, 230))
        draw.polygon([(px(24), py(38)), (px(30), py(50)), (px(34), py(38))],
                     fill=(220, 225, 230))
        draw.polygon([(px(12), py(28)), (px(6), py(20)), (px(12), py(24))],
                     fill=(220, 225, 230))
        for wx in (20, 27, 34):
            draw.rectangle([px(wx), py(31), px(wx + 3), py(35)], fill=C["steel"])
        draw.rounded_rectangle([px(52), py(60), px(78), py(68)], radius=4, fill=C["paper"])
        draw.polygon([(px(78), py(60)), (px(86), py(64)), (px(78), py(68))], fill=C["paper"])
        draw.polygon([(px(58), py(60)), (px(63), py(51)), (px(66), py(60))],
                     fill=(220, 225, 230))
        draw.polygon([(px(61), py(68)), (px(66), py(77)), (px(69), py(68))],
                     fill=(220, 225, 230))
        for wx in (58, 64, 70):
            draw.rectangle([px(wx), py(62), px(wx + 2), py(66)], fill=C["steel"])
    elif kind == "jetscramble":
        # Latvia outline, red dashed border-crossing line near Ludza,
        # a fighter jet and a small interceptor drone in flight
        draw.rectangle([x, y, x + w, y + h], fill=(186, 202, 218))
        outline = [(14, 30), (30, 18), (52, 14), (74, 20), (90, 28), (86, 46),
                   (78, 62), (60, 74), (38, 78), (20, 66), (10, 48)]
        draw.polygon([(px(a), py(b)) for a, b in outline],
                     fill=(232, 220, 200), outline=(70, 90, 70))
        for i in range(4):
            draw.line([px(70 + i * 5), py(28 + i * 4), px(73 + i * 5), py(31 + i * 4)],
                      fill=C["brick"], width=3)
        draw.rounded_rectangle([px(16), py(30), px(44), py(38)], radius=4, fill=C["paper"])
        draw.polygon([(px(44), py(30)), (px(52), py(34)), (px(44), py(38))], fill=C["paper"])
        draw.polygon([(px(24), py(30)), (px(29), py(20)), (px(33), py(30))],
                     fill=(220, 225, 230))
        draw.polygon([(px(28), py(38)), (px(33), py(48)), (px(37), py(38))],
                     fill=(220, 225, 230))
        draw.rectangle([px(62), py(62), px(74), py(70)], fill=dark)
        for rx, ry in [(58, 58), (78, 58), (58, 72), (78, 72)]:
            draw.line([px(rx - 4), py(ry), px(rx + 4), py(ry)], fill=dark, width=2)
            draw.ellipse([px(rx - 1), py(ry - 1), px(rx + 1), py(ry + 1)], fill=dark)
        draw.line([px(68), py(70), px(68), py(78)], fill=dark, width=2)

# ------------------------------------------------------------------- the map

def dotted_world():
    """Cream dotted world map, 300x150, rasterised here from the Natural
    Earth land polygons shipped beside this file (public domain)."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "land.geojson")) as fh:
        geo = json.load(fh)
    big = Image.new("L", (600, 300), 0)
    pen = ImageDraw.Draw(big)
    for feat in geo["features"]:
        geom = feat["geometry"]
        groups = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for poly in groups:
            for ring in poly:
                pts = [((lon + 180) / 360 * 600, (90 - lat) / 180 * 300)
                       for lon, lat in ring]
                if len(pts) >= 3:
                    pen.polygon(pts, fill=255)
    dots = big.point(lambda v: 255 if v > 110 else 0).resize((300, 150), Image.NEAREST)
    out = Image.new("RGB", (300, 150), C["bg"])
    land = Image.new("RGB", (300, 150), (232, 220, 200))
    out.paste(land, (0, 0), dots)
    return out


# ------------------------------------------------------------------ sections

def masthead(draw, counts, field_counts):
    draw.text((EDGE, 10), "THE PLANET ON ONE SHEET", font=serif_b(15), fill=C["gilt"])
    right = (f"50 STORIES · 10 REGIONS · {len(field_counts)} FIELDS · "
             "ALL FIRST REPORTED FRI 27 NOV 2026")
    draw.text((PAGE - EDGE - draw.textlength(right, font=sans_b(11)), 12),
              right, font=sans_b(11), fill=C["gilt"])
    title = "FRIDAY, 27 NOV 2026"
    draw.text(((PAGE - draw.textlength(title, font=serif_b(50))) / 2, 28),
              title, font=serif_b(50), fill=C["paper"])
    draw.text(((PAGE - draw.textlength(SUBHEAD, font=serif_i(16))) / 2, 84),
              SUBHEAD, font=serif_i(16), fill=C["gilt"])
    draw.line([EDGE, 104, PAGE - EDGE, 104], fill=C["gilt"], width=2)


def region_bars(draw, counts):
    y, seg = 110, INNER / 10
    for i, (key, label, _) in enumerate(REGIONS):
        x0 = EDGE + i * seg
        draw.rectangle([x0, y, x0 + seg - 1, y + 18], fill=REGION_COLOUR[key])
        text = f"{label} {counts[key]}"
        face = shrink_to_fit(draw, text, sans_b, seg - 6)
        draw.text((x0 + (seg - draw.textlength(text, font=face)) / 2, y + 3),
                  text, font=face, fill=C["paper"])


def field_line(draw, field_counts):
    order = sorted(field_counts, key=lambda f: (-field_counts[f], f))
    body = " · ".join(f"{f} {field_counts[f]}" for f in order)
    label = f"{len(field_counts)} FIELDS"
    face = shrink_to_fit(draw, label + "  " + body, sans, INNER)
    x = EDGE
    draw.text((x, 134), label, font=sans_b(face.size), fill=C["gilt"])
    x += draw.textlength(label + "  ", font=sans_b(face.size))
    draw.text((x, 134), body, font=face, fill=C["paper"])


def stat_band(draw):
    y, col = 152, INNER / 5
    for i, (num, label) in enumerate(STATS):
        x0 = EDGE + i * col
        if i:
            draw.line([x0, y + 2, x0, y + 28], fill=C["hair"], width=1)
        face = sans_b(22)
        draw.text((x0 + 4, y + 2), num, font=face, fill=C["paper"])
        nx = x0 + 4 + draw.textlength(num, font=face) + 6
        wrapped = split_lines(draw, label, sans(10), x0 + col - 6 - nx)
        paint_lines(draw, wrapped[:2], nx, y + 3, sans(10), C["mist"], gap=12)


def lead_story(draw, row, x0, y, width):
    (num, region, _field, _city, head, desc, why, kicker, pill,
     kind, _lon, _lat, _src, _claim) = row
    picture(draw, kind, x0, y, width, 108)
    disc_number(draw, x0 + 14, y + 14, num, radius=10,
                colour=REGION_COLOUR[region], glyph=11)
    ky = y + 114
    draw.text((x0, ky), kicker, font=sans_b(11), fill=lighten(REGION_COLOUR[region]))
    tag(draw, x0 + width - 62, ky - 1, pill, rgb(PILL_COLOUR[pill]), size=9)
    paint_lines(draw, split_lines(draw, head, serif_b(22), width)[:2],
                x0, ky + 18, serif_b(22), C["paper"], gap=24)
    paint_lines(draw, split_lines(draw, desc, sans(12), width)[:3],
                x0, ky + 68, sans(12), C["mist"], gap=15)
    wy = ky + 68 + 3 * 15 + 4
    draw.text((x0, wy), "WHY IT MATTERS", font=sans_b(11), fill=C["gilt"])
    wx = x0 + draw.textlength("WHY IT MATTERS  ", font=sans_b(11))
    rest = cut_short(draw, why, sans(10), width - (wx - x0))
    draw.text((wx, wy), rest, font=sans(10), fill=C["paper"])


def small_story(draw, row, x0, y0, width):
    (num, region, _field, _city, head, desc, _why, kicker, _pill,
     kind, _lon, _lat, _src, _claim) = row
    picture(draw, kind, x0, y0, width, 56)
    disc_number(draw, x0 + 11, y0 + 11, num, radius=9,
                colour=REGION_COLOUR[region], glyph=10)
    ky = y0 + 60
    face = shrink_to_fit(draw, kicker, sans_b, width)
    draw.text((x0, ky), kicker, font=face, fill=lighten(REGION_COLOUR[region]))
    paint_lines(draw, split_lines(draw, head, serif_b(15), width)[:2],
                x0, ky + 14, serif_b(15), C["paper"], gap=18)
    paint_lines(draw, split_lines(draw, desc, sans(11), width)[:3],
                x0, ky + 52, sans(11), C["mist"], gap=13)


def bottom(draw, img):
    by = 742
    map_x, also_x, disp_x = EDGE, 322, 674
    draw.text((map_x, by), "WHERE IT HAPPENED", font=sans_b(13), fill=C["paper"])
    draw.text((map_x + 150, by + 2), "dots = story numbers", font=sans(9), fill=C["mist"])
    draw.text((also_x, by), "ALSO ON FRIDAY 27 NOVEMBER", font=sans_b(13), fill=C["paper"])
    draw.text((disp_x, by), "37 MORE VERIFIED DISPATCHES", font=sans_b(13), fill=C["paper"])

    # pins for the 13 pictured stories; nudges keep the London/Brussels
    # cluster and the Kampala/Mombasa pair from sitting on each other
    nudges = {3: (16, -12), 8: (-18, 10), 9: (18, 14), 10: (14, 12), 12: (-14, -12)}
    img.paste(dotted_world(), (map_x, by + 20))
    for row in ROWS[:13]:
        num, region = row[0], row[1]
        lon, lat = row[10], row[11]
        if lon is None:
            continue
        px = map_x + (lon + 180) / 360 * 300
        py = by + 20 + (90 - lat) / 180 * 150
        dx, dy = nudges.get(num, (0, 0))
        if (dx, dy) != (0, 0):
            draw.line([px, py, px + dx, py + dy], fill=C["paper"], width=1)
        disc_number(draw, px + dx, py + dy, num, radius=5,
                    colour=REGION_COLOUR[region], glyph=7)

    legend = [("N. AMERICA", "N. AMERICA"), ("LATIN AM.", "LATIN AMERICA"),
              ("EUROPE", "EUROPE"), ("MID. EAST", "MIDDLE EAST"),
              ("N. AFRICA", "N. AFRICA"), ("SUB-SAH. AF.", "SUB-SAHARAN AFRICA"),
              ("SOUTH ASIA", "SOUTH ASIA"), ("E & SE ASIA", "EAST & SE ASIA"),
              ("OCEANIA", "OCEANIA"), ("GLOBAL", "GLOBAL")]
    lx, ly = map_x, by + 178
    for i, (short, key) in enumerate(legend):
        if i == 5:
            lx, ly = map_x, by + 192
        draw.ellipse([lx, ly + 2, lx + 7, ly + 9], fill=REGION_COLOUR[key])
        draw.text((lx + 10, ly), short, font=sans(8), fill=C["mist"])
        lx += 10 + draw.textlength(short, font=sans(8)) + 8

    def numbered(items, x0, width, y0):
        y = y0
        for row in items:
            num, region, _f, city, head = row[0], row[1], row[2], row[3], row[4]
            claim = row[13]
            disc_number(draw, x0 + 5, y + 5, num, radius=5,
                        colour=REGION_COLOUR[region], glyph=7)
            cx = x0 + 14
            draw.text((cx, y), city, font=sans_b(9), fill=C["paper"])
            cx += draw.textlength(city + "  ", font=sans_b(9))
            room = x0 + width - cx - (26 if claim else 0)
            draw.text((cx, y), cut_short(draw, head, sans(9), room),
                      font=sans(9), fill=C["paper"])
            if claim:
                tag(draw, x0 + width - 24, y, "CLAIM", rgb(PILL_COLOUR["CLAIM"]), size=7)
            y += 10
        return y

    numbered(ROWS[13:32], also_x, 340, by + 20)
    numbered(ROWS[32:50], disp_x, 340, by + 20)


def footer(draw):
    fy = 962
    wide = tag(draw, EDGE, fy, "DATE CHECK", rgb("#7A2222"), size=10)
    text = ("Every story above was first reported on Friday 27 November 2026. "
            "Excluded earlier news: " + EXCLUDED)
    face = sans(10)
    words, first, i = text.split(), "", 0
    while i < len(words) and draw.textlength((first + " " + words[i]).strip(),
                                            font=face) <= 914:
        first = (first + " " + words[i]).strip()
        i += 1
    rest = split_lines(draw, " ".join(words[i:]), face, PAGE - 2 * EDGE)
    lines = [first] + rest
    assert len(lines) <= 3, f"footer lines: {len(lines)}"
    draw.text((EDGE + wide + 8, fy + 1), lines[0], font=face, fill=C["paper"])
    y = fy + 13
    for line in lines[1:3]:
        draw.text((EDGE, y), line, font=face, fill=C["paper"])
        y += 13
    note = "OFFICIAL authority · REPORTED press"
    draw.text((EDGE, 1004), note, font=sans(9), fill=C["mist"])
    sw = draw.textlength(SOURCES_LINE, font=sans(9))
    draw.text((PAGE - EDGE - sw, 1004), SOURCES_LINE, font=sans(9), fill=C["mist"])


# ---------------------------------------------------------------------- main

def build(out_path):
    assert len(ROWS) == 50, f"stories: {len(ROWS)}"
    region_counts = Counter(r[1] for r in ROWS)
    field_counts = Counter(r[2] for r in ROWS)
    assert sum(region_counts.values()) == 50 and len(region_counts) == 10, region_counts
    assert sum(field_counts.values()) == 50, field_counts

    img = Image.new("RGB", (PAGE, PAGE), C["bg"])
    draw = ImageDraw.Draw(img)
    masthead(draw, region_counts, field_counts)
    region_bars(draw, region_counts)
    field_line(draw, field_counts)
    stat_band(draw)

    top_w, gap = 328, 10
    for i, row in enumerate(ROWS[:3]):
        lead_story(draw, row, EDGE + i * (top_w + gap), 184, top_w)

    small_w, small_gap = 194, 8
    for group_no, group in enumerate((ROWS[3:8], ROWS[8:13])):
        y0 = 430 + group_no * 156
        for j, row in enumerate(group):
            small_story(draw, row, EDGE + j * (small_w + small_gap), y0, small_w)

    bottom(draw, img)
    footer(draw)
    img.save(out_path, optimize=True)
    print(f"saved {out_path}  {os.path.getsize(out_path)} bytes  {img.size}")


if __name__ == "__main__":
    target = "entry.png"
    if "--out" in sys.argv:
        target = sys.argv[sys.argv.index("--out") + 1]
    build(target)
