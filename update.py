"""Builds bangla.m3u: HD Bangla channels (India + Bangladesh) from the iptv-org database.

One entry per channel, best working stream first. Runs from GitHub Actions.
"""
import json, re, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

API = "https://iptv-org.github.io/api/"
ROOT = Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
MIN_H = CFG["min_height"]
NAMES = json.loads((ROOT / "channels_bn.json").read_text(encoding="utf-8"))
OFFICIAL = json.loads((ROOT / "official.json").read_text(encoding="utf-8"))
GROUPS = {"BD": "🇧🇩 বাংলাদেশ", "IN": "🇮🇳 ভারতীয় বাংলা"}
BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/130 Safari/537.36"


def api(name):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(API + name + ".json", timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print("retry", name, e)
            time.sleep(5 * (attempt + 1))
    sys.exit("source not reachable; keeping the old playlist")


def label_height(q):
    m = re.match(r"(\d+)", q or "")
    return int(m[1]) if m else 0


def host_blocked(url):
    h = urlparse(url).hostname or ""
    if re.fullmatch(r"[\d.]+", h):
        return True
    return any(h == b or h.endswith("." + b) for b in CFG["blocked_hosts"])


def probe(url):
    """Real picture height, or 0 if the stream does not open."""
    cmd = ["ffprobe", "-v", "error", "-user_agent", UA, "-rw_timeout", "15000000",
           "-select_streams", "v", "-show_entries", "stream=height", "-of", "json", url]
    for _ in range(2):
        try:
            out = subprocess.run(cmd, capture_output=True, timeout=45).stdout
            hs = [s.get("height", 0) for s in json.loads(out or b"{}").get("streams", [])]
            if hs and max(hs):
                return max(hs)
        except (subprocess.TimeoutExpired, ValueError):
            pass
    return 0


def main():
    channels = {c["id"]: c for c in api("channels")}
    feeds, streams = api("feeds"), api("streams")
    try:
        logos = {}
        for l in api("logos"):
            logos.setdefault(l["channel"], l["url"])
    except SystemExit:
        logos = {}

    ben = {f["channel"] for f in feeds if "ben" in f.get("languages", [])}
    skip = set(CFG["skip_channels"])
    wanted = {}
    for cid, c in channels.items():
        if c.get("is_nsfw") or c.get("closed") or cid in skip:
            continue
        if c["country"] == "BD":
            wanted[cid] = GROUPS["BD"]
        elif c["country"] == "IN" and (cid in ben or cid in CFG["also_include"]):
            wanted[cid] = GROUPS["IN"]

    cand = [s for s in streams if s.get("channel") in wanted and s["url"].startswith("http")
            and not s.get("user_agent") and not s.get("referrer") and not host_blocked(s["url"])]
    # Streams published on the broadcasters' own websites are always kept.
    trusted = {o["url"]: o["height"] for o in OFFICIAL}
    cand = [s for s in cand if s["url"] not in trusted]
    cand += [{"channel": o["channel"], "url": o["url"], "quality": f'{o["height"]}p'}
             for o in OFFICIAL if o["channel"] in wanted]
    with ThreadPoolExecutor(8) as ex:
        heights = list(ex.map(lambda s: probe(s["url"]), cand))

    keep = set(CFG["checked_from_bangladesh"])
    best, report = {}, []
    for s, h in zip(cand, heights):
        note = "ok"
        if not h and (s["url"] in keep or s["url"] in trusted):  # opens in Bangladesh but not from GitHub's servers
            h, note = label_height(s["quality"]), "kept"
        report.append(f"{s['channel']:28}{h:5} {note:5}{urlparse(s['url']).hostname}")
        print(report[-1])
        if h < MIN_H:
            continue
        rank = (s["url"] in trusted, note == "ok", s["url"].startswith("https"), h)
        if s["channel"] not in best or rank > best[s["channel"]][0]:
            best[s["channel"]] = (rank, h, s["url"])

    if len(best) < CFG["min_channels"]:
        sys.exit(f"only {len(best)} channels found; keeping the old playlist")

    def name(cid):
        if cid in NAMES:
            return NAMES[cid]
        bn = [a for a in channels[cid].get("alt_names", []) if re.search("[\u0980-\u09ff]", a)]
        return bn[0] if bn else channels[cid]["name"]

    # Unicode order of Bangla letters is the alphabetical order: অ আ ই ... ক খ গ ...
    order = sorted(best, key=lambda c: (wanted[c] != GROUPS["BD"], name(c)))
    lines = ["#EXTM3U", "# Updated " + time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())]
    for n, cid in enumerate(order, 1):
        _, h, url = best[cid]
        no = f"{n:02d}".translate(BN_DIGITS)
        lines.append(f'#EXTINF:-1 tvg-id="{cid}" tvg-chno="{n}" tvg-logo="{logos.get(cid, "")}" '
                     f'group-title="{wanted[cid]}",{no}. {name(cid)}')
        lines.append(url)
    (ROOT / "bangla.m3u").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (ROOT / "report.txt").write_text("\n".join(sorted(report)) + "\n", encoding="utf-8")
    print(len(best), "channels written")


if __name__ == "__main__":
    main()
