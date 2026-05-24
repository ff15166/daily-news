import json

data = json.loads(open('config/settings.json', encoding='utf-8').read())
data['concurrency']['request_timeout_sec_rsshub'] = 15
open('config/settings.json', 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=1))
print('Timeout set to 15s')
