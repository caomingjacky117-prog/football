# -*- coding: utf-8 -*-
"""按「联赛 → 俱乐部」分层整理中场数据，生成带分组样式的 Excel"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

df = pd.read_csv("midfielders_2025_26_zh.csv")

# 数据源中部分球员缺球队信息（多为赛季中转会/自由球员），统一标记，避免 Excel 显示为 0
df["球队"] = df["球队"].fillna("未标注球队")

# 联赛固定顺序 + 配色（沿用图表配色）
LEAGUE_ORDER = ["英超", "西甲", "德甲", "意甲", "法甲"]
LEAGUE_COLOR = {
    "英超": "3D195B", "西甲": "EE8707", "德甲": "D20515",
    "意甲": "008FD7", "法甲": "1D3C8E",
}

# 位置码 → 中文类型
def pos_cn(code):
    if 64 <= code <= 66:
        return "后腰"
    if 68 <= code <= 71:
        return "中前卫"
    if 72 <= code <= 75 or 86 <= code <= 88:
        return "前腰"
    if 76 <= code <= 79 or 82 <= code <= 85:
        return "边前卫"
    return "中场"

df["位置类型"] = df["位置"].apply(pos_cn)

# 数值取整（原始是 0.6/4.0 之类的浮点）
for c in ["场均拦截", "场均创造机会"]:
    df[c] = df[c].round(2)

# 明细列顺序
DETAIL_COLS = ["球员", "球队", "位置类型", "场均创造机会", "场均拦截", "出场分钟"]

thin = Side(style="thin", color="D0D0D0")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()

# ---------- Sheet 1：总览 ----------
ws = wb.active
ws.title = "总览"
overview_cols = ["球员", "联赛", "球队", "位置类型", "场均创造机会", "场均拦截",
                 "创造机会总数", "拦截总数", "出场分钟", "球员ID"]
df_overview = df.copy()
df_overview["联赛序号"] = df_overview["联赛"].map({lg: i for i, lg in enumerate(LEAGUE_ORDER)})
df_overview = df_overview.sort_values(["联赛序号", "球队", "场均创造机会"],
                                      ascending=[True, True, False]).drop(columns="联赛序号")

# 表头
header_fill = PatternFill("solid", fgColor="2F2F2F")
header_font = Font(name="PingFang SC", size=11, bold=True, color="FFFFFF")
for j, col in enumerate(overview_cols, 1):
    c = ws.cell(row=1, column=j, value=col)
    c.fill = header_fill
    c.font = header_font
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border = border
ws.row_dimensions[1].height = 22

# 数据行
league_fills = {}
for lg in LEAGUE_ORDER:
    league_fills[lg] = PatternFill("solid", fgColor=LEAGUE_COLOR[lg])

for i, (_, r) in enumerate(df_overview.iterrows(), start=2):
    ws.cell(row=i, column=1, value=r["球员"])
    ws.cell(row=i, column=2, value=r["联赛"])
    ws.cell(row=i, column=3, value=r["球队"])
    ws.cell(row=i, column=4, value=r["位置类型"])
    ws.cell(row=i, column=5, value=r["场均创造机会"])
    ws.cell(row=i, column=6, value=r["场均拦截"])
    ws.cell(row=i, column=7, value=r["创造机会总数"])
    ws.cell(row=i, column=8, value=r["拦截总数"])
    ws.cell(row=i, column=9, value=r["出场分钟"])
    ws.cell(row=i, column=10, value=r["球员ID"])
    for j in range(1, 11):
        cell = ws.cell(row=i, column=j)
        cell.border = border
        cell.font = Font(name="PingFang SC", size=10)
        if j in (5, 6):
            cell.number_format = "0.00"
            cell.alignment = Alignment(horizontal="center")
        elif j == 1:
            cell.alignment = Alignment(horizontal="left")
        else:
            cell.alignment = Alignment(horizontal="center")
    # 联赛列着色
    lg_cell = ws.cell(row=i, column=2)
    lg_cell.fill = league_fills[r["联赛"]]
    lg_cell.font = Font(name="PingFang SC", size=10, bold=True, color="FFFFFF")

# 列宽
overview_widths = [20, 9, 14, 9, 11, 9, 11, 9, 9, 10]
for j, w in enumerate(overview_widths, 1):
    ws.column_dimensions[get_column_letter(j)].width = w
ws.freeze_panes = "A2"
ws.auto_filter.ref = f"A1:J{len(df_overview) + 1}"

# ---------- 每个联赛一个 sheet ----------
for lg in LEAGUE_ORDER:
    sub = df[df["联赛"] == lg].copy()
    sub = sub.sort_values(["球队", "场均创造机会"], ascending=[True, False])

    wsl = wb.create_sheet(title=lg)
    base = LEAGUE_COLOR[lg]

    # 大标题行
    wsl.merge_cells(start_row=1, start_column=1, end_row=1, end_column=6)
    t = wsl.cell(row=1, column=1, value=f"{lg} · 中场球员（{len(sub)} 人，{sub['球队'].nunique()} 支俱乐部）")
    t.fill = PatternFill("solid", fgColor=base)
    t.font = Font(name="PingFang SC", size=14, bold=True, color="FFFFFF")
    t.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    wsl.row_dimensions[1].height = 30

    # 表头行
    for j, col in enumerate(DETAIL_COLS, 1):
        c = wsl.cell(row=2, column=j, value=col)
        c.fill = PatternFill("solid", fgColor="2F2F2F")
        c.font = Font(name="PingFang SC", size=11, bold=True, color="FFFFFF")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = border
    wsl.row_dimensions[2].height = 20

    group_fill = PatternFill("solid", fgColor="F2F2F2")
    row = 3
    for team, grp in sub.groupby("球队", sort=False):
        # 俱乐部标题行
        wsl.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        tc = wsl.cell(row=row, column=1,
                      value=f"■ {team}   （{len(grp)} 人 · 场均创造 {grp['场均创造机会'].mean():.2f} · 场均拦截 {grp['场均拦截'].mean():.2f}）")
        tc.fill = group_fill
        tc.font = Font(name="PingFang SC", size=11, bold=True, color=base)
        tc.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        for j in range(1, 7):
            wsl.cell(row=row, column=j).border = border
            wsl.cell(row=row, column=j).fill = group_fill
        row += 1

        # 球员明细行
        for _, r in grp.iterrows():
            vals = [r["球员"], r["球队"], r["位置类型"], r["场均创造机会"], r["场均拦截"], r["出场分钟"]]
            for j, v in enumerate(vals, 1):
                c = wsl.cell(row=row, column=j, value=v)
                c.border = border
                c.font = Font(name="PingFang SC", size=10)
                if j in (4, 5):
                    c.number_format = "0.00"
                    c.alignment = Alignment(horizontal="center")
                elif j == 1:
                    c.alignment = Alignment(horizontal="left", indent=1)
                else:
                    c.alignment = Alignment(horizontal="center")
            row += 1

    # 列宽 + 冻结
    for j, w in enumerate([20, 14, 9, 11, 9, 9], 1):
        wsl.column_dimensions[get_column_letter(j)].width = w
    wsl.freeze_panes = "A3"

out = "midfielders_2025_26_整理.xlsx"
wb.save(out)

# 打印摘要
print("已生成:", out)
print()
print("=== 各联赛俱乐部数 & 人数 ===")
for lg in LEAGUE_ORDER:
    s = df[df["联赛"] == lg]
    print(f"{lg}: {s['球队'].nunique()} 队 / {len(s)} 人")
print()
print("=== 各联赛场均创造/拦截均值 ===")
print(df.groupby("联赛").agg(场均创造=("场均创造机会", "mean"),
                            场均拦截=("场均拦截", "mean")).round(2).to_string())
