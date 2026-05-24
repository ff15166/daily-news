import json
data = json.loads(open('output/json/2026-05-23.json', encoding='utf-8').read())

# 看第一条新闻的字段
for ck, cat in data['categories'].items():
    for sn, sub in cat['subcategories'].items():
        item = sub['items'][0]
        print('Keys:', list(item.keys()))
        print('title:', repr(item.get('title', '')[:50]))
        print('display_title:', repr(item.get('display_title', 'NOT_FOUND')))
        print('url:', item.get('url', ''))
        print('title_zh:', repr(item.get('title_zh', 'NOT_FOUND')))
        print('source_name:', item.get('source_name', ''))
        print('lang:', item.get('lang', ''))
        print('is_translated:', item.get('is_translated', ''))
        print()
        break
    break
