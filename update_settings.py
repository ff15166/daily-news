import json

data = json.loads(open('config/settings.json', encoding='utf-8').read())
data['concurrency']['max_concurrent'] = 20
data['concurrency']['per_domain_delay_sec'] = 0.1
data['concurrency']['request_timeout_sec'] = 8
data['concurrency']['request_timeout_sec_rsshub'] = 5
data['concurrency']['max_retries'] = 1
open('config/settings.json', 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=1))
print('Settings updated')
