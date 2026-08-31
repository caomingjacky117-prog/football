# -*- coding: utf-8 -*-
"""筛选 E(场均创造机会)+F(场均拦截) 综合双高 Top50，生成新榜单文档"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

df = pd.read_csv("midfielders_2025_26_zh.csv")

# 两列各自 z-score 标准化，避免创造机会(0.4~4.0)数值范围压制拦截(0.2~1.9)
cc_mean, cc_std = df["场均创造机会"].mean(), df["场均创造机会"].std()
it_mean, it_std = df["场均拦截"].mean(), df["场均拦截"].std()
df["创造分"] = (df["场均创造机会"] - cc_mean) / cc_std
df["拦截分"] = (df["场均拦截"] - it_mean) / it_std
df["综合得分"] = (df["创造分"] + df["拦截分"]).round(3)

# 位置类型映射（复用）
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

top = df.nlargest(50, "综合得分").reset_index(drop=True)
top.insert(0, "排名", range(1, len(top) + 1))

COLS = ["排名", "球员", "联赛", "球队", "位置类型", "场均创造机会", "场均拦截", "综合得分"]

# ---------- 生成 Excel ----------
wb = Workbook()
ws = wb.active
ws.title = "综合双高Top50"

thin = Side(style="thin", color="D9D9D9")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

# 标题行
ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(COLS))
t = ws.cell(row=1, column=1,
            value="五大联赛中场 · 综合双高 Top50（场均创造机会 + 场均拦截，z-score 标准化求和）")
t.fill = PatternFill("solid", fgColor="2F2F2F")
t.font = Font(name="PingFang SC", size=13, bold=True, color="FFFFFF")
t.alignment = Alignment(horizontal="left", vertical="center", indent=1)
ws.row_dimensions[1].height = 28

# 表头
header_fill = PatternFill("solid", fgColor="4A4A4A")
for j, col in enumerate(COLS, 1):
    c = ws.cell(row=2, column=j, value=col)
    c.fill = header_fill
    c.font = Font(name="PingFang SC", size=11, bold=True, color="FFFFFF")
    c.alignment = Alignment(horizontal="center", vertical="center")
    c.border = border
ws.row_dimensions[2].height = 20

# 数据行
gold_fill = PatternFill("solid", fgColor="FFF3D6")   # 前10 高亮
for i, (_, r) in enumerate(top.iterrows(), start=3):
    vals = [r["排名"], r["球员"], r["联赛"], r["球队"], r["位置类型"],
            round(r["场均创造机会"], 2), round(r["场均拦截"], 2), r["综合得分"]]
    for j, v in enumerate(vals, 1):
        c = ws.cell(row=i, column=j, value=v)
        c.border = border
        c.font = Font(name="PingFang SC", size=10)
        if j in (1, 6, 7, 8):
            c.alignment = Alignment(horizontal="center")
        elif j == 2:
            c.alignment = Alignment(horizontal="left", indent=1)
        else:
            c.alignment = Alignment(horizontal="center")
        if r["排名"] <= 10:
            c.fill = gold_fill
    ws.cell(row=i, column=6).number_format = "0.00"
    ws.cell(row=i, column=7).number_format = "0.00"

widths = [6, 20, 9, 14, 9, 12, 10, 10]
for j, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(j)].width = w
ws.freeze_panes = "A3"

out = "中场综合双高Top50.xlsx"
wb.save(out)

# ---------- 打印预览 ----------
print("已生成:", out)
print()
print("Top 20 预览（综合得分 = 创造z + 拦截z）:")
print(top[["排名", "球员", "联赛", "球队", "场均创造机会", "场均拦截", "综合得分"]]
      .head(20).to_string(index=False))
print()
print("末尾 5 名:")
print(top[["排名", "球员", "联赛", "球队", "场均创造机会", "场均拦截", "综合得分"]]
      .tail(5).to_string(index=False))
