import json

data = json.loads(open('output/json/2026-05-23.json', encoding='utf-8').read())

print('=== 科技圈 — 中英文对照 ===')
tech = data['categories'].get('tech', {})
for sn, sub in tech.get('subcategories', {}).items():
    print(f'\n[{sn}] ({sub["count"]}条)')
    for item in sub['items'][:5]:
        orig = item.get('title', '')
        zh = item.get('display_title', '')
        src = item.get('source_name', '')
        if item.get('lang') == 'en':
            print(f'  EN: {orig[:60]}')
            print(f'  CN: {zh[:60]} [{src}]')
        else:
            print(f'  {orig[:60]} [{src}]')
        print()
