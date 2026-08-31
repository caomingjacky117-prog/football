# -*- coding: utf-8 -*-
"""
后卫散点图：x = 场均组织传球(精准传球/90)，y = 场均解围(次/90)
中位数十字线划分四类后卫：出球组织者 / 全能中卫 / 清道夫 / 保守型
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib import patches as mpatches
from adjustText import adjust_text

for name in ["PingFang SC", "Hiragino Sans GB", "Heiti SC", "STHeiti", "Arial Unicode MS"]:
    if name in {f.name for f in fm.fontManager.ttflist}:
        plt.rcParams["font.sans-serif"] = [name]
        break
plt.rcParams["axes.unicode_minus"] = False

LEAGUE_CN = {
    "Premier League": "英超", "La Liga": "西甲", "Serie A": "意甲",
    "Bundesliga": "德甲", "Ligue 1": "法甲",
}
LEAGUE_COLOR = {
    "Premier League": "#3D195B", "La Liga": "#EE8707", "Serie A": "#008FD7",
    "Bundesliga": "#D20515", "Ligue 1": "#1D3C8E",
}

df = pd.read_csv("defenders_2025_26.csv")
df["team"] = df["team"].fillna("未标注球队")

fig, ax = plt.subplots(figsize=(12.5, 9.2), dpi=160)
fig.patch.set_facecolor("#FAFAF7")
ax.set_facecolor("#FAFAF7")

# ---------- 全部后卫（联赛色点） ----------
for lg, c in LEAGUE_COLOR.items():
    sub = df[df["league"] == lg]
    ax.scatter(sub["pass_p90"], sub["clr_p90"], s=46, c=c, alpha=0.26,
               edgecolors="none", zorder=2)

# ---------- 中位数十字线 ----------
mx, my = df["pass_p90"].median(), df["clr_p90"].median()
ax.axvline(mx, ls="--", lw=1.4, color="#888888", alpha=0.75, zorder=3)
ax.axhline(my, ls="--", lw=1.4, color="#888888", alpha=0.75, zorder=3)

# ---------- 标注名单：最受关注/最有特点的球星 ----------
LABELS = [
    # 出球型豪门中卫
    "Pau Cubarsí", "Min-Jae Kim", "Jonathan Tah", "Ilya Zabarnyi",
    "Rúben Dias", "William Saliba", "Dayot Upamecano", "Amir Rrahmani",
    # 边后卫/出球组织者
    "Achraf Hakimi", "Jules Koundé", "Trent Alexander-Arnold",
    "Alessandro Bastoni",
    # 全能中卫（双高）
    "Virgil van Dijk", "Edmond Tapsoba", "Ibrahima Konaté",
    # 清道夫中卫
    "Kevin Danso", "Gabriel", "Cristian Romero", "Nico Elvedi",
    "Jeff Chabot", "Luka Vuskovic", "Denis Vavro",
]
sub = df[df["name"].isin(LABELS)].copy()

for _, r in sub.iterrows():
    ax.scatter(r["pass_p90"], r["clr_p90"], s=95, c=LEAGUE_COLOR[r["league"]],
               edgecolors="#222222", linewidths=0.8, zorder=4)

texts = []
for _, r in sub.iterrows():
    label = r["name"] if r["team"] == "未标注球队" else f"{r['name']}\n{r['team']}"
    t = ax.text(r["pass_p90"], r["clr_p90"], label, fontsize=8.2,
                ha="center", va="center", zorder=6,
                bbox=dict(boxstyle="round,pad=0.26", fc="white",
                          ec="#999999", lw=0.45, alpha=0.94))
    texts.append(t)

adjust_text(texts, ax=ax,
            arrowprops=dict(arrowstyle="-", color="#999999", lw=0.5, alpha=0.6),
            expand=(1.2, 1.45), force_text=(0.75, 0.75), force_static=(0.5, 0.5),
            min_arrow_len=4, max_move=None)

# ---------- 四象限注释 ----------
ax.text(86, 10.3, "全能中卫\n组织 + 解围双高", ha="right", va="top",
        fontsize=11.5, fontweight="bold", color="#B8860B",
        bbox=dict(boxstyle="round,pad=0.5", fc="#FFF8E1", ec="#D4A017", lw=1.0), zorder=6)
ax.text(86, 1.0, "出球组织者\n传球多 · 解围少", ha="right", va="bottom",
        fontsize=11.5, fontweight="bold", color="#1D3C8E", zorder=6)
ax.text(18, 10.3, "清道夫中卫\n传球少 · 解围多", ha="left", va="top",
        fontsize=11.5, fontweight="bold", color="#C0392B", zorder=6)
ax.text(18, 1.0, "保守 / 轮换型", ha="left", va="bottom",
        fontsize=11.5, fontweight="bold", color="#7F8C8D", zorder=6)

# ---------- 坐标轴 ----------
ax.set_xlim(12, 92)
ax.set_ylim(0, 11.5)
ax.set_xlabel("场均组织传球（精准传球 / 90 分钟）", fontsize=13)
ax.set_ylabel("场均解围（次 / 90 分钟）", fontsize=13)
ax.tick_params(labelsize=11)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
for s in ["left", "bottom"]:
    ax.spines[s].set_color("#BBBBBB")

ax.set_title("五大联赛后卫 · 组织传球 vs 解围（2025/26）",
             fontsize=17, fontweight="bold", pad=16)
fig.text(0.5, 0.955, "Defenders: Progressive Passing vs Clearances per 90",
         ha="center", fontsize=11.5, color="#888888")

# ---------- 图例 ----------
handles = [mpatches.Patch(color=LEAGUE_COLOR[lg], label=LEAGUE_CN[lg]) for lg in LEAGUE_CN]
handles.append(plt.Line2D([0], [0], color="#888888", ls="--", lw=1.4, label="中位数线"))
leg = ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.07),
                ncol=6, frameon=False, fontsize=10.5, handlelength=1.4, columnspacing=1.2)

fig.text(0.5, 0.015,
         "数据来源：FotMob · 2025/26 五大联赛 · 口径：每 90 分钟 · 后卫（位置码 32–62）· 出场 ≥1000 分钟 · 共 489 人 · 组织传球以精准传球近似（FotMob 无 progressive passes 字段）",
         ha="center", fontsize=8.6, color="#999999")

plt.tight_layout(rect=[0, 0.045, 1, 0.945])
plt.savefig("defenders_scatter.png", dpi=160, facecolor=fig.get_facecolor(),
            bbox_inches="tight")
print("Saved defenders_scatter.png · 标注", len(sub), "人 · 中位数 pass=", round(mx,1), "clr=", round(my,1))
