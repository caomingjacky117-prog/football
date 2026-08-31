# -*- coding: utf-8 -*-
"""
抓取 FBref 2025-26 赛季五大联赛中场球员数据：
- 场均创造机会 (Key Passes / 90)
- 场均拦截 (Interceptions / 90)
"""
import time
import requests
import pandas as pd
from io import StringIO

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                   "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"),
    "Accept-Language": "en-US,en;q=0.9",
}

# (联赛名, FBref comp id)
LEAGUES = [
    ("Premier League", 9),
    ("La Liga", 12),
    ("Serie A", 11),
    ("Bundesliga", 20),
    ("Ligue 1", 13),
]


def get_tables(url):
    r = requests.get(url, headers=HEADERS, timeout=30)
    r.raise_for_status()
    html = r.text.replace("<!--", "").replace("-->", "")
    return pd.read_html(StringIO(html))


def find_df(dfs, key):
    """在多个 DataFrame 中，找到包含指定列关键字（二级表头）的那个。"""
    for df in dfs:
        cols = [str(c) for c in df.columns]
        flat = " ".join(cols)
        if key in flat:
            return df
    return None


def normalize(df, stat_key):
    """提取 Player / Pos / Min / 某指标（总量与每90）。返回扁平 DataFrame。"""
    # 展平多级列名
    df = df.copy()
    df.columns = ["_".join([str(x) for x in c]).strip("_") for c in df.columns]

    player_col = None
    pos_col = None
    min_col = None
    total_col = None
    per90_col = None

    for c in df.columns:
        if c.startswith("Player"):
            player_col = c
        elif c.startswith("Pos"):
            pos_col = c
        elif c.startswith("Min"):
            min_col = c
        elif c == stat_key or c.endswith("_" + stat_key):
            # 优先精确匹配总量列
            if total_col is None:
                total_col = c
        elif "Per 90 Minutes_" + stat_key == c or c.endswith("Per 90 Minutes_" + stat_key):
            per90_col = c

    # 兜底：统计列可能是 "Passes_KP" 形式
    if total_col is None:
        for c in df.columns:
            if c.endswith("_" + stat_key):
                total_col = c
                break

    out = pd.DataFrame()
    out["Player"] = df[player_col]
    out["Pos"] = df[pos_col]
    out["Min"] = pd.to_numeric(df[min_col], errors="coerce")
    out[f"{stat_key}_tot"] = pd.to_numeric(df[total_col], errors="coerce")
    if per90_col:
        out[f"{stat_key}_p90"] = pd.to_numeric(df[per90_col], errors="coerce")
    else:
        out[f"{stat_key}_p90"] = out[f"{stat_key}_tot"] / (out["Min"] / 90.0)
    return out


def main():
    all_rows = []
    for league, comp in LEAGUES:
        slug = league.replace(" ", "-")
        base = f"https://fbref.com/en/comps/{comp}/2025-2026"
        passing_url = f"{base}/passing/2025-2026-{slug}-Stats"
        defense_url = f"{base}/defense/2025-2026-{slug}-Stats"

        try:
            pass_dfs = get_tables(passing_url)
            pass_df = find_df(pass_dfs, "KP")
            if pass_df is None:
                print(f"[SKIP] {league}: no passing table")
                continue
            passing = normalize(pass_df, "KP")

            def_dfs = get_tables(defense_url)
            def_df = find_df(def_dfs, "Int")
            if def_df is None:
                print(f"[SKIP] {league}: no defense table")
                continue
            defense = normalize(def_df, "Int")

            merged = passing.merge(defense, on=["Player", "Pos"], suffixes=("", "_d"))
            # 取最小分钟数（两边应该一致）
            merged["Min"] = merged[["Min", "Min_d"]].min(axis=1)
            merged["League"] = league
            merged = merged[["Player", "Pos", "League", "Min",
                             "KP_tot", "KP_p90", "Int_tot", "Int_p90"]]
            all_rows.append(merged)
            print(f"[OK] {league}: {len(merged)} players")
        except Exception as e:
            print(f"[ERR] {league}: {e}")
        time.sleep(2)

    if not all_rows:
        print("NO DATA")
        return

    df = pd.concat(all_rows, ignore_index=True)

    # 只保留中场：位置含 MF
    mf = df[df["Pos"].astype(str).str.contains("MF", na=False)].copy()

    # 出场时间过滤（有意义样本）
    mf = mf[mf["Min"] >= 1000].copy()

    # 排序
    mf = mf.sort_values("KP_p90", ascending=False)

    print(f"\n总球员(全部位置)={len(df)}, 中场(>=1000min)={len(mf)}")
    mf.to_csv("midfielders_2025_26.csv", index=False, encoding="utf-8-sig")
    print(mf.head(20).to_string(index=False))
    print("\nSaved midfielders_2025_26.csv")


if __name__ == "__main__":
    main()
