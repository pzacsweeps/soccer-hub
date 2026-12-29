"""python3 scripts/build.py <open-matchday folder> <football-datasets folder> [Fantasy Premier League bootstrap-static.json(.gz)]
-> data/{league}.json (season: teams, matches, fixtures with prices, injuries), {league}_p.json (players, game by game), {league}_h.json (past meetings)"""
import collections, csv, gzip, datetime as dt, difflib, glob, json, os, re, statistics, sys, unicodedata
OM, FD = sys.argv[1:3]; FPL = sys.argv[3] if len(sys.argv) > 3 else None; OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"); S = "2627"
L = {"epl": ("ENG_1_premier-league", "premier-league"), "liga": ("ESP_1_la-liga", "la-liga"), "bund": ("GER_1_bundesliga", "bundesliga"), "seriea": ("ITA_1_serie-a", "serie-a"), "ligue1": ("FRA_1_ligue-1", "ligue-1")}
rd = lambda p: list(csv.DictReader(open(p, encoding="utf-8-sig", errors="replace"))) if os.path.exists(p) else []
num = lambda x: None if x in ("", None) else (int(float(x)) if float(x) == int(float(x)) else float(x))
nk = lambda s: re.sub(r"[^a-z ]", "", unicodedata.normalize("NFD", s.lower().replace("ß", "ss").replace("ø", "o")).encode("ascii", "ignore").decode())
W = lambda p, x: json.dump(x, open(os.path.join(OUT, p), "w"), separators=(",", ":"), ensure_ascii=False)
ST = "shots target corners yellow red fouls possession offsides saves blocked_shots passes passes_acc crosses crosses_acc xg xgot big_chances box_shots box_touches".split()
PS = "minutes goals assists shots sot fouls_committed fouls_suffered yellow red saves goals_conceded shots_faced own_goals".split()
AL = {"santander": "r racing club", "bayern munich": "fc bayern munchen", "hamburg": "hamburger sv", "inter": "internazionale", "lyon": "olympique lyonnais", "brest": "stade brestois ", "rennes": "stade rennais fc", "le havre": "havre athletic club", "wolfsburg": "vfl wolfsburg", "mgladbach": "borussia monchengladbach", "ein frankfurt": "eintracht frankfurt", "ath bilbao": "athletic club", "ath madrid": "atletico madrid", "sociedad": "real sociedad", "espanol": "espanyol", "betis": "real betis", "paris sg": "paris saintgermain", "st etienne": "saint etienne", "man united": "man utd", "tottenham": "spurs", "nottm forest": "nottm forest", "fc koln": "koln", "leverkusen": "bayer leverkusen", "celta": "celta vigo", "la coruna": "deportivo la coruna", "milan": "ac milan", "vallecano": "rayo vallecano", "marseille": "marseille"}
JUNK = {"fc", "cf", "ac", "sc", "as", "ssc", "vfb", "vfl", "tsg", "sv", "us", "afc", "rc", "ogc", "aj", "calcio", "club", "de", "ud", "cd", "rcd", "sd", "losc", "stade", "olympique", "real", "bayer", "borussia"}


SH = dict(x.split("=") for x in """Athletic Club=Athletic Bilbao|Atlético de Madrid=Atletico Madrid|CA Osasuna=Osasuna|Celta=Celta Vigo|Deportivo Alavés=Alaves|Elche CF=Elche|FC Barcelona=Barcelona|Getafe CF=Getafe|Levante UD=Levante|Málaga CF=Malaga|R. Racing Club=Racing|RC Deportivo=Deportivo|RCD Espanyol de Barcelona=Espanyol|Real Betis=Betis|Sevilla FC=Sevilla|Valencia CF=Valencia|Villarreal CF=Villarreal|1. FC Köln=Köln|1. FC Union Berlin=Union Berlin|1. FSV Mainz 05=Mainz|Bayer 04 Leverkusen=Leverkusen|Borussia Dortmund=Dortmund|Borussia Mönchengladbach=Gladbach|Eintracht Frankfurt=Frankfurt|FC Augsburg=Augsburg|FC Bayern München=Bayern|FC Schalke 04=Schalke|Hamburger SV=Hamburg|RB Leipzig=Leipzig|SC Freiburg=Freiburg|SC Paderborn 07=Paderborn|SV 07 Elversberg=Elversberg|SV Werder Bremen=Bremen|TSG Hoffenheim=Hoffenheim|VfB Stuttgart=Stuttgart|Internazionale=Inter|AJ Auxerre=Auxerre|AS Monaco=Monaco|Angers SCO=Angers|ESTAC Troyes=Troyes|FC Lorient=Lorient|Havre Athletic Club=Le Havre|LOSC Lille=Lille|Le Mans FC=Le Mans|OGC Nice=Nice|Olympique Lyonnais=Lyon|Olympique de Marseille=Marseille|Paris Saint-Germain=PSG|RC Lens=Lens|RC Strasbourg Alsace=Strasbourg|Stade Brestois 29=Brest|Stade Rennais FC=Rennes|Toulouse FC=Toulouse|Nott'm Forest=Nottm Forest""".split("|"))
AB = dict(x.split("=") for x in "Man City=MCI|Man Utd=MUN|Aston Villa=AVL|Crystal Palace=CRY|Nottm Forest=NFO|Spurs=TOT|Real Madrid=RMA|Real Sociedad=RSO|Rayo Vallecano=RAY|Athletic Bilbao=ATH|Atletico Madrid=ATM|Celta Vigo=CEL|Malaga=MGA|Mainz=M05|Gladbach=BMG|Union Berlin=FCU|Hoffenheim=TSG|Le Havre=LEH|Le Mans=LEM|Paris FC=PFC|Monza=MNZ|Milan=MIL|Brentford=BRE|Brighton=BHA|Bremen=SVW|Leeds=LEE|Levante=LEV|Leverkusen=B04|Lecce=LCC|Valencia=VAL|Venezia=VEN".split("|"))


def bridge(names, teams):
    """old spelling -> team of this season (None when the club is not in the league now)"""
    out = {}; tk = {t: nk(t) for t in teams}
    for n in names:
        k = AL.get(nk(n), nk(n)); c = [t for t in teams if tk[t] == k]
        if not c: c = [t for t in teams if set(k.split()) - JUNK and (set(k.split()) - JUNK) == (set(tk[t].split()) - JUNK)]
        if not c: c = [t for t in teams if set(k.split()) - JUNK and (set(k.split()) - JUNK) <= (set(tk[t].split()) - JUNK)]
        if not c: c = [t for t in teams if set(tk[t].split()) - JUNK and (set(tk[t].split()) - JUNK) <= (set(k.split()) - JUNK)]
        out[n] = c[0] if len(c) == 1 else None
    return out


BK = "bet365"                                                          # one bookmaker for every match; it has all markets below
FN = dict(x.split("=") for x in """Bournemouth=AFC Bournemouth|Brighton=Brighton & Hove Albion|Coventry=Coventry City|Hull=Hull City|Ipswich=Ipswich Town|Leeds=Leeds United|Man City=Manchester City|Man Utd=Manchester United|Newcastle=Newcastle United|Nottm Forest=Nottingham Forest|Spurs=Tottenham Hotspur|Alaves=Deportivo Alavés|Athletic Bilbao=Athletic Club|Atletico Madrid=Atlético Madrid|Barcelona=FC Barcelona|Betis=Real Betis|Deportivo=Deportivo La Coruña|Elche=Elche CF|Espanyol=RCD Espanyol|Getafe=Getafe CF|Levante=Levante UD|Malaga=Málaga CF|Osasuna=CA Osasuna|Racing=Racing Santander|Sevilla=Sevilla FC|Valencia=Valencia CF|Villarreal=Villarreal CF|Inter=Inter Milan|Milan=AC Milan|Roma=AS Roma|Augsburg=FC Augsburg|Bayern=Bayern Munich|Bremen=Werder Bremen|Dortmund=Borussia Dortmund|Elversberg=SV Elversberg|Frankfurt=Eintracht Frankfurt|Freiburg=SC Freiburg|Gladbach=Borussia Mönchengladbach|Hamburg=Hamburger SV|Hoffenheim=TSG Hoffenheim|Köln=1. FC Köln|Leipzig=RB Leipzig|Leverkusen=Bayer Leverkusen|Mainz=Mainz 05|Paderborn=SC Paderborn|Schalke=Schalke 04|Stuttgart=VfB Stuttgart|Angers=Angers SCO|Auxerre=AJ Auxerre|Brest=Stade Brestois|Le Mans=Le Mans FC|Lens=RC Lens|Lille=LOSC Lille|Lorient=FC Lorient|Lyon=Olympique Lyonnais|Marseille=Olympique de Marseille|Monaco=AS Monaco|Nice=OGC Nice|PSG=Paris Saint-Germain|Rennes=Stade Rennais|Strasbourg=RC Strasbourg|Toulouse=Toulouse FC|Troyes=ESTAC Troyes""".split("|"))
slug = lambda t: nk(t.replace("ö", "o")).replace(" ", "-")


def utc(d, t):
    """the source writes every kick-off in UTC+1; 01:00 and 00:00 mean the time is not fixed yet"""
    return None if t in ("", "01:00", "00:00") else (dt.datetime.fromisoformat(f"{d}T{t}") - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%MZ")


def prices(D):
    """match id -> {w: result, dc: double chance, dnb, o: totals, b: both score, ah: Asian handicap nearest to even, h1: first half}; every price = [first, now]"""
    O = collections.defaultdict(lambda: collections.defaultdict(dict)); p = f"{D}/odds_markets_{S}.csv"
    if not os.path.exists(p): return {}
    for o in csv.DictReader(open(p)):
        if o["bookmaker"] != BK or not o["odds"]: continue
        O[o["match_id"]][(o["market"], o["scope"], o["line"])][o["selection"]] = [float(o["odds_open"] or o["odds"]), float(o["odds"])]
    out = {}
    for i, M in O.items():
        g = lambda m, ks, l="", sc="full_time": (lambda x: [x[k] for k in ks] if all(k in x for k in ks) else None)(M.get((m, sc, l), {})); z = {}
        z["w"] = g("home_draw_away", ("home", "draw", "away")); z["dc"] = g("double_chance", ("1X", "12", "X2")); z["dnb"] = g("draw_no_bet", ("home", "away")); z["b"] = g("both_teams_to_score", ("yes", "no")); z["h1"] = g("home_draw_away", ("home", "draw", "away"), sc="first_half")
        z["o"] = {l: v for l in ("1.5", "2.5", "3.5") if (v := g("over_under", ("over", "under"), l))}
        A = {float(l): x for (m, sc, l), x in M.items() if m == "asian_handicap" and sc == "full_time"}; H = [(l, [x["home"], A[-l]["away"]]) for l, x in A.items() if (l * 2) % 2 == 1 and "home" in x and "away" in A.get(-l, {})]; b = min(H, key=lambda x: abs(x[1][0][1] - x[1][1][1]), default=None); z["ah"] = b and [b[0], *b[1]]
        out[i] = {k: v for k, v in z.items() if v}
    return out


def injuries(P):
    """Premier League only: the injury notes of Fantasy Premier League"""
    if not FPL or not os.path.exists(FPL): return {}
    d = json.load((gzip.open if FPL.endswith("gz") else open)(FPL)); T = {t["id"]: SF.get(t["name"], t["name"]) for t in d["teams"]}; out = {}
    for e in d["elements"]:
        if e["status"] not in "ids": continue
        t = T[e["team"]]; full = nk(e["first_name"] + " " + e["second_name"]); w = nk(re.sub(r"^.*\.", "", e["web_name"])); c = [(k, q) for k, q in P.items() if q["t"] == t]
        m = [k for k, q in c if nk(q["n"]) == full] or [k for k, q in c if set(nk(q["n"]).split()) <= set(full.split())] or [k for k, q in c if nk(q["n"]).split()[-1:] == w.split()[-1:]]
        n = e["news"].split(" - "); out.setdefault(t, []).append([m[0] if len(m) == 1 else None, P[m[0]]["n"] if len(m) == 1 else (e["web_name"] if e["web_name"].split(".")[-1] in e["first_name"] else e["first_name"] + " " + e["web_name"].split(".")[-1]), "Suspended" if e["status"] == "s" else "Doubtful" if e["status"] == "d" else "Out", n[0], " - ".join(n[1:]), (e.get("news_added") or "")[:10]])
    return out


SF = {"Coventry City": "Coventry", "Hull City": "Hull", "Ipswich Town": "Ipswich", "Nott'm Forest": "Nottm Forest"}
for code, (om, fd) in L.items():
    D = os.path.join(OM, "data", om); R = rd(f"{D}/results_{S}.csv"); FX = rd(f"{D}/fixtures_{S}.csv"); full = sorted({r["home"] for r in R}); can = bridge({r[k] for r in FX + rd(f"{D}/odds_fixtures_{S}.csv") for k in ("home", "away")} - set(full), full); can = {n: t for n, t in can.items() if t}
    for r in FX: r["home"], r["away"] = can.get(r["home"], r["home"]), can.get(r["away"], r["away"])   # one spelling per club
    idx = {}; M = []; sh = lambda t: SH.get(t, t)
    teams = sorted(map(sh, full)); TI = {t: i for i, t in enumerate(teams)}; ti = lambda t: TI[sh(t)]
    for r in sorted(R, key=lambda r: (r["date"], r["time"])):
        idx[(r["date"], r["home"], r["away"])] = len(M)
        M.append([int(r["gw"] or 0), r["date"], utc(r["date"], r["time"]), ti(r["home"]), ti(r["away"]), num(r["ft_home"]), num(r["ft_away"]), num(r["ht_home"]), num(r["ht_away"]), [num(r["home_" + s]) for s in ST], [num(r["away_" + s]) for s in ST], []])
    for g in rd(f"{D}/goals_{S}.csv"):
        i = idx.get((g["date"], g["home"], g["away"]))
        if i is not None: M[i][11].append([num(g["minute"]), num(g["score_home"]), num(g["score_away"]), g["scorer"], g["assist"], "og" if "Own" in g["type"] else "pen" if "Penalty" in g["type"] else ""])
    for m in M:                                                       # the side from the running score; a list that does not add up is left out
        a = b = 0; ok = len(m[11]) == m[5] + m[6]; m[11].sort(key=lambda g: (g[1] or 0) + (g[2] or 0))
        for g in m[11]: g.append("H" if g[1] > a else "A"); ok &= g[1] + g[2] == a + b + 1; a, b = g[1], g[2]
        m[11] = [[g[0], g[6], g[3], g[4], g[5]] for g in m[11]] if ok else None
    O = prices(D); ids = {(o["date"], can.get(o["home"], o["home"]), can.get(o["away"], o["away"])): o["match_id"] for o in rd(f"{D}/odds_fixtures_{S}.csv")}
    F = [[int(f["gw"] or 0), f["date"], utc(f["date"], f["time"]), ti(f["home"]), ti(f["away"]), O.get(ids.get((f["date"], f["home"], f["away"])))] for f in sorted(FX, key=lambda f: (f["date"], f["time"]))]
    up = max((o["update_utc"] for o in rd(f"{D}/odds_fixtures_{S}.csv")), default=None); P = {}
    for r in rd(f"{D}/players_{S}.csv"):
        i = idx.get((r["date"], r["home"], r["away"]))
        if i is None: continue
        q = P.setdefault(r["player_id"], dict(n=r["name"], t=None, pos=collections.Counter(), g=[])); q["t"] = sh(r["home"] if r["side"] == "H" else r["away"]); st = int(r["starter"] in ("1", "True", "true")); mn = num(r["minutes"]) or 0
        po = r["position"]; z = "G" if po == "G" else "D" if po[:2] in ("CD", "LB", "RB", "SW") else "F" if po[:2] in ("CF", "F", "LF", "RF", "RC") else "M" if po and po != "SUB" else None
        if z: q["pos"][z] += 1
        if st or mn: q["g"].append([i, r["side"], st, po if st else "", *[num(r[s]) or 0 for s in PS]])
    gk = {k for k, q in P.items() if not q["pos"] and any(g[4 + PS.index("saves")] for g in q["g"])}
    for k, q in P.items(): q["g"].sort(); q["pos"] = q["pos"].most_common(1)[0][0] if q["pos"] else "G" if k in gk else None
    P = {k: q for k, q in P.items() if any(g[4] for g in q["g"])}
    # past meetings of the clubs now in the league
    H = collections.defaultdict(list); fs = [f for f in glob.glob(f"{FD}/datasets/{fd}/season-*.csv") if "0506" <= f[-8:-4] < S]; A = {f: rd(f) for f in fs}; br = bridge({r["HomeTeam"] for x in A.values() for r in x if r.get("HomeTeam")}, full)
    for x in A.values():
        for r in x:
            h, a = br.get(r.get("HomeTeam")), br.get(r.get("AwayTeam"))
            if h and a and r["FTHG"]: h, a = sh(h), sh(a); H["|".join(sorted((h, a)))].append([r["Date"], TI[h], TI[a], num(r["FTHG"]), num(r["FTAG"]), num(r.get("HTHG")), num(r.get("HTAG")), num(r.get("HC")), num(r.get("AC")), (num(r.get("HY")) or 0) + (num(r.get("HR")) or 0), (num(r.get("AY")) or 0) + (num(r.get("AR")) or 0)])
    for v in H.values(): v.sort(key=lambda z: z[0], reverse=True)
    ab = [AB.get(t, nk(t).replace(" ", "")[:3].upper()) for t in teams]; assert len(set(ab)) == len(ab), sorted(ab)
    J = injuries(P) if code == "epl" else None
    W(f"{code}.json", dict(teams=[[t, a, FN.get(t, t), slug(t)] for t, a in zip(teams, ab)], st=ST, ps=PS, m=M, f=F, odds=up if O else None, inj=J, upd=max((m[1] for m in M), default=None))); W(f"{code}_p.json", P); W(f"{code}_h.json", H)
    print(code, len(teams), "played", len(M), "goals complete", sum(m[11] is not None for m in M), "to play", len(F), "with prices", sum(bool(f[5]) for f in F), "players", len(P), "no position", sum(not q["pos"] for q in P.values()), "| past seasons", len(fs), "no history", [t for t in full if t not in br.values()], "| injuries", J and (sum(map(len, J.values())), sum(x[0] is None for v in J.values() for x in v)))
