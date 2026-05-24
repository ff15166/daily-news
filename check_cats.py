import json, re

data = json.loads(open('output/json/2026-05-23.json', encoding='utf-8').read())

print('=== 分类展示情况 ===')
all_subs = {
    'international': ['综合国际','亚太地区','欧美动态'],
    'domestic': ['时政要闻','社会民生'],
    'policy': ['国内政策','国际政策','央行政策'],
    'stock': ['A股市场','美股市场','港股市场','全球市场','研报速递'],
    'tech': ['科技资讯','开发者','AI / 人工智能','科学前沿','数码产品'],
}

for ck, subs in all_subs.items():
    cat = data['categories'].get(ck)
    if not cat:
        print(f'[ERROR] {ck} missing!')
        continue
    print(f'\n{cat["label"]}: {cat["total_count"]}条')
    for sn in subs:
        sub = cat['subcategories'].get(sn)
        if sub:
            count = sub['count']
            items = sub['items']
            if count > 0:
                # 检查日期标注
                sample = items[0]
                dt = sample.get('display_date', '')
                tm = sample.get('display_time', '')
                freshness = sample.get('freshness_tier', '?')
                print(f'  [OK] {sn}: {count}条 (示例: {freshness} {dt} {tm})')
            else:
                print(f'  [EMPTY] {sn}: 0条 (显示暂无)')
        else:
            print(f'  [MISSING] {sn}')

# 检查HTML空子分类提示
html = open('output/html/2026-05-23.html', encoding='utf-8').read()
empty_count = html.count('暂无当天新闻')
print(f'\nHTML中 "暂无当天新闻" 提示数: {empty_count}')
link_count = html.count('<a href=')
print(f'HTML中链接数: {link_count}')
