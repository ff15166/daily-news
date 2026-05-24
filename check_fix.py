content = open('output/html/2026-05-23.html', encoding='utf-8').read()

# 找第一个有内容的链接
import re
# 找到第一个新闻条目（在CSS样式之后）
idx = content.find('<!--')
if idx < 0: idx = 0
links = re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', content[idx:], re.DOTALL)
real_links = [(u, t.strip()) for u, t in links if t.strip() and not t.strip().startswith('<')]
print('Total links with text:', len(real_links))

if real_links:
    print()
    print('=== 前5条显示正常 ===')
    for i, (url, title) in enumerate(real_links[:5]):
        print(f'  {i+1}. [{title[:50]}]')
        print(f'     {url}')
