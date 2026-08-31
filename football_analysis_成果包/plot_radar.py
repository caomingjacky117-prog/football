# -*- coding: utf-8 -*-
"""
12 名顶级中场 2025/26 赛季六边形雷达图（满分 100 分制）
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec

plt.rcParams['font.sans-serif'] = ['PingFang SC', 'Hiragino Sans GB', 'Heiti SC', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

df = pd.read_csv('radar_midfielders.csv')

METRICS = ['进球', '助攻', '传球成功率', '抢断', '过人', '推进']
RAW = {
    '进球': '进球_per90', '助攻': '助攻_per90', '传球成功率': '传球成功率_per90',
    '抢断': '抢断_per90', '过人': '过人_per90', '推进': '推进_per90',
}

# 满分基准：达到该值 = 100 分（传球成功率直接用百分数计分）
SCORE_BASE = {
    '进球': 0.40,          # 0.40 球/90 = 满分
    '助攻': 0.50,          # 0.50 助攻/90 = 满分
    '传球成功率': None,     # 特殊：100% = 满分，直接取百分比数值
    '抢断': 3.00,          # 3.00 抢断/90 = 满分
    '过人': 2.00,          # 2.00 过人/90 = 满分
    '推进': 7.50,          # 7.50 长传/90 = 满分
}

def score_of(m, v):
    """把原始 per90 值换算成 0–100 分（满分 100）"""
    if pd.isna(v):
        return 0.0
    v = float(v)
    if SCORE_BASE[m] is None:          # 传球成功率：已是百分数
        return float(np.clip(v, 0, 100))
    return float(np.clip(v / SCORE_BASE[m] * 100, 0, 100))

LEAGUE_COLOR = {'西甲': '#EE8707', '英超': '#3D195B', '法甲': '#1D3C8E'}

order = [
    ('Jude Bellingham',    '皇家马德里',  '西甲'),
    ('Federico Valverde',  '皇家马德里',  '西甲'),
    ('Pedri',              '巴塞罗那',    '西甲'),
    ('Dominik Szoboszlai', '利物浦',      '英超'),
    ('Rodri',              '曼城',        '英超'),
    ('Declan Rice',        '阿森纳',      '英超'),
    ('Enzo Fernández',     '切尔西',      '英超'),
    ('Bruno Fernandes',    '曼联',        '英超'),
    ('Martin Ødegaard',    '阿森纳',      '英超'),
    ('Florian Wirtz',      '利物浦',      '英超'),
    ('Vitinha',            '巴黎圣日耳曼','法甲'),
    ('João Neves',         '巴黎圣日耳曼','法甲'),
]

N = len(METRICS)
angles = np.linspace(0, 2*np.pi, N, endpoint=False).tolist()
angles += angles[:1]

# 3 行 × 4 列放 12 名球员，最底部一行通栏放评分口径
fig = plt.figure(figsize=(20.5, 25.0), facecolor='#FAFAF7')
gs = fig.add_gridspec(4, 4, hspace=0.60, wspace=0.40,
                      left=0.03, right=0.97, top=0.918, bottom=0.02,
                      height_ratios=[1, 1, 1, 0.42])

fig.suptitle('2025/26 赛季 · 顶级中场六维能力雷达图', fontsize=26, color='#1A1A1A',
             fontweight='bold', y=0.99)
fig.text(0.5, 0.97, '样本：12 名五大联赛核心中场 · 统一 0–100 分制（满分 100）· 面积越大 = 绝对能力越强',
         ha='center', fontsize=12, color='#666666')

fig_handles = [mpatches.Patch(color=LEAGUE_COLOR[l], label=l) for l in ['西甲', '英超', '法甲']]
fig.legend(handles=fig_handles, loc='upper center', bbox_to_anchor=(0.5, 0.957),
           ncol=3, fontsize=13, frameon=False, handlelength=1.4, handleheight=1.4,
           columnspacing=2.5)

def draw_radar(ax, idx, color):
    vals = [score_of(m, df.iloc[idx][RAW[m]]) for m in METRICS]
    vals += vals[:1]
    ax.plot(angles, vals, color=color, linewidth=2.2, zorder=3)
    ax.fill(angles, vals, color=color, alpha=0.22, zorder=2)
    ax.scatter(angles[:-1], vals[:-1], color=color, s=42, zorder=4,
               edgecolor='white', linewidth=1.0)
    ax.set_theta_offset(np.pi/2)
    ax.set_theta_direction(-1)
    ax.set_ylim(0, 100)
    # 顶点标签：指标名 + 得分（0–100）
    labels = [f"{m}\n{round(score_of(m, df.iloc[idx][RAW[m]]))}" for m in METRICS]
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, fontsize=10.5, color='#222222')
    ax.set_yticks([25, 50, 75, 100])
    ax.set_yticklabels(['25', '50', '75', '100'], fontsize=7.5, color='#BBBBBB')
    ax.tick_params(axis='y', colors='#CCCCCC', labelsize=7.5, pad=-16)
    ax.tick_params(axis='x', colors='#222222', labelsize=10.5, pad=12)
    ax.spines['polar'].set_color('#CCCCCC')
    ax.spines['polar'].set_linewidth(0.8)
    ax.grid(color='#E2E2E2', linewidth=0.7)
    ax.set_facecolor('#FFFFFF')

for i, (name, team, league) in enumerate(order):
    row = df[df['球员'] == name]
    if row.empty: continue
    idx = row.index[0]
    color = LEAGUE_COLOR[league]
    ax = fig.add_subplot(gs[i // 4, i % 4], projection='polar')
    draw_radar(ax, idx, color)
    ax.set_title(f"{name}\n{team}", fontsize=13.5, color='#1A1A1A', pad=24, fontweight='bold')

axl = fig.add_subplot(gs[3, :])
axl.axis('off')
note = ('评分口径：六维统一 0–100 分，顶点旁数字 = 得分（满分 100）。'
        '满分基准：进球 0.40 球/90 · 助攻 0.50 次/90 · 抢断 3.00 次/90 · 过人 2.00 次/90 · 推进 7.50 长传/90；'
        '传球成功率直接按百分比计分（100% = 满分）。'
        '「推进」 = 准确长传/90（FotMob 无 progressive 字段，作向前出球代理指标）。'
        '数据来源：FotMob 2025/26 联赛')
axl.text(0.5, 0.5, note, ha='center', va='center', fontsize=11, color='#555555',
         transform=axl.transAxes)

plt.savefig('midfielders_radar.png', dpi=150, facecolor='#FAFAF7', bbox_inches='tight')
print('已生成 midfielders_radar.png')
