# -*- coding: utf-8 -*-
"""绘制五大联赛中场球员：场均创造机会 vs 场均拦截 散点图。"""
import pandas as pd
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

LEAGUE_COLORS = {
    "Premier League": "#3B82F6",
    "La Liga": "#EF4444",
    "Serie A": "#10B981",
    "Bundesliga": "#F59E0B",
    "Ligue 1": "#8B5CF6",
}
LEAGUE_ZH = {
    "Premier League": "英超", "La Liga": "西甲", "Serie A": "意甲",
    "Bundesliga": "德甲", "Ligue 1": "法甲",
}

fig, ax = plt.subplots(figsize=(13, 9), dpi=120)
fig.patch.set_facecolor("white")
ax.set_facecolor("white")

# 散点（按联赛）
for lg, grp in df.groupby("league"):
    ax.scatter(grp["cc_p90"], grp["int_p90"], s=46, alpha=0.4,
               color=LEAGUE_COLORS[lg], edgecolors="white", linewidths=0.3,
               label=LEAGUE_ZH[lg], zorder=2)

med_x = df["cc_p90"].median()
med_y = df["int_p90"].median()
ax.axhline(med_y, color="#9CA3AF", linestyle="--", linewidth=1, zorder=1)
ax.axvline(med_x, color="#9CA3AF", linestyle="--", linewidth=1, zorder=1)

# 象限注释：用 axes 分数坐标固定在四个内角
quad_style = dict(transform=ax.transAxes, fontsize=11.5,
                  bbox=dict(boxstyle="round,pad=0.35", fc="#F3F4F6",
                            ec="#E5E7EB", lw=0.6, alpha=0.9))
ax.text(0.985, 0.97, "全能型\n创造+拦截俱佳", ha="right", va="top",
        color="#111827", **quad_style)
ax.text(0.015, 0.97, "防守屏障\n高拦截·低创造", ha="left", va="top",
        color="#111827", **quad_style)
ax.text(0.985, 0.03, "创造核心\n高创造·低拦截", ha="right", va="bottom",
        color="#111827", **quad_style)
ax.text(0.015, 0.03, "低调角色\n双指标偏低", ha="left", va="bottom",
        color="#111827", **quad_style)

# 标注：创造前6 + 拦截前5（避免密集区堆叠）+ 精选全能明星
labels = {}
for _, r in df.nlargest(6, "cc_p90").iterrows():
    labels[r["name"]] = (r["cc_p90"], r["int_p90"], r["team"])
for _, r in df.nlargest(5, "int_p90").iterrows():
    labels[r["name"]] = (r["cc_p90"], r["int_p90"], r["team"])

stars = ["Pedri", "Jude Bellingham", "Moises Caicedo", "Declan Rice",
         "Nicolo Barella", "Aurelien Tchouameni", "Vitinha",
         "Martin Zubimendi", "Ryan Gravenberch", "Joshua Kimmich",
         "Federico Valverde", "Granit Xhaka", "Federico Dimarco",
         "Florian Wirtz", "Kenan Yildiz", "Khéphren Thuram",
         "Bruno Guimarães", "Sandro Tonali"]
for s in stars:
    m = df[df["name"].str.lower() == s.lower()]
    if len(m):
        r = m.iloc[0]
        if r["cc_p90"] >= med_x and r["int_p90"] >= med_y:
            labels[r["name"]] = (r["cc_p90"], r["int_p90"], r["team"])

# 手动偏移表，避免重叠
manual_offset = {
    "Bruno Fernandes": (8, -14),
    "Paulo Dybala": (8, 4),
    "Martin Baturina": (-18, -14),
    "Federico Dimarco": (8, 4),
    "Arda Güler": (8, -8),
    "Michael Olise": (8, 4),
    "Jérémy Doku": (8, 4),
    "Moisés Caicedo": (8, 14),
    "Rayan Cherki": (8, -8),
    "Florian Thauvin": (8, 4),
    "Lamine Yamal": (8, -8),
    "Lamine Camara": (8, 4),
    "Senne Lynen": (8, 4),
    "Roberto Gagliardini": (8, 4),
    "Chema Andrés": (8, -10),
    "Nicolas Seiwald": (8, 4),
    "Edon Zhegrova": (8, 4),
    "Vitaly Janelt": (8, 4),
    "Vitinha": (8, -10),
    "Declan Rice": (8, 4),
    "Joshua Kimmich": (8, -10),
    "Pedri": (8, 4),
    "Jude Bellingham": (8, 4),
    "Moises Caicedo": (8, 4),
    "Nicolo Barella": (8, -10),
    "Aurelien Tchouameni": (8, 4),
    "Martin Zubimendi": (8, 4),
    "Ryan Gravenberch": (8, 4),
    "Federico Valverde": (8, 4),
    "Granit Xhaka": (8, 4),
    "Florian Wirtz": (8, -10),
    "Kenan Yildiz": (8, 4),
    "Khéphren Thuram": (8, 4),
    "Bruno Guimarães": (8, 4),
    "Sandro Tonali": (8, -10),
    "Edu Expósito": (8, 4),
    "Ludovic Blas": (8, -10),
    "Pablo Fornals": (8, 4),
    "Romano Schmid": (8, -10),
    "Adrien Thomasson": (8, 4),
    "Nadiem Amiri": (8, -10),
    "Álex Baena": (8, 4),
}

for nm, (x, y, tm) in labels.items():
    dx, dy = manual_offset.get(nm, (6, 4))
    ax.annotate(nm, (x, y), textcoords="offset points", xytext=(dx, dy),
                fontsize=8.8, color="#111827",
                bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#D1D5DB",
                          lw=0.6, alpha=0.95), zorder=5,
                clip_on=False)

ax.set_xlabel("场均创造机会次数（每 90 分钟）", fontsize=13, labelpad=10)
ax.set_ylabel("场均拦截次数（每 90 分钟）", fontsize=13, labelpad=10)
ax.set_title("2025/26 赛季五大联赛中场球员：创造机会 vs 防守拦截",
             fontsize=16, pad=16)

ax.tick_params(labelsize=10)
for sp in ["top", "right"]:
    ax.spines[sp].set_visible(False)
for sp in ["left", "bottom"]:
    ax.spines[sp].set_color("#D1D5DB")
ax.grid(True, linestyle=":", color="#E5E7EB", linewidth=0.6, zorder=0)
ax.set_axisbelow(True)

# 坐标范围：留出标签空间
ax.set_xlim(-0.15, 4.25)
ax.set_ylim(-0.2, 2.7)

handles, labs = ax.get_legend_handles_labels()
leg = ax.legend(handles, labs, loc="center left", bbox_to_anchor=(1.005, 0.5),
                fontsize=10, frameon=True, framealpha=0.9,
                title="联赛", title_fontsize=10)
leg.get_frame().set_edgecolor("#E5E7EB")

note = (f"数据来源：FotMob 2025/26 赛季五大联赛｜口径：每 90 分钟｜"
        f"样本：{len(df)} 名中场（出场 ≥1000 分钟）｜虚线为中位数"
        f"（{med_x:.2f}, {med_y:.2f}）")
fig.text(0.5, 0.01, note, ha="center", va="bottom", fontsize=8.5,
         color="#9CA3AF")

fig.tight_layout(rect=[0, 0.03, 1, 1])
fig.savefig("midfielders_scatter.png", dpi=150, bbox_inches="tight",
            facecolor="white")
print(f"saved midfielders_scatter.png ({len(df)} midfielders)")
