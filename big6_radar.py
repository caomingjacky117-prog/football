# -*- coding: utf-8 -*-
"""
英超 Big6 五边形雷达图（2026/27 赛季，截至 2026-09-01，开赛 2 轮）

输出：
- big6_radar.png        主图（6 队叠加 + 维度原始值标注 + 清晰布局）
- big6_each_*.png       6 张单队独立雷达图
- big6_radar_data.csv   原始数据 + 归一化得分表

五个维度（用户定义）：
  1) 控球率：场均控球率 %
  2) 净胜球：开赛 2 轮总净胜球
  3) 创造机会能力 = 助攻×0.3 + 预期进球×0.4 + 重大机会×0.3
  4) 阵容深度：出场球员数（轮换广度代理）
  5) 抑制对手能力：对手场均预期进球（xG conceded），越低越强
"""
import requests
import json
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch
import numpy as np

# 中文字体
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

# Big6 球队（id, 中文名, 英文名, 主色, 浅色, 文字色）
# 配色原则：6 队颜色在色相环上分散，避免红系/蓝系互相冲撞
BIG6 = [
    (8456,  "曼城", "Manchester City",     "#00A6D6", "#D3EEF8", "#003D52"),   # 亮青蓝（天蓝）
    (9825,  "阿森纳", "Arsenal",            "#E60000", "#FBDCD9", "#FFFFFF"),   # 正红
    (8455,  "切尔西", "Chelsea",            "#0041C2", "#D6E0F5", "#FFFFFF"),   # 宝蓝
    (10260, "曼联", "Manchester United",   "#E8A900", "#FBF0CE", "#4D3700"),   # 金黄（原红系改金黄，与阿森纳红区分）
    (8650,  "利物浦", "Liverpool",          "#00B050", "#D3F0DC", "#FFFFFF"),   # 亮绿（原深红改绿，与阿森纳红区分）
    (8586,  "热刺", "Tottenham Hotspur",   "#7B3FF2", "#E4D9FB", "#FFFFFF"),   # 紫罗兰（原深海军蓝改紫，与切尔西蓝区分）
]
TEAM_IDS = [t[0] for t in BIG6]

# 维度配置（中文名 / 单位 / 是否反向）
DIMS = [
    ("控球率",   "%",  False),
    ("净胜球",   "球", False),
    ("创造机会", "分", False),
    ("阵容深度", "人", False),
    ("抑制对手", "xG", True),    # xG conceded 越低越强
]


def get_team_metric(metric):
    url = f"https://data.fotmob.com/stats/{LEAGUE_ID}/season/{SEASON_ID}/{metric}.json"
    r = requests.get(url, headers=H, timeout=30)
    d = r.json()
    out = {}
    for p in d["TopLists"][0]["StatList"]:
        out[p["TeamId"]] = {"value": p["StatValue"], "matches": p.get("MatchesPlayed", 0)}
    return out


def get_standings():
    r = requests.get(f"https://www.fotmob.com/leagues/{LEAGUE_ID}", headers=H, timeout=30)
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', r.text)
    d = json.loads(m.group(1))
    tbl = d["props"]["pageProps"]["table"][0]["data"]["table"]["all"]
    out = {}
    for t in tbl:
        out[t["id"]] = {"gd": t["goalConDiff"], "played": t["played"], "pts": t["pts"]}
    return out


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
    """min-max 归一化到 40-100 分；reverse=True 用于反向指标（xG conceded）"""
    v = np.array(vals, dtype=float)
    if reverse:
        v = -v
    vmin, vmax = v.min(), v.max()
    if vmax == vmin:
        return np.full_like(v, 70.0)
    # 先归一化到 0-1，再映射到 40-100
    norm01 = (v - vmin) / (vmax - vmin)
    return 40.0 + norm01 * 60.0


def compute_all_data():
    """返回 raw, norm 字典"""
    poss = get_team_metric("possession_percentage_team")
    xg = get_team_metric("expected_goals_team")
    xgc = get_team_metric("expected_goals_conceded_team")
    big_chance = get_team_metric("big_chance_team")
    standings = get_standings()
    assists = get_team_assists()
    depth = get_squad_depth()

    raw = {tid: {} for tid in TEAM_IDS}
    for tid in TEAM_IDS:
        raw[tid]["控球率"]   = poss.get(tid, {}).get("value", 0)
        raw[tid]["净胜球"]   = standings.get(tid, {}).get("gd", 0)
        a  = assists.get(tid, 0)
        g  = xg.get(tid, {}).get("value", 0)
        bc = big_chance.get(tid, {}).get("value", 0)
        raw[tid]["创造机会"] = a * 0.3 + g * 0.4 + bc * 0.3
        raw[tid]["阵容深度"] = depth.get(tid, 0)
        raw[tid]["抑制对手"] = xgc.get(tid, {}).get("value", 0)

    norm = {}
    dim_names = [d[0] for d in DIMS]
    for i, (dn, _, reverse) in enumerate(DIMS):
        vals = [raw[tid][dn] for tid in TEAM_IDS]
        norm[dn] = minmax_norm(vals, reverse=reverse)

    return raw, norm


def draw_main_radar(raw, norm, out_path):
    """主图：6 队叠加雷达图（美化版）"""
    N = 5
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]

    fig = plt.figure(figsize=(14, 11), facecolor="#FAFAFA")
    ax = fig.add_subplot(111, projection="polar")
    ax.set_facecolor("#FAFAFA")

    # 绘制每队
    for i, (tid, cn, en, color, light, txt) in enumerate(BIG6):
        vals = [norm[dn][i] for dn, _, _ in DIMS]
        vals += vals[:1]
        ax.plot(angles, vals, color=color, linewidth=2.4, label=cn, zorder=3)
        ax.fill(angles, vals, color=color, alpha=0.06, zorder=2)
        # 端点 marker
        ax.scatter(angles, vals, s=36, color=color, edgecolor="white",
                   linewidth=1.2, zorder=4)

    # 5 维轴标签 — 加大、加密
    dim_labels = []
    for dn, unit, _ in DIMS:
        dim_labels.append(f"{dn}\n({unit})")
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(dim_labels, fontsize=14, fontweight="bold", color="#222222")
    ax.tick_params(axis="x", pad=42)

    # y 轴刻度
    ax.set_ylim(40, 100)
    ax.set_yticks([40, 60, 80, 100])
    ax.set_yticklabels(["40", "60", "80", "100"], fontsize=9, color="#999999")
    ax.set_rlabel_position(110)

    # 网格
    ax.spines["polar"].set_color("#CCCCCC")
    ax.grid(color="#DDDDDD", linestyle="-", linewidth=0.6)
    ax.yaxis.grid(color="#E0E0E0", linestyle="--", linewidth=0.5)

    # 维度原始值（min/max 范围，标在每个维度角的外圈）
    for i, (dn, unit, _) in enumerate(DIMS):
        raw_vals = [raw[tid][dn] for tid in TEAM_IDS]
        mn, mx = min(raw_vals), max(raw_vals)
        # 在角度方向上，靠近"净胜球"（顶部）特殊处理
        angle_deg = np.degrees(angles[i])
        # 文本放在 max r=100 外面一点
        r_pos = 118
        # 微调水平对齐
        if -45 < angle_deg < 45:  # 右侧
            ha = "left"
        elif angle_deg > 135 or angle_deg < -135:  # 左侧
            ha = "right"
        else:  # 上下
            ha = "center"
        # 顶部留出标题位置（净胜球在 90°）
        if abs(angle_deg - 90) < 15:
            r_pos = 128
        ax.text(angles[i], r_pos, f"区间 {mn:.1f}–{mx:.1f}",
                fontsize=8.5, color="#666666", ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#DDDDDD", lw=0.5))

    # 标题
    fig.text(0.5, 0.965, "英超 Big6 五维实力对比",
             ha="center", fontsize=26, fontweight="bold", color="#1A1A1A")
    fig.text(0.5, 0.925, "2026/27 赛季  ·  开赛 2 轮  ·  截至 2026-09-01",
             ha="center", fontsize=13, color="#555555")

    # 右上角：5 维口径说明卡片
    note_lines = [
        "▎ 维度口径",
        "· 控球率：场均控球率 (%)",
        "· 净胜球：开赛 2 轮总净胜球",
        "· 创造机会 = 助攻×0.3 + xG×0.4 + 重大机会×0.3",
        "· 阵容深度：出场球员数 (轮换广度)",
        "· 抑制对手 = 对手场均 xG (越低越强)",
    ]
    note_text = "\n".join(note_lines)
    fig.text(0.02, 0.97, note_text, fontsize=9.5, color="#444444", va="top", ha="left",
             bbox=dict(boxstyle="round,pad=0.5", fc="white", ec="#CCCCCC", lw=0.8))

    # 图例（移到左下，独立卡片样式）
    legend_handles = [plt.Line2D([0], [0], color=t[3], lw=3, label=t[1]) for t in BIG6]
    leg = fig.legend(handles=legend_handles, loc="lower left", bbox_to_anchor=(0.02, 0.02),
                     ncol=6, frameon=False, fontsize=12, handlelength=1.6, columnspacing=1.5)

    # 底部水印
    fig.text(0.98, 0.02, "数据来源：FotMob", ha="right", va="bottom",
             fontsize=9, color="#999999", style="italic")

    plt.subplots_adjust(left=0.10, right=0.92, top=0.85, bottom=0.12)
    fig.savefig(out_path, dpi=160, bbox_inches="tight", facecolor="#FAFAFA")
    plt.close(fig)
    print(f"已保存主图: {out_path}")


def draw_each_team_radar(raw, norm, team_idx, out_path):
    """单队独立雷达图：突出该队 + 联赛均值参考 + 最高值参考"""
    tid, cn, en, color, light, txt = BIG6[team_idx]
    N = 5
    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]

    # 计算该队 5 维归一化分（0-100）和原始值
    my_norm = [norm[dn][team_idx] for dn, _, _ in DIMS]
    my_raw = [raw[tid][dn] for dn, _, _ in DIMS]
    my_norm_closed = my_norm + my_norm[:1]

    # 6 队均值（用于参考线）
    avg_norm = [float(np.mean([norm[dn][i] for i in range(6)])) for dn, _, _ in DIMS]
    avg_norm_closed = avg_norm + avg_norm[:1]

    # 各维度的最高分（用于参考）
    max_norm = [float(max(norm[dn])) for dn, _, _ in DIMS]
    max_norm_closed = max_norm + max_norm[:1]

    fig = plt.figure(figsize=(11, 10.5), facecolor="#FAFAFA")
    ax = fig.add_subplot(111, projection="polar")
    ax.set_facecolor("#FAFAFA")

    # 最高值参考线（淡虚线）
    ax.plot(angles, max_norm_closed, color="#999999", linewidth=1.2, linestyle=":",
            alpha=0.7, label="6 队最高", zorder=2)

    # 6 队均值参考线（中虚线）
    ax.plot(angles, avg_norm_closed, color="#666666", linewidth=1.6, linestyle="--",
            alpha=0.8, label="6 队均值", zorder=2)

    # 本队：粗实线 + 显著填充
    ax.plot(angles, my_norm_closed, color=color, linewidth=3.2, label=cn, zorder=5)
    ax.fill(angles, my_norm_closed, color=color, alpha=0.28, zorder=3)
    ax.scatter(angles, my_norm_closed, s=70, color=color, edgecolor="white",
               linewidth=1.8, zorder=6)

    # 维度轴
    dim_labels = [f"{dn}\n({unit})" for dn, unit, _ in DIMS]
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(dim_labels, fontsize=12.5, fontweight="bold", color="#222222")
    ax.tick_params(axis="x", pad=18)

    ax.set_ylim(40, 100)
    ax.set_yticks([40, 60, 80, 100])
    ax.set_yticklabels(["40", "60", "80", "100"], fontsize=8.5, color="#AAAAAA")
    ax.set_rlabel_position(100)
    ax.spines["polar"].set_color("#CCCCCC")
    ax.grid(color="#DDDDDD", linestyle="-", linewidth=0.6)
    ax.yaxis.grid(color="#E0E0E0", linestyle="--", linewidth=0.5)

    # 在每个数据端点旁标注该队的原始值（避免遮挡端点）
    for i in range(N):
        a = angles[i]
        r = my_norm[i]
        dn, unit, _ = DIMS[i]
        rv = my_raw[i]
        # 文本位置：略外（适配 40-100 分范围）
        if r < 55:
            text_r = r + 8
            va = "bottom"
        elif r > 92:
            text_r = r - 8
            va = "top"
        else:
            text_r = r
            va = "center"
        # 角度对齐
        ang_deg = np.degrees(a)
        if -45 < ang_deg < 45:
            ha = "left"
        elif ang_deg > 135 or ang_deg < -135:
            ha = "right"
        else:
            ha = "center"
        ax.text(a, text_r, f"{rv:.1f}{unit}", fontsize=10, color=color,
                ha=ha, va=va, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.18", fc="white",
                          ec=color, lw=0.8, alpha=0.9))

    # 标题：球队彩色横条 + 名字
    title_bar = FancyBboxPatch((0.06, 0.93), 0.88, 0.05,
                                boxstyle="round,pad=0.005",
                                facecolor=color, edgecolor="none",
                                transform=fig.transFigure, zorder=10)
    fig.patches.append(title_bar)
    title_text_color = txt
    fig.text(0.5, 0.955, cn, ha="center", va="center",
             fontsize=22, fontweight="bold", color=title_text_color, zorder=11)

    # 副标题
    fig.text(0.5, 0.905, f"{en}  ·  2026/27 英超  ·  开赛 2 轮",
             ha="center", fontsize=12, color="#555555")

    # 右下角：5 维原始值表
    cell_text = [[f"{rv:.1f}{unit}" for rv, (dn, unit, _) in zip(my_raw, DIMS)]]
    row_labels = [cn]
    col_labels = [f"{dn}({unit})" for dn, unit, _ in DIMS]
    table = fig.text(0.5, 0.04,
                     " | ".join(f"{c}: {v}" for c, v in zip(col_labels, cell_text[0])),
                     ha="center", va="center", fontsize=10, color="#333333",
                     bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#CCCCCC", lw=0.8))

    # 图例
    leg = ax.legend(loc="upper right", bbox_to_anchor=(1.20, 1.10),
                    fontsize=11, frameon=False)

    # 水印
    fig.text(0.98, 0.005, "数据来源：FotMob", ha="right", va="bottom",
             fontsize=8.5, color="#999999", style="italic")

    plt.subplots_adjust(left=0.08, right=0.88, top=0.86, bottom=0.14)
    fig.savefig(out_path, dpi=160, bbox_inches="tight", facecolor="#FAFAFA")
    plt.close(fig)
    print(f"已保存 {cn} 子图: {out_path}")


def export_csv(raw, norm, out_path):
    import csv
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        dim_names = [d[0] for d in DIMS]
        w.writerow(["球队"] + [f"{dn}_{unit}" for dn, unit, _ in DIMS] + [f"{dn}_得分" for dn in dim_names])
        for i, (tid, cn, en, *_) in enumerate(BIG6):
            row = [cn]
            for dn, unit, _ in DIMS:
                row.append(round(raw[tid][dn], 2))
            for dn in dim_names:
                row.append(round(norm[dn][i], 1))
            w.writerow(row)
    print(f"已保存 CSV: {out_path}")


def main():
    print("抓取数据中...")
    raw, norm = compute_all_data()

    # 主图
    main_out = "/Users/caomingjacky/WorkBuddy/2026-08-31-13-44-41/big6_radar.png"
    draw_main_radar(raw, norm, main_out)

    # 6 张单队图
    for i, (tid, cn, *_) in enumerate(BIG6):
        out = f"/Users/caomingjacky/WorkBuddy/2026-08-31-13-44-41/big6_each_{i+1}_{cn}.png"
        draw_each_team_radar(raw, norm, i, out)

    # CSV
    csv_out = "/Users/caomingjacky/WorkBuddy/2026-08-31-13-44-41/big6_radar_data.csv"
    export_csv(raw, norm, csv_out)


if __name__ == "__main__":
    main()
