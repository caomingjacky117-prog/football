# -*- coding: utf-8 -*-
"""
抓取 FotMob 2025-26 赛季五大联赛中场球员数据。
x = 场均创造机会 (total_att_assist 的 per-90)
y = 场均拦截 (interception 的 per-90)
附带出场分钟与球队名。
"""
import json
import re
import time
import requests

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")

# (联赛名, league id, 2025/26 赛季 id)
LEAGUES = [
    ("Premier League", 47, 27110),
    ("La Liga", 87, 27233),
    ("Serie A", 55, 27044),
    ("Bundesliga", 54, 26891),
    ("Ligue 1", 53, 27212),
]


def get_next_data(url):
    r = requests.get(url, headers={"User-Agent": UA}, timeout=30)
    r.raise_for_status()
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
                  r.text, re.S)
    if not m:
        raise RuntimeError("no __NEXT_DATA__")
    return json.loads(m.group(1))


def get_team_map(lid):
    """从联赛首页解析 team_id -> 队名。"""
    pp = get_next_data(f"https://www.fotmob.com/leagues/{lid}")["props"]["pageProps"]
    tm = {}
    try:
        rows = pp["overview"]["table"][0]["data"]["table"]["all"]
        for row in rows:
            tm[row["id"]] = row.get("shortName") or row.get("name")
    except Exception:
        pass
    return tm


def fetch_stat(lid, sid, stat):
    url = f"https://www.fotmob.com/leagues/{lid}/stats/season/{sid}/players/{stat}"
    data = get_next_data(url)["props"]["pageProps"]["data"]
    out = {}
    for p in data.get("statsData", []):
        pid = p["id"]
        sv = p.get("statValue", {})
        ss = p.get("substatValue", {})
        per90 = total = None
        if sv.get("format") == "fraction":
            per90 = sv["value"]
        elif ss.get("format") == "fraction":
            per90 = ss["value"]
        if sv.get("format") == "number":
            total = sv["value"]
        elif ss.get("format") == "number":
            total = ss["value"]
        out[pid] = {
            "name": p["name"], "pos": p.get("position"),
            "team_id": p.get("teamId"),
            f"{stat}_p90": per90, f"{stat}_tot": total,
        }
    return out


def main():
    records = {}
    for league, lid, sid in LEAGUES:
        team_map = get_team_map(lid)
        inter = fetch_stat(lid, sid, "interception")
        cc = fetch_stat(lid, sid, "total_att_assist")
        mins = fetch_stat(lid, sid, "mins_played")
        time.sleep(1)

        ids = set(inter) | set(cc)
        for pid in ids:
            base = inter.get(pid) or cc.get(pid) or {}
            records[pid] = {
                "id": pid, "name": base["name"], "league": league,
                "team": team_map.get(base.get("team_id"), ""),
                "pos": base["pos"],
                "int_p90": inter.get(pid, {}).get("interception_p90"),
                "cc_p90": cc.get(pid, {}).get("total_att_assist_p90"),
                "int_tot": inter.get(pid, {}).get("interception_tot"),
                "cc_tot": cc.get(pid, {}).get("total_att_assist_tot"),
                "min": mins.get(pid, {}).get("mins_played_tot"),
            }
        print(f"[{league}] merged {len(ids)} players, teams={len(team_map)}")

    import pandas as pd
    df = pd.DataFrame(records.values())

    df = df[(df["pos"] >= 64) & (df["pos"] <= 88)].copy()   # 中场
    df = df[df["min"] >= 1000].copy()                       # 出场时间
    for c in ["int_p90", "cc_p90", "int_tot", "cc_tot", "min"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["cc_p90", "int_p90"]).copy()
    df = df.sort_values("cc_p90", ascending=False)

    print(f"\n中场球员(>=1000min, 双指标) = {len(df)}")
    print(df[["name", "team", "league", "min", "cc_p90", "int_p90"]].head(20).to_string(index=False))

    df.to_csv("midfielders_2025_26.csv", index=False, encoding="utf-8-sig")
    print("\nSaved midfielders_2025_26.csv")


if __name__ == "__main__":
    main()
