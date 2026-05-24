import json

data = json.loads(open('output/json/2026-05-23.json', encoding='utf-8').read())

print('=== 科技圈 中文展示效果 ===')
tech = data['categories'].get('tech', {})
for sn, sub in tech.get('subcategories', {}).items():
    print(f'\n[{sn}] ({sub["count"]}条)')
    for item in sub['items'][:5]:
        title = item.get('display_title', item.get('title', ''))
        src = item.get('source_name', '')
        lang = item.get('lang', '')
        tag = '(EN)' if lang == 'en' else ''
        print(f'  {title[:60]} [{src}]{tag}')
