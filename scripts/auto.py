"""What is due? Asked every 15 minutes (cron-job.org; GitHub's own timer as a reserve). UK time:
  7:00 and 9:00      yesterday's results, injuries, prices; 12, 15, 18, 21: prices and injuries
  8:00-13:00         once an hour more while a match of the last three days still has no result
  before a kick-off  one update in the last hour, for the injuries
state/kick.json: kick-offs without a result (written by --kick after build.py); state/done.json: what has run."""
import datetime as dt, glob, json, os, sys
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = lambda f: os.path.join(ROOT, "state", f); J = lambda f, d: json.load(open(P(f))) if os.path.exists(P(f)) else d
SLOTS = (7, 9, 12, 15, 18, 21); H = lambda n: dt.timedelta(hours=n); T = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def due(now, kick, done):
    uk = now.astimezone(ZoneInfo("Europe/London")); day = uk.date().isoformat(); out = []
    s = [x for x in SLOTS if x <= uk.hour]
    if s and f"{day}T{s[-1]:02d}" not in done: out.append(f"{day}T{s[-1]:02d}")
    if 8 <= uk.hour <= 13 and f"{day}T{uk.hour:02d}" not in done and f"{day}T{uk.hour:02d}" not in out and any(H(3) < now - T(k) < H(72) and T(k).astimezone(uk.tzinfo).date() < uk.date() for k in kick): out.append(f"{day}T{uk.hour:02d}")
    return out + [f"kick {k}" for k in kick if H(0) < T(k) - now <= H(1) and f"kick {k}" not in done]


if __name__ == "__main__":
    a = sys.argv[1:] + [""]
    if a[0] == "--kick":
        k = sorted({m[2] for f in ("epl", "liga", "seriea", "bund", "ligue1") for m in json.load(open(os.path.join(ROOT, "data", f + ".json")))["f"] if m[2]}); now = dt.datetime.now(dt.timezone.utc)
        json.dump([x for x in k if H(-96) < T(x) - now < H(24 * 21)], open(P("kick.json"), "w")); sys.exit()
    if a[0] == "--mark": json.dump((J("done.json", []) + [x for x in a[1].split(",") if x])[-120:], open(P("done.json"), "w")); sys.exit()
    d = due(dt.datetime.now(dt.timezone.utc), J("kick.json", []), J("done.json", [])); print("due:", d)
    if os.environ.get("GITHUB_OUTPUT"): open(os.environ["GITHUB_OUTPUT"], "a").write(f"due={','.join(d)}\n")
