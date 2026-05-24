content = open('output/html/2026-05-23.html', encoding='utf-8').read()

# 找第一个新闻条目
idx = content.find('news-title')
if idx > 0:
    print('=== 第一个新闻条目标签开始 ===')
    print(content[idx:idx+600])
else:
    print('NO news-title found in HTML')

# 找第一个a标签（标题链接）
idx2 = content.find('<a href=')
if idx2 > 0:
    print()
    print('=== 第一个链接 ===')
    print(content[idx2:idx2+300])
else:
    print('NO links found')
