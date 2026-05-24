import json

data = json.loads(open('config/sources.json', encoding='utf-8').read())
data['rsshub_base'] = 'http://localhost:1200'
data['rsshub_fallbacks'] = ['https://rsshub.rssforever.com', 'https://rsshub.app']

# 重置之前拉黑的源
for src in data['sources']:
    hid = src['id']
    if hid in ('36kr-feed', 'nature-research'):
        src['enabled'] = True

# 重新启用英文科技源
eng_tech_ids = ['ap-tech', 'hnrss', 'techcrunch', 'theverge', 'arstechnica']
for src in data['sources']:
    if src['id'] in eng_tech_ids:
        src['enabled'] = True

open('config/sources.json', 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=1))
print('Updated. RSSHub base: localhost:1200')
stats = sum(1 for s in data['sources'] if s.get('enabled'))
print('Enabled sources:', stats, '/', len(data['sources']))
