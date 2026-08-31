# -*- coding: utf-8 -*-
"""
前锋散点图：x = 场均预期进球(xG/90)，y = 场均实际进球(进球/90)
对角线 y=x 区分「临床射手(超预期)」与「效率偏低(低于预期)」
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib import patches as mpatches
from adjustText import adjust_text

# 中文字体
for name in ["PingFang SC", "Hiragino Sans GB", "Heiti SC", "STHeiti", "Arial Unicode MS"]:
    if name in {f.name for f in fm.fontManager.ttflist}:
        plt.rcParams["font.sans-serif"] = [name]
        break
plt.rcParams["axes.unicode_minus"] = False

# 联赛配色（沿用惯例）
LEAGUE_CN = {
    "Premier League": "英超",
    "La Liga": "西甲",
    "Serie A": "意甲",
    "Bundesliga": "德甲",
    "Ligue 1": "法甲",
}
LEAGUE_COLOR = {
    "Premier League": "#3D195B",
    "La Liga": "#EE8707",
    "Serie A": "#008FD7",
    "Bundesliga": "#D20515",
    "Ligue 1": "#1D3C8E",
}

df = pd.read_csv("forwards_2025_26.csv")
df["team"] = df["team"].fillna("未标注球队")
df["league_cn"] = df["league"].map(LEAGUE_CN)

fig, ax = plt.subplots(figsize=(12.5, 9.2), dpi=160)
fig.patch.set_facecolor("#FAFAF7")
ax.set_facecolor("#FAFAF7")

# ---------- 全部前锋（联赛色点） ----------
for lg, c in LEAGUE_COLOR.items():
    sub = df[df["league"] == lg]
    ax.scatter(sub["xg_p90"], sub["goals_p90"], s=60, c=c, alpha=0.28,
               edgecolors="none", zorder=2)

# ---------- 对角线 y = x（判断线） ----------
lim = max(df["xg_p90"].max(), df["goals_p90"].max()) * 1.02
ax.plot([0, lim], [0, lim], ls="--", lw=1.6, color="#888888", alpha=0.8, zorder=3)
ax.text(0.98, 1.10, "临床射手\n实际进球 > 预期", ha="right", va="bottom",
        fontsize=12, fontweight="bold", color="#C0392B", zorder=6)
ax.text(0.98, 0.62, "效率偏低\n实际进球 < 预期", ha="right", va="top",
        fontsize=12, fontweight="bold", color="#7F8C8D", zorder=6)

# ---------- 标注名单：最受关注/最有特点的球星 ----------
LABELS = [
    "Harry Kane", "Kylian Mbappé", "Erling Haaland", "Robert Lewandowski",
    "Ousmane Dembélé", "Serhou Guirassy", "Dusan Vlahovic", "Patrik Schick",
    "Jonathan Burkardt", "Marcus Thuram", "Ferran Torres", "Bradley Barcola",
    "Christopher Nkunku", "Gonçalo Ramos", "Moise Kean", "Rômulo",
    "Nikola Krstovic", "Jean-Philippe Mateta",
    # 补充：高产射手 + 超/低于预期代表 + 知名球星
    "Vinícius Júnior", "Lautaro Martínez", "Viktor Gyökeres",
    "Ollie Watkins", "Deniz Undav", "Igor Thiago", "Vedat Muriqi",
    "Nicolas Jackson", "Gerard Moreno", "Gianluca Scamacca",
]
sub = df[df["name"].isin(LABELS)].copy()

# 关键球员加粗描边 + 稍大
for _, r in sub.iterrows():
    ax.scatter(r["xg_p90"], r["goals_p90"], s=95, c=LEAGUE_COLOR[r["league"]],
               edgecolors="#222222", linewidths=0.8, zorder=4)

texts = []
for _, r in sub.iterrows():
    label = r["name"] if r["team"] == "未标注球队" else f"{r['name']}\n{r['team']}"
    t = ax.text(r["xg_p90"], r["goals_p90"],
                label, fontsize=8.2,
                ha="center", va="center", zorder=6,
                bbox=dict(boxstyle="round,pad=0.26", fc="white",
                          ec="#999999", lw=0.45, alpha=0.94))
    texts.append(t)

adjust_text(texts, ax=ax,
            arrowprops=dict(arrowstyle="-", color="#999999", lw=0.5, alpha=0.6),
            expand=(1.25, 1.5), force_text=(0.75, 0.75), force_static=(0.5, 0.5),
            min_arrow_len=4, max_move=None)

# ---------- 坐标轴 ----------
ax.set_xlim(0, 1.08)
ax.set_ylim(0, 1.42)
ax.set_xlabel("场均预期进球（xG / 90 分钟）", fontsize=13)
ax.set_ylabel("场均实际进球（进球 / 90 分钟）", fontsize=13)
ax.tick_params(labelsize=11)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
for s in ["left", "bottom"]:
    ax.spines[s].set_color("#BBBBBB")

# ---------- 标题 ----------
ax.set_title("五大联赛前锋 · 预期进球 vs 实际进球（2025/26）",
             fontsize=17, fontweight="bold", pad=16)
fig.text(0.5, 0.955, "Strikers: Expected Goals vs Actual Goals per 90",
         ha="center", fontsize=11.5, color="#888888")

# ---------- 图例（图下方横向） ----------
handles = [mpatches.Patch(color=LEAGUE_COLOR[lg], label=LEAGUE_CN[lg])
           for lg in LEAGUE_CN]
handles.append(plt.Line2D([0], [0], color="#888888", ls="--", lw=1.6,
                          label="进球 = 预期进球（不浪费机会）"))
leg = ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.07),
                ncol=6, frameon=False, fontsize=10.5, handlelength=1.4,
                columnspacing=1.2)

fig.text(0.5, 0.015,
         "数据来源：FotMob · 2025/26 五大联赛 · 口径：每 90 分钟 · 前锋（位置码 103–115）· 出场 ≥900 分钟 · 共 217 人",
         ha="center", fontsize=9, color="#999999")

plt.tight_layout(rect=[0, 0.045, 1, 0.945])
plt.savefig("forwards_scatter.png", dpi=160, facecolor=fig.get_facecolor(),
            bbox_inches="tight")
print("Saved forwards_scatter.png · 标注", len(sub), "人")
