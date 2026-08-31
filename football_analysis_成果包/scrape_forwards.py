# -*- coding: utf-8 -*-
"""
抓取 FotMob 2025-26 赛季五大联赛前锋球员数据。
x = 场均预期进球 (expected_goals_per_90 的 per-90)
y = 场均实际进球 (goals_per_90 的 per-90)
附带赛季总进球、出场分钟、球队名。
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
        # fraction -> per-90；number -> 总量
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
        xg = fetch_stat(lid, sid, "expected_goals_per_90")
        goals = fetch_stat(lid, sid, "goals_per_90")
        mins = fetch_stat(lid, sid, "mins_played")
        time.sleep(1)

        ids = set(xg) | set(goals)
        for pid in ids:
            base = xg.get(pid) or goals.get(pid) or {}
            records[pid] = {
                "id": pid, "name": base["name"], "league": league,
                "team": team_map.get(base.get("team_id"), ""),
                "pos": base["pos"],
                "xg_p90": xg.get(pid, {}).get("expected_goals_per_90_p90"),
                "goals_p90": goals.get(pid, {}).get("goals_per_90_p90"),
                "goals_tot": goals.get(pid, {}).get("goals_per_90_tot"),
                "min": mins.get(pid, {}).get("mins_played_tot"),
            }
        print(f"[{league}] merged {len(ids)} players, teams={len(team_map)}")

    import pandas as pd
    df = pd.DataFrame(records.values())

    df = df[(df["pos"] >= 103) & (df["pos"] <= 115)].copy()   # 前锋
    for c in ["xg_p90", "goals_p90", "goals_tot", "min"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["xg_p90", "goals_p90"]).copy()

    print(f"\n前锋球员(双指标齐全) = {len(df)}")
    for th in [600, 900, 1000, 1500]:
        print(f"  出场 >= {th}min: {(df['min'] >= th).sum()}")

    # 出场时间阈值：前锋轮换多，用 >=900min 保证样本量与质量平衡
    df = df[df["min"] >= 900].copy()
    df = df.sort_values("xg_p90", ascending=False)

    print(f"\n前锋(>=900min, 双指标) = {len(df)}")
    print(df[["name", "team", "league", "min", "xg_p90", "goals_p90", "goals_tot"]]
          .head(25).to_string(index=False))

    df.to_csv("forwards_2025_26.csv", index=False, encoding="utf-8-sig")
    print("\nSaved forwards_2025_26.csv")


if __name__ == "__main__":
    main()
