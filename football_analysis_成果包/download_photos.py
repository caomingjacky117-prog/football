# -*- coding: utf-8 -*-
"""下载 12 名球员高清照片（Wikimedia Commons），带限流退避重试"""
import requests, json, os, re, time

PHOTOS = {
    'Bellingham': 'File:Jude Bellingham England v Ghana 23 June 2026-061.jpg',
    'Valverde':   'File:URUGUAY 5 – PANAMÁ 0 - 220611-7104-jikatu (Federico Valverde).jpg',
    'Pedri':      'File:Pedri Argentina v Spain 19 July 2026-191.jpg',
    'Szoboszlai': 'File:Dominik Szoboszlai 04012026 (1).jpg',
    'Rodri':      'File:Celebrando ganar la Copa Mundial de Fútbol de 2026. Rodri Hernández en Madrid.jpg',
    'Rice':       'File:Declan Rice England v Ghana 23 June 2026-143.jpg',
    'Enzo':       'File:Enzo Fernandez Argentina v Spain 19 July 2026-050.jpg',
    'Bruno':      'File:Bruno Fernandes Croatia v Portugal 2 July 2026-081.jpg',
    'Odegaard':   'File:Martin Odegaard Morocco v Norway 7 June 2026-134.jpg',
    'Wirtz':      'File:Florian Wirtz Ecuador v Germany 25 June 2026-006.jpg',
    'Vitinha':    'File:Vitinha USMNT v Portugal Mar 31 2026-50 (cropped).jpg',
    'Neves':      'File:Joao Neves Croatia v Portugal 2 July 2026-102.jpg',
}
HDR = {'User-Agent': 'FootballAnalysis/1.0 (personal learning project)'}

# 1) 先查 imageinfo（含缩略图 URL）
url = 'https://commons.wikimedia.org/w/api.php'
params = {
    'action': 'query', 'titles': '|'.join(PHOTOS.values()), 'prop': 'imageinfo',
    'iiprop': 'url|extmetadata|size', 'iiurlwidth': '1200', 'format': 'json'
}
r = requests.get(url, params=params, headers=HDR, timeout=40)
d = r.json()
info_map = {}
for pid, p in d.get('query', {}).get('pages', {}).items():
    info_map[p.get('title', '')] = p.get('imageinfo', [{}])[0]

credits = {}
for key, title in PHOTOS.items():
    ii = info_map.get(title, {})
    thumb = ii.get('thumburl')
    md = ii.get('extmetadata', {})
    artist = re.sub(r'<[^>]+>', '', md.get('Artist', {}).get('value', '')).strip()
    lic = md.get('LicenseShortName', {}).get('value', '')
    licurl = md.get('LicenseUrl', {}).get('value', '')
    desc_url = ii.get('descriptionurl', '')
    w, h = ii.get('width', 0), ii.get('height', 0)

    saved = False
    for attempt in range(6):
        try:
            r2 = requests.get(thumb, headers=HDR, timeout=90)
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
            print(f'{key:12} OK  {w}x{h}  [{lic}]  {artist[:30]}')
            saved = True
            break
        elif r2.status_code == 429:
            wait = 20 + attempt * 10
            print(f'{key:12} 429 限流，等待 {wait}s 重试({attempt+1}/6)')
            time.sleep(wait)
        else:
            print(f'{key:12} 状态 {r2.status_code} ct={ct}，等待重试')
            time.sleep(8)
    if not saved:
        print(f'{key:12} 最终失败!')
    time.sleep(4)

json.dump(credits, open('photo_credits.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(f'\n完成，成功 {len(credits)}/{len(PHOTOS)} 张')
