"""python3 scripts/crests.py <football-logos folder> -> assets/crests/*.png, one per club of data/*.json (run once a season)"""
import json, os, re, sys, unicodedata
from PIL import Image, ImageFilter
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"; R = sys.argv[1] + "/logos/"
LG = {"epl": "England - Premier League", "liga": "Spain - LaLiga", "seriea": "Italy - Serie A", "bund": "Germany - Bundesliga", "ligue1": "France - Ligue 1"}
nk = lambda s: re.sub("[^a-z ]", "", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())
X = {"Man City": "Manchester City", "Man Utd": "Manchester United", "Nottm Forest": "Nottingham Forest", "Spurs": "Tottenham Hotspur", "Alaves": "Deportivo Alaves", "Deportivo": "Deportivo A Coruna", "Betis": "Real Betis", "Milan": "AC Milan", "Inter": "Inter Milan", "PSG": "Paris SaintGermain", "Bayern": "Bayern Munich", "Köln": "FC Koln", "Union Berlin": "FC Union Berlin", "Rennes": "Stade Rennais FC", "Gladbach": "Borussia Monchengladbach", "Celta Vigo": "Celta de Vigo", "Brest": "Stade Brestois", "Hamburg": "Hamburger SV", "Barcelona": "FC Barcelona"}


def rim(im):
    """a white rim for crests that are too dark for the dark page"""
    px = [p for p in im.getdata() if p[3] > 128]; dark = sum(.3 * r + .59 * g + .11 * b < 62 for r, g, b, a in px) / len(px)
    if dark < .72: return im
    out = Image.new("RGBA", (im.width + 8, im.height + 8)); out.paste(im, (4, 4)); a = out.split()[3].filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(.7)); w = Image.new("RGBA", out.size, (240, 243, 246, 255)); w.putalpha(a); w.alpha_composite(out); print("rim"); return w


os.makedirs(D + "assets/crests", exist_ok=True); n = 0
for k, l in LG.items():
    fs = os.listdir(R + l); used = set()
    for t, ab, full, sl in json.load(open(D + f"data/{k}.json"))["teams"]:
        w = nk(X.get(t, t)); c = [f for f in fs if nk(f[:-4]).strip() == w.strip()] or [f for f in fs if set(w.split()) <= set(nk(f[:-4]).split())]
        if len(c) != 1: print("no crest", k, t, c); continue
        used.add(c[0]); im = Image.open(R + l + "/" + c[0]).convert("RGBA"); im = im.crop(im.getbbox()); im.thumbnail((112, 112), Image.LANCZOS); im = rim(im); im.quantize(200, method=Image.Quantize.FASTOCTREE).save(D + f"assets/crests/{sl}.png", optimize=True); n += 1
    if set(fs) - used: print("not used", set(fs) - used)
print(n, "crests")
