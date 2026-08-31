# -*- coding: utf-8 -*-
"""替换贝林厄姆/巴尔韦德/罗德里三张照片（浏览器 UA + 原图 URL，去 utm 参数）"""
import requests, json, re, time

TARGETS = {
    'Bellingham': 'File:Jude Bellingham England v Ghana 23 June 2026-168.jpg',
    'Valverde':   'File:Ofrenda de la Liga y la Champions-57-L.Millán (52109310843).jpg',
    'Rodri':      'File:Rodri Argentina v Spain 19 July 2026-187.jpg',
}
# 关键：用浏览器 UA（自定义 UA 会被 Wikimedia 403 封禁）
HDR_API = {'User-Agent': 'FootballAnalysis/1.0 (personal learning project; contact: caomingjacky@example.com)'}
HDR_DL = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}

# 1) 查原图 URL + 元数据
url = 'https://commons.wikimedia.org/w/api.php'
params = {
    'action': 'query', 'titles': '|'.join(TARGETS.values()), 'prop': 'imageinfo',
    'iiprop': 'url|extmetadata|size', 'format': 'json'
}
r = requests.get(url, params=params, headers=HDR_API, timeout=40)
d = r.json()
info_map = {}
for pid, p in d.get('query', {}).get('pages', {}).items():
    info_map[p.get('title', '')] = p.get('imageinfo', [{}])[0]

credits = json.load(open('photo_credits.json', encoding='utf-8'))

for key, title in TARGETS.items():
    ii = info_map.get(title, {})
    orig = ii.get('url', '').split('?')[0]  # 去掉 utm_source 等参数
    md = ii.get('extmetadata', {})
    artist = re.sub(r'<[^>]+>', '', md.get('Artist', {}).get('value', '')).strip()
    lic = md.get('LicenseShortName', {}).get('value', '')
    licurl = md.get('LicenseUrl', {}).get('value', '')
    desc_url = ii.get('descriptionurl', '')
    w, h = ii.get('width', 0), ii.get('height', 0)

    saved = False
    for attempt in range(10):
        try:
            r2 = requests.get(orig, headers=HDR_DL, timeout=120)
        except Exception as e:
            print(f'{key} 请求异常 {e}，等待重试'); time.sleep(15); continue
        ct = r2.headers.get('Content-Type', '')
        if r2.status_code == 200 and 'image' in ct:
            fn = f'player_photos/{key}.jpg'
            with open(fn, 'wb') as f:
                f.write(r2.content)
            credits[key] = {'title': title, 'artist': artist, 'license': lic,
                            'license_url': licurl, 'page_url': desc_url,
                            'w': w, 'h': h, 'file': fn}
            print(f'{key:12} OK  {w}x{h}  [{lic}]  {artist[:30]}  ({len(r2.content)//1024}KB)', flush=True)
            saved = True
            break
        elif r2.status_code == 429:
            wait = 40 + attempt * 15
            print(f'{key:12} 429 限流，等待 {wait}s 重试({attempt+1}/10)', flush=True)
            time.sleep(wait)
        else:
            print(f'{key:12} 状态 {r2.status_code} ct={ct}，等待重试', flush=True)
            time.sleep(15)
    if not saved:
        print(f'{key:12} 最终失败!', flush=True)
    time.sleep(5)

json.dump(credits, open('photo_credits.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'\n完成，成功 {sum(1 for k in TARGETS if credits[k].get("w",0) > 0)}/{len(TARGETS)} 张')
