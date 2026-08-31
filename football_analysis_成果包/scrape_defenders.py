# -*- coding: utf-8 -*-
"""
抓取 FotMob 2025-26 赛季五大联赛后卫球员数据。
x = 场均组织传球 (accurate_pass 的 per-90，FotMob 无 progressive passes，用精准传球近似)
y = 场均解围 (effective_clearance 的 per-90)
附带总解围、出场分钟、球队名。
"""
import json
import re
import time
import requests

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")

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
        pas = fetch_stat(lid, sid, "accurate_pass")
        clr = fetch_stat(lid, sid, "effective_clearance")
        mins = fetch_stat(lid, sid, "mins_played")
        time.sleep(1)

        ids = set(pas) | set(clr)
        for pid in ids:
            base = pas.get(pid) or clr.get(pid) or {}
            records[pid] = {
                "id": pid, "name": base["name"], "league": league,
                "team": team_map.get(base.get("team_id"), ""),
                "pos": base["pos"],
                "pass_p90": pas.get(pid, {}).get("accurate_pass_p90"),
                "clr_p90": clr.get(pid, {}).get("effective_clearance_p90"),
                "clr_tot": clr.get(pid, {}).get("effective_clearance_tot"),
                "min": mins.get(pid, {}).get("mins_played_tot"),
            }
        print(f"[{league}] merged {len(ids)} players, teams={len(team_map)}")

    import pandas as pd
    df = pd.DataFrame(records.values())

    df = df[(df["pos"] >= 32) & (df["pos"] <= 62)].copy()   # 后卫
    for c in ["pass_p90", "clr_p90", "clr_tot", "min"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["pass_p90", "clr_p90"]).copy()

    print(f"\n后卫球员(双指标齐全) = {len(df)}")
    for th in [900, 1000, 1500]:
        print(f"  出场 >= {th}min: {(df['min'] >= th).sum()}")

    # 后卫通常首发稳定，用 >=1000min
    df = df[df["min"] >= 1000].copy()
    df = df.sort_values("pass_p90", ascending=False)

    print(f"\n后卫(>=1000min, 双指标) = {len(df)}")
    print(df[["name", "team", "league", "min", "pass_p90", "clr_p90", "clr_tot"]]
          .head(25).to_string(index=False))

    df.to_csv("defenders_2025_26.csv", index=False, encoding="utf-8-sig")
    print("\nSaved defenders_2025_26.csv")


if __name__ == "__main__":
    main()
