#!/usr/bin/env python3
"""
清晰版散点图（v4）：约 60 名豪门中场全部入图，只标注 18 名焦点球员
- 60 名豪门中场全部画点（联赛色），体现完整分布
- 坐标轴收紧（不平均铺满），放大数据差异，突出球员特点
- 只标注"最受关注 + 最有特点"的 18 人（大点 + 引线标签）
- 其余 42 人为小点（不标注）
"""
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from adjustText import adjust_text
import pandas as pd

plt.rcParams['font.family'] = ['PingFang SC', 'Hiragino Sans GB', 'Heiti SC', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

CSV = 'midfielders_2025_26.csv'

# 豪门核心中场白名单（60 人）
WHITELIST = {
    'Jude Bellingham', 'Aurélien Tchouaméni', 'Arda Güler', 'Eduardo Camavinga',
    'Pedri', 'Frenkie de Jong', 'Dani Olmo', 'Fermín López', 'Pablo Barrios',
    'Rodri', 'Phil Foden', 'Bernardo Silva', 'Tijjani Reijnders',
    'Alexis Mac Allister', 'Dominik Szoboszlai', 'Ryan Gravenberch', 'Florian Wirtz',
    'Martin Ødegaard', 'Declan Rice',
    'Bruno Fernandes', 'Casemiro', 'Kobbie Mainoo', 'Enzo Fernández',
    'Bruno Guimarães', 'Sandro Tonali', 'Joelinton', 'Rodrigo Bentancur',
    'Joshua Kimmich', 'Michael Olise', 'Julian Brandt', 'Marcel Sabitzer', 'Nicolas Seiwald',
    'Nicolò Barella', 'Hakan Çalhanoglu', 'Henrikh Mkhitaryan', 'Youssouf Fofana',
    'Ruben Loftus-Cheek', 'Manuel Locatelli', 'Weston McKennie', 'Kenan Yildiz',
    'Francisco Conceição', 'Lorenzo Pellegrini', 'Paulo Dybala', 'Scott McTominay',
    'Stanislav Lobotka', 'Charles De Ketelaere', 'Marten de Roon',
    'Vitinha', 'Fabián Ruiz', 'Warren Zaïre-Emery', 'Lamine Camara', 'Maghnes Akliouche',
    'Pierre-Emile Højbjerg', 'Valentin Rongier', 'Ludovic Blas', 'Benjamin André',
    'Corentin Tolisso', 'Khéphren Thuram-Ulien', 'Lazar Samardzic', 'Matias Soulé',
}

# 标注名单（18 名：最受关注 + 最有特点）
STARS = {
    'Bruno Fernandes', 'Phil Foden', 'Martin Ødegaard', 'Declan Rice',        # 英超
    'Arda Güler', 'Pedri', 'Jude Bellingham', 'Aurélien Tchouaméni',         # 西甲
    'Michael Olise', 'Joshua Kimmich', 'Nicolas Seiwald',                    # 德甲
    'Paulo Dybala', 'Nicolò Barella', 'Hakan Çalhanoglu', 'Manuel Locatelli',  # 意甲
    'Vitinha', 'Lamine Camara', 'Ludovic Blas',                              # 法甲
}

LEAGUE_COLOR = {
    'Premier League': '#3D195B',
    'La Liga':        '#EE8707',
    'Bundesliga':     '#D20515',
    'Serie A':        '#008FD7',
    'Ligue 1':        '#091C3E',
}
LEAGUE_CN = {
    'Premier League': '英超', 'La Liga': '西甲', 'Bundesliga': '德甲',
    'Serie A': '意甲', 'Ligue 1': '法甲',
}
TEAM_SHORT = {
    'Real Madrid': '皇马', 'Barcelona': '巴萨', 'Atlético Madrid': '马竞',
    'Manchester City': '曼城', 'Liverpool': '利物浦', 'Arsenal': '阿森纳',
    'Manchester United': '曼联', 'Chelsea': '切尔西', 'Newcastle': '纽卡',
    'Tottenham': '热刺', 'Bayern München': '拜仁', 'Borussia Dortmund': '多特',
    'RB Leipzig': '莱比锡', 'Inter': '国米', 'AC Milan': '米兰',
    'Juventus': '尤文', 'Roma': '罗马', 'Napoli': '那不勒斯',
    'Atalanta': '亚特兰大', 'Paris Saint-Germain': '巴黎', 'Monaco': '摩纳哥',
    'Marseille': '马赛', 'Rennes': '雷恩', 'Lille': '里尔', 'Lyon': '里昂',
}

df = pd.read_csv(CSV)
df = df[df['name'].isin(WHITELIST)].copy().reset_index(drop=True)
df['team_cn'] = df['team'].map(TEAM_SHORT).fillna(df['team'])
df['league_cn'] = df['league'].map(LEAGUE_CN)
df['is_star'] = df['name'].isin(STARS)

stars = df[df['is_star']]
rest = df[~df['is_star']]
print(f'总 {len(df)} 人 = 标注 {len(stars)} + 其余 {len(rest)}')

# ---------- 画板 ----------
fig, ax = plt.subplots(figsize=(14, 10), dpi=160)
fig.patch.set_facecolor('#FAFAF7')
ax.set_facecolor('#FAFAF7')

# 中位数分割线
mx_med, my_med = df['cc_p90'].median(), df['int_p90'].median()
ax.axvline(mx_med, color='#C8C8C8', linestyle='--', linewidth=1.0, alpha=0.7, zorder=1)
ax.axhline(my_med, color='#C8C8C8', linestyle='--', linewidth=1.0, alpha=0.7, zorder=1)

# 其余球员（联赛色小点，不标注）
for lg in LEAGUE_CN:
    sub = rest[rest['league'] == lg]
    if len(sub):
        ax.scatter(sub['cc_p90'], sub['int_p90'],
                   s=70, color=LEAGUE_COLOR[lg], edgecolors='none',
                   alpha=0.55, zorder=2)

# 标注球员（联赛色大点 + 深边）
for lg in LEAGUE_CN:
    sub = stars[stars['league'] == lg]
    if len(sub):
        ax.scatter(sub['cc_p90'], sub['int_p90'],
                   s=320, color=LEAGUE_COLOR[lg], edgecolors='#222',
                   linewidths=1.4, alpha=0.95, zorder=3)

# 标注球员标签
texts = []
for _, r in stars.iterrows():
    t = ax.text(r['cc_p90'], r['int_p90'],
                f"{r['name']}\n{r['team_cn']}",
                fontsize=10.5, fontweight='bold', ha='center', va='center', zorder=5,
                bbox=dict(boxstyle='round,pad=0.3', fc='white', ec='#333', lw=0.7, alpha=0.95))
    texts.append(t)

adjust_text(texts, ax=ax,
            arrowprops=dict(arrowstyle='-', color='#555', lw=0.7, alpha=0.75),
            expand=(1.3, 1.5),
            force_text=(1.0, 1.0),
            force_static=(0.6, 0.6),
            min_arrow_len=6,
            max_move=None)

# ---------- 坐标轴（收紧范围，放大差异）----------
ax.set_xlabel('场均创造机会（每 90 分钟）', fontsize=13, fontweight='bold')
ax.set_ylabel('场均防守拦截（每 90 分钟）', fontsize=13, fontweight='bold')
ax.set_xlim(0.25, 4.35)
ax.set_ylim(0.05, 2.15)
ax.grid(True, linestyle=':', linewidth=0.4, color='#E0E0E0', alpha=0.8)
for s in ['top', 'right']:
    ax.spines[s].set_visible(False)
ax.spines['left'].set_color('#999')
ax.spines['bottom'].set_color('#999')

fig.suptitle('五大联赛豪门中场：创造 vs 拦截', fontsize=19, fontweight='bold', y=0.97, color='#222')
fig.text(0.5, 0.92, '2025/26 赛季 · 每 90 分钟 · 60 名豪门核心中场 · 仅标注最受关注的 18 名球星',
         ha='center', fontsize=11, color='#666')

# 图例（横向放图下方）
handles = [mpatches.Patch(color=LEAGUE_COLOR[lg], label=LEAGUE_CN[lg]) for lg in LEAGUE_CN]
handles.append(plt.Line2D([0], [0], color='#C8C8C8', linestyle='--', linewidth=1.0, label='中位数线'))
ax.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.5, -0.09),
          ncol=6, frameon=False, fontsize=10.5, labelspacing=0.8,
          columnspacing=1.8, handletextpad=0.7)

# 右上角"全能型"高亮块
ax.text(4.1, 1.95, '全能型\n创造 + 拦截俱佳', ha='center', va='center',
        fontsize=11, fontweight='bold', color='#B8860B',
        bbox=dict(boxstyle='round,pad=0.55', fc='#FFF8E1', ec='#D4A017', lw=1.2))

fig.text(0.5, -0.04, '数据来源：FotMob · 2025/26 五大联赛 · 口径：每 90 分钟 · 出场 ≥1000 分钟',
         ha='center', fontsize=9, color='#999')

plt.tight_layout(rect=[0, 0.035, 1, 0.90])
plt.savefig('midfielders_stars_scatter.png', dpi=160, facecolor=fig.get_facecolor(), bbox_inches='tight')
print('已保存：midfielders_stars_scatter.png')
