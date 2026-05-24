import re, sys

content = open('output/html/2026-05-23.html', encoding='utf-8').read()

# 检查关键渲染点
title_match = re.search(r'<h1>(.*?)</h1>', content)
print('Title found:', bool(title_match))

meta_match = re.search(r'class="meta"(.*?)</div>', content, re.DOTALL)
print('Meta found:', bool(meta_match))

total_match = re.search(r'共 (\d+) 条', content)
print('Total count:', total_match.group(1) if total_match else 'NOT FOUND')

cat_ref = content.count('category-section')
print('Category sections:', cat_ref)

news_ref = content.count('news-item')
print('News items:', news_ref)

links = content.count('<a href=')
print('Link tags:', links)

print('Has no-data text:', '没有数据' in content or '暂无数据' in content)

# 看看第 3000-5000 字符之间结构
print()
print('=== HTML 结构快照 (3000-5000) ===')
print(content[3000:5000][:200])
print('...')
print('=== HTML 结构快照 (5000-7000) ===')
print(content[5000:7000][:200])
