"""Injuries and suspensions of La Liga, Serie A, Bundesliga and Ligue 1 (the Premier League has them from Fantasy Premier League), read once per run from the public lists of soccernews.com.
python3 scripts/injuries.py            after build.py: writes "inj" into data/{league}.json
python3 scripts/injuries.py folder     the same from saved pages, for tests"""
import datetime as dt, html, json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from odds import ROOT, club, nk
PG = {"liga": "spanish-primera-division", "seriea": "italian-serie-a", "bund": "german-bundesliga", "ligue1": "french-ligue-1"}
txt = lambda s: html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", s))).strip()
cell = lambda s, k: txt((re.search(rf'class="sn-{k}"[^>]*>(.*?)</(?:span|time)>', s, re.S) or ["", ""])[1])


def page(p, folder):
    if folder: return open(os.path.join(folder, p), encoding="utf8").read()
    time.sleep(3); r = urllib.request.Request(f"https://www.soccernews.com/soccer-stats/{p}/injuries-suspensions/", headers={"User-Agent": "soccer-hub/1.0 (+https://github.com/pzacsweeps/soccer-hub)"})
    return urllib.request.urlopen(r, timeout=40).read().decode("utf8", "replace")


def who(n, L):
    """player id by name inside the club"""
    w = nk(n); a = [i for i, z in L if z == w] or [i for i, z in L if w and z and (set(w.split()) <= set(z.split()) or set(z.split()) <= set(w.split()))] or [i for i, z in L if w and z and z.split()[-1] == w.split()[-1] and z[0] == w[0]]
    return a[0] if len(a) == 1 else None


def run(folder=None):
    for k, p in PG.items():
        f = os.path.join(ROOT, "data", k + ".json"); D = json.load(open(f)); P = json.load(open(f.replace(".json", "_p.json"))); T = D["teams"]; N = {}; out = {}; seen = set(); left = set()
        for i, q in P.items(): N.setdefault(q["t"], []).append((i, nk(q["n"])))
        try: s = page(p, folder)
        except Exception as x: print(k, "injuries not read", type(x).__name__, x); continue
        for cls, kind in (("sn-injury-table", "i"), ("sn-suspension-table", "s")):
            t = re.search(rf'<table class="{cls}".*?</table>', s, re.S)
            for r in re.findall(r"<tr data-player=.*?</tr>", t[0] if t else "", re.S):
                g = lambda a: html.unescape((re.search(rf'data-{a}="([^"]*)"', r) or ["", ""])[1]); c = [q for q in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]; j = club(g("club-name"), T); full = {nk(x) for x in (T[j][0], T[j][2])}; a = nk(g("club-name"))
                if not (a in full or any(set(a.split()) & set(x.split()) for x in full)): left.add(g("club-name")); continue
                n = cell(r, "player-name"); t0 = T[j][0]; i = who(n, N.get(t0, [])); st = g("status")
                if (t0, n) in seen: continue
                if kind == "i": why, note, when = cell(c[2], "cell-main"), cell(c[4], "cell-main"), (re.search(r'datetime="(\d{4}-\d\d-\d\d)', c[3]) or ["", ""])[1]; s1 = "Doubtful" if st == "DOUBTFUL" or note == "Back in training" else "Out"
                else: x = [cell(q, "cell-main") or txt(q) for q in c]; why, note, when, s1 = x[1], x[3] if len(x) > 3 else "", "", "Suspended"
                if s1 == "Suspended" and re.search(r"UEFA|Cup|Copa|Coppa|Pokal|Coupe", note): continue        # a ban in another competition
                seen.add((t0, n)); out.setdefault(t0, []).append([i, P[i]["n"] if i else n, s1, why if why and why != "Unknown" else "Not stated", "" if note in ("Doubtful", "") else note, when])
        D["inj"] = out; json.dump(D, open(f, "w"), separators=(",", ":"), ensure_ascii=False)
        print(k, "listed", sum(map(len, out.values())), "clubs", len(out), "no player page", [x[1] for v in out.values() for x in v if not x[0]][:12], "other clubs", left)


if __name__ == "__main__": run(sys.argv[1] if len(sys.argv) > 1 else None)
