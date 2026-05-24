import json

data = json.loads(open('config/sources.json', encoding='utf-8').read())

eng_tech_ids = ['ap-tech', 'hnrss', 'techcrunch', 'theverge', 'arstechnica']
for src in data['sources']:
    if src['id'] in eng_tech_ids:
        src['enabled'] = False
        print('DISABLED:', src['id'], src['name'])

stats = {'en': 0, 'zh': 0, 'enabled': 0}
for s in data['sources']:
    stats[s.get('lang', '?')] = stats.get(s.get('lang', '?'), 0) + 1
    if s.get('enabled'):
        stats['enabled'] += 1

open('config/sources.json', 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=1))
print('Done. Sources:', len(data['sources']), 'Enabled:', stats['enabled'], '(zh:', stats['zh'], 'en:', stats['en'], ')')
