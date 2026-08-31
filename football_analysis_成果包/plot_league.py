# -*- coding: utf-8 -*-
"""绘制各联赛中场均值对比图：场均创造 vs 场均拦截。"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

for name in ["PingFang SC", "Hiragino Sans GB", "Heiti SC", "STHeiti"]:
    if any(f.name == name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

df = pd.read_csv("midfielders_2025_26.csv")
LEAGUE_ZH = {"Premier League": "英超", "La Liga": "西甲", "Serie A": "意甲",
             "Bundesliga": "德甲", "Ligue 1": "法甲"}
LEAGUE_ORDER = ["Premier League", "La Liga", "Serie A", "Bundesliga", "Ligue 1"]
g = (df.groupby("league")[["cc_p90", "int_p90"]].mean()
     .reindex(LEAGUE_ORDER).rename(index=LEAGUE_ZH))

fig, ax = plt.subplots(figsize=(10, 6.5), dpi=120)
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

x = np.arange(len(g))
w = 0.36
b1 = ax.bar(x - w/2, g["cc_p90"], w, label="场均创造机会 /90",
            color="#3B82F6", edgecolor="white")
b2 = ax.bar(x + w/2, g["int_p90"], w, label="场均拦截 /90",
            color="#EF4444", edgecolor="white")

for b in b1:
    ax.text(b.get_x()+b.get_width()/2, b.get_height()+0.015,
            f"{b.get_height():.2f}", ha="center", va="bottom", fontsize=9.5)
for b in b2:
    ax.text(b.get_x()+b.get_width()/2, b.get_height()+0.015,
            f"{b.get_height():.2f}", ha="center", va="bottom", fontsize=9.5)

# 在各联赛上方标样本数
for i, lg in enumerate(g.index):
    n = (df["league"] == [k for k, v in LEAGUE_ZH.items() if v == lg][0]).sum()
    ax.text(i, 1.78, f"n={n}", ha="center", fontsize=10, color="#6B7280")

ax.set_xticks(x)
ax.set_xticklabels(g.index, fontsize=11)
ax.set_ylabel("每 90 分钟次数", fontsize=12, labelpad=8)
ax.set_title("2025/26 五大联赛中场球员均值对比：创造 vs 拦截",
             fontsize=15, pad=14)
ax.set_ylim(0, 1.95)
ax.tick_params(axis="y", labelsize=10)
for sp in ["top", "right"]:
    ax.spines[sp].set_visible(False)
for sp in ["left", "bottom"]:
    ax.spines[sp].set_color("#D1D5DB")
ax.grid(axis="y", linestyle=":", color="#E5E7EB", linewidth=0.6)
ax.set_axisbelow(True)
ax.legend(loc="upper right", frameon=True, framealpha=0.9,
          edgecolor="#E5E7EB", fontsize=10)

note = ("数据：FotMob 2025/26 五大联赛中场（出场 ≥1000 分钟，共 601 人）｜"
        "数值口径：场均每 90 分钟次数")
fig.text(0.5, 0.01, note, ha="center", fontsize=8.5, color="#9CA3AF")

fig.tight_layout(rect=[0, 0.03, 1, 1])
fig.savefig("league_comparison.png", dpi=150, bbox_inches="tight",
            facecolor="white")
print("saved league_comparison.png")