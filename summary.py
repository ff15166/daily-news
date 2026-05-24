import json, sys

data = json.loads(open('output/json/2026-05-23.json', encoding='utf-8').read())
print('=== 每日新闻速览 2026年5月23日 ===')
print(f'总条数: {data["total_count"]}')
print(f'来源: {data["sources_count"]}')
print()

cats = ['international','domestic','policy','stock','tech']
labels = {
    'international': '[国际新闻]', 'domestic': '[国内新闻]',
    'policy': '[重大政策]', 'stock': '[股市动态]', 'tech': '[科技圈]'
}
for ck in cats:
    cat = data['categories'].get(ck)
    if cat:
        print(f'{labels.get(ck, ck)}: {cat["total_count"]}条')
        for sn, sub in cat['subcategories'].items():
            print(f'   - {sn}: {sub["count"]}条')

print()
print('热门标签 Top 5:')
for t in data['top_tags'][:5]:
    print(f'  #{t["tag"]} ({t["count"]})')

print()
print('实时热搜 Top 5:')
for h in data['hot_search'][:5]:
    print(f'  {h["title"]}')
