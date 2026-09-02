# -*- coding: utf-8 -*-
"""
英超 Big6 五维雷达图 · 总览版（2×3 网格，6 队一屏对比）
复用 big6_radar.py 的数据抓取逻辑，输出一张合并的总览雷达表。

五个维度（40-100 评分）：
  控球率 / 净胜球 / 创造机会 / 阵容深度 / 抑制对手
"""
import requests
import json
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np

for f in ["PingFang SC", "Hiragino Sans GB", "Heiti SC", "Arial Unicode MS"]:
    if any(f.lower() in x.name.lower() for x in fm.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [f]
        break
plt.rcParams["axes.unicode_minus"] = False

H = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}
LEAGUE_ID = 47
SEASON_ID = 36781

# 高对比配色（红蓝不撞色）
BIG6 = [
    (8456,  "曼城",   "#00A6D6"),   # 亮青蓝
    (9825,  "阿森纳", "#E60000"),   # 正红
    (8455,  "切尔西", "#0041C2"),   # 宝蓝
    (10260, "曼联",   "#E8A900"),   # 金黄
    (8650,  "利物浦", "#00B050"),   # 亮绿
    (8586,  "热刺",   "#7B3FF2"),   # 紫罗兰
]
TEAM_IDS = [t[0] for t in BIG6]

DIMS = [
    ("控球率",   "%",  False),
    ("净胜球",   "球", False),
    ("创造机会", "分", False),
    ("阵容深度", "人", False),
    ("抑制对手", "xG", True),
]


def get_team_metric(metric):
    url = f"https://data.fotmob.com/stats/{LEAGUE_ID}/season/{SEASON_ID}/{metric}.json"
    r = requests.get(url, headers=H, timeout=30)
    d = r.json()
    out = {}
    for p in d["TopLists"][0]["StatList"]:
        out[p["TeamId"]] = {"value": p["StatValue"]}
    return out


def get_standings():
    r = requests.get(f"https://www.fotmob.com/leagues/{LEAGUE_ID}", headers=H, timeout=30)
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', r.text)
    d = json.loads(m.group(1))
    tbl = d["props"]["pageProps"]["table"][0]["data"]["table"]["all"]
    return {t["id"]: {"gd": t["goalConDiff"]} for t in tbl}


def get_team_assists():
    url = f"https://data.fotmob.com/stats/{LEAGUE_ID}/season/{SEASON_ID}/goal_assist.json"
    r = requests.get(url, headers=H, timeout=30)
    d = r.json()
    agg = {}
    for p in d["TopLists"][0]["StatList"]:
        agg[p["TeamId"]] = agg.get(p["TeamId"], 0) + p["StatValue"]
    return agg


def get_squad_depth():
    url = f"https://data.fotmob.com/stats/{LEAGUE_ID}/season/{SEASON_ID}/mins_played.json"
    r = requests.get(url, headers=H, timeout=30)
    d = r.json()
    count = {}
    for p in d["TopLists"][0]["StatList"]:
        count[p["TeamId"]] = count.get(p["TeamId"], 0) + 1
    return count


def minmax_norm(vals, reverse=False):
    v = np.array(vals, dtype=float)
    if reverse:
        v = -v
    vmin, vmax = v.min(), v.max()
    if vmax == vmin:
        return np.full_like(v, 70.0)
    return 40.0 + (v - vmin) / (vmax - vmin) * 60.0


def compute():
    poss = get_team_metric("possession_percentage_team")
    xg = get_team_metric("expected_goals_team")
    xgc = get_team_metric("expected_goals_conceded_team")
    bc = get_team_metric("big_chance_team")
    st = get_standings()
    ast = get_team_assists()
    dep = get_squad_depth()

    raw = {tid: {} for tid in TEAM_IDS}
    for tid in TEAM_IDS:
        raw[tid]["控球率"] = poss.get(tid, {}).get("value", 0)
        raw[tid]["净胜球"] = st.get(tid, {}).get("gd", 0)
        raw[tid]["创造机会"] = ast.get(tid, 0) * 0.3 + xg.get(tid, {}).get("value", 0) * 0.4 + bc.get(tid, {}).get("value", 0) * 0.3
        raw[tid]["阵容深度"] = dep.get(tid, 0)
        raw[tid]["抑制对手"] = xgc.get(tid, {}).get("value", 0)

    norm = {}
    for dn, _, rev in DIMS:
        vals = [raw[tid][dn] for tid in TEAM_IDS]
        norm[dn] = minmax_norm(vals, reverse=rev)
    return raw, norm


def main():
    print("抓取数据中...")
    raw, norm = compute()

    N = 5
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]

    fig = plt.figure(figsize=(18, 15), facecolor="#F5F5F7")
    # 顶部留 3 行空间：主标题 / 副标题 / 空白
    fig.text(0.5, 0.965, "英超 Big6 五维实力雷达表", ha="center", va="center",
             fontsize=30, fontweight="bold", color="#1A1A1A")
    fig.text(0.5, 0.928, "2026/27 赛季  ·  开赛 2 轮  ·  截至 2026-09-01  ·  满分 100 / 最低 40",
             ha="center", va="center", fontsize=13, color="#555555")

    # 6 队均值（用于每格参考线）
    avg_norm = [float(np.mean([norm[dn][i] for i in range(6)])) for dn, _, _ in DIMS]
    avg_closed = avg_norm + avg_norm[:1]

    for idx, (tid, cn, color) in enumerate(BIG6):
        ax = fig.add_subplot(2, 3, idx + 1, projection="polar")
        ax.set_facecolor("#FFFFFF")

        # 本队数据
        my_norm = [norm[dn][idx] for dn, _, _ in DIMS]
        my_raw = [raw[tid][dn] for dn, _, _ in DIMS]
        my_closed = my_norm + my_norm[:1]

        # 均值参考线（灰虚线）
        ax.plot(angles, avg_closed, color="#999999", linewidth=1.3, linestyle="--",
                alpha=0.7, zorder=2)

        # 本队（粗实线 + 填充 + 端点）
        ax.plot(angles, my_closed, color=color, linewidth=3.0, zorder=5)
        ax.fill(angles, my_closed, color=color, alpha=0.22, zorder=3)
        ax.scatter(angles, my_closed, s=55, color=color, edgecolor="white",
                   linewidth=1.5, zorder=6)

        # 维度标签
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels([dn for dn, _, _ in DIMS], fontsize=11.5,
                           fontweight="bold", color="#222222")
        ax.tick_params(axis="x", pad=16)

        # y 轴（40-100）
        ax.set_ylim(40, 100)
        ax.set_yticks([40, 60, 80, 100])
        ax.set_yticklabels(["40", "60", "80", "100"], fontsize=7.5, color="#AAAAAA")
        ax.set_rlabel_position(100)
        ax.spines["polar"].set_color("#CCCCCC")
        ax.grid(color="#DDDDDD", linewidth=0.6)
        ax.yaxis.grid(color="#E8E8E8", linestyle="--", linewidth=0.5)

        # 端点原始值标注
        for j in range(N):
            a = angles[j]
            r = my_norm[j]
            dn, unit, _ = DIMS[j]
            rv = my_raw[j]
            if r < 55:
                tr, va = r + 8, "bottom"
            elif r > 92:
                tr, va = r - 8, "top"
            else:
                tr, va = r, "center"
            ang_deg = np.degrees(a)
            if -45 < ang_deg < 45:
                ha = "left"
            elif ang_deg > 135 or ang_deg < -135:
                ha = "right"
            else:
                ha = "center"
            ax.text(a, tr, f"{rv:.1f}", fontsize=9, color=color,
                    ha=ha, va=va, fontweight="bold")

        # 队名标题（配色）
        ax.set_title(cn, fontsize=18, fontweight="bold", color=color, pad=14)

    # 底部说明
    fig.text(0.5, 0.02,
             "灰虚线 = 6 队均值  ·  满分 100 / 最低 40  ·  数据来源：FotMob（2026-09-01）",
             ha="center", va="center", fontsize=11, color="#888888")

    plt.subplots_adjust(left=0.04, right=0.96, top=0.85, bottom=0.06, wspace=0.30, hspace=0.45)

    out = "/Users/caomingjacky/WorkBuddy/2026-08-31-13-44-41/big6_radar_overview.png"
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="#F5F5F7")
    plt.close(fig)
    print(f"已保存总览图: {out}")


if __name__ == "__main__":
    main()
