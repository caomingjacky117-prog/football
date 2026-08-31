# -*- coding: utf-8 -*-
"""
抓取 11 名顶级中场的 2025/26 赛季六项指标（进球/助攻/传球成功率/抢断/过人/推进）
数据源：FotMob 球员赛季统计端点 /api/data/playerStats
"""
import json, re, requests, time

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0 Safari/537.36'

# 12 名球员（厄德高去重，后加布鲁诺·费尔南德斯）
PLAYERS = [
    ("Jude Bellingham",   1077894, 87, "皇家马德里", "西甲"),
    ("Federico Valverde", 743533,  87, "皇家马德里", "西甲"),
    ("Pedri",             1083323, 87, "巴塞罗那",   "西甲"),
    ("Dominik Szoboszlai",846005,  47, "利物浦",     "英超"),
    ("Rodri",             675088,  47, "曼城",       "英超"),
    ("Declan Rice",       654096,  47, "阿森纳",     "英超"),
    ("Enzo Fernández",    1137705, 47, "切尔西",     "英超"),
    ("Bruno Fernandes",   422685,  47, "曼联",       "英超"),
    ("Martin Ødegaard",   534670,  47, "阿森纳",     "英超"),
    ("Florian Wirtz",     1152455, 47, "利物浦",     "英超"),
    ("Vitinha",           1061249, 53, "巴黎圣日耳曼","法甲"),
    ("João Neves",        1342757, 53, "巴黎圣日耳曼","法甲"),
]

# 需要提取的指标：localizedTitleId -> 中文名
METRICS = [
    ("goals",                          "进球"),
    ("assists",                        "助攻"),
    ("successful_passes_accuracy",     "传球成功率"),
    ("matchstats.headers.tackles",     "抢断"),
    ("dribbles_succeeded",             "过人"),
    ("long_balls_accurate",            "推进"),   # 准确长传作为向前推进的代理指标
]

def get_json(url):
    r = requests.get(url, headers={'User-Agent': UA, 'Accept': 'application/json'}, timeout=30)
    r.raise_for_status()
    return r.json()

def resolve_entry(player_id, target_tournament):
    """从 playerData 的 statSeasons 里找 2025/2026 赛季且对应联赛的 entryId"""
    d = get_json(f'https://www.fotmob.com/api/data/playerData?id={player_id}')
    for s in d.get('statSeasons', []):
        if s.get('seasonName') != '2025/2026':
            continue
        for t in s.get('tournaments', []):
            if t.get('tournamentId') == target_tournament:
                return t.get('entryId'), t.get('tournamentId')
    return None, None

def extract_stats(d):
    """从 statsSection 提取指标 -> {中文名: (总值, per90, 百分位per90)}"""
    out = {}
    ss = d.get('statsSection') or {}
    for grp in ss.get('items', []):
        for it in grp.get('items', []):
            lid = it.get('localizedTitleId')
            for key, cn in METRICS:
                if lid == key:
                    out[cn] = {
                        'total': it.get('statValue'),
                        'per90': it.get('per90'),
                        'pct90': it.get('percentileRankPer90'),
                    }
    return out

rows = []
for name, pid, tid, team_cn, league_cn in PLAYERS:
    entry, t = resolve_entry(pid, tid)
    if not entry:
        print(f'[WARN] {name}: 未找到 2025/26 联赛 entryId')
        continue
    url = f'https://www.fotmob.com/api/data/playerStats?playerId={pid}&seasonId={entry}&tournamentId={t}'
    d = get_json(url)
    stats = extract_stats(d)
    row = {'球员': name, '球队': team_cn, '联赛': league_cn, 'player_id': pid}
    for cn in [m[1] for m in METRICS]:
        s = stats.get(cn, {})
        row[f'{cn}_总值'] = s.get('total')
        row[f'{cn}_per90'] = s.get('per90')
        row[f'{cn}_百分位'] = s.get('pct90')
    rows.append(row)
    # 打印校验
    print(f"{name:20} 球队={team_cn:8} entryId={entry}")
    for cn in [m[1] for m in METRICS]:
        s = stats.get(cn, {})
        print(f"    {cn:8} 总值={s.get('total')}  per90={s.get('per90')}  百分位={s.get('pct90')}")
    time.sleep(0.3)

import pandas as pd
df = pd.DataFrame(rows)
df.to_csv('radar_midfielders.csv', index=False, encoding='utf-8-sig')
print('\n已保存 radar_midfielders.csv, 共', len(df), '人')
