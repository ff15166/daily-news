import json

data = json.loads(open('config/settings.json', encoding='utf-8').read())
data['concurrency']['request_timeout_sec_rsshub'] = 10
data['concurrency']['max_retries'] = 0  # 不重试，失败就跳过
open('config/settings.json', 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=1))
print('Settings updated')
