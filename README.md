# 📰 每日新闻速览

自动化每日新闻聚合程序，覆盖 **5 大分类、18 小分类**，从 **40+ 个信息源** 采集最新内容，
生成可离线浏览的 HTML/Markdown 页面，支持多渠道推送。

## ✨ 新特性（v4.1）

- **增量更新** — 白天每2小时增量抓取追加，随时查看最新新闻
- **热点趋势** — 跨天标签频率对比，输出"🔥 今日热词上升榜"
- **多渠道通知** — 邮件 + Telegram（可扩展其他渠道）
- **热搜补充** — 百度/微博/知乎实时热搜
- **HTML 搜索** — 按标题/标签/来源关键字搜索
- **深色模式** — 跟随系统 + 手动切换 + Ctrl+D 快捷键
- **翻译缓存** — 避免重复 LLM 调用

## 环境要求

- Python 3.11+
- Windows / Linux / macOS

## 快速开始

### 1. 安装依赖

```bash
cd D:\OpenClaw\Mimo\news
pip install -r requirements.txt
```

### 2. 配置

编辑 `config/settings.json`：

- `output_dir`: 输出目录（默认 `D:\OpenClaw\Mimo\news\output`）
- `notification.email.smtp_user`: 你的 QQ 邮箱
- `notification.email.smtp_password`: QQ 邮箱授权码

### 3. 获取 QQ 邮箱 SMTP 授权码

1. 登录 QQ 邮箱 → 设置 → 账户
2. 开启 SMTP 服务
3. 生成授权码，填入 `settings.json`

### 4. 试运行

```bash
python main.py --dry-run
```

### 5. 正式运行

```bash
python main.py
```

### 6. 增量模式（白天多次追加）

```bash
python main.py --incremental
```

输出文件：
- `D:\OpenClaw\Mimo\news\output\html\2026-05-12.html`
- `D:\OpenClaw\Mimo\news\output\md\2026-05-12.md`
- `D:\OpenClaw\Mimo\news\output\json\2026-05-12.json`

### 7. 设置定时任务

#### Windows 任务计划（每晚 22:00）

```powershell
# 保存为 run_daily_news.bat
@echo off
cd /d D:\OpenClaw\Mimo\news
python main.py >> D:\OpenClaw\Mimo\news\logs\cron.log 2>&1

# 创建定时任务
$action = New-ScheduledTaskAction -Execute "D:\OpenClaw\Mimo\news\run_daily_news.bat"
$trigger = New-ScheduledTaskTrigger -Daily -At 22:00
Register-ScheduledTask -TaskName "DailyNews" -Action $action -Trigger $trigger -Description "每日新闻速览"
```

#### Linux/Mac Cron（每天早上 8:00）

```bash
0 8 * * * cd /path/to/daily-news && python main.py >> logs/cron.log 2>&1
```

## 项目结构

```
daily-news/
├── config/
│   ├── sources.json      # 新闻源配置（40+ RSS 源）
│   ├── settings.json     # 运行参数
│   └── tag_rules.json    # 标签提取规则（25+ 类别）
├── src/
│   ├── fetchers/         # RSS 采集器
│   ├── parsers/          # Feed 解析 + 翻译
│   ├── core/             # 去重、标签、新鲜度、聚合、趋势
│   ├── storage/          # JSON 原子存储
│   ├── renderer/         # HTML + Markdown 渲染
│   ├── notifier/         # 多渠道通知
│   ├── enhancers/        # 增量更新、热搜补充
│   └── utils/            # 日志、健康检查
├── output/               # 输出目录
├── logs/                 # 日志文件
├── main.py               # 入口
├── requirements.txt      # 依赖
├── .gitignore
└── README.md
```

## 分类体系

| 分类 | 涵盖内容 |
|------|---------|
| 🌍 国际新闻 | 综合国际 / 亚太地区 / 欧美动态 |
| 🇨🇳 国内新闻 | 时政要闻 / 社会民生 |
| 📜 重大政策 | 国内政策 / 国际政策 / 央行政策 |
| 📈 股市动态 | A股 / 美股 / 港股 / 全球市场 / 研报速递 |
| 💻 科技圈 | 科技资讯 / 开发者 / AI · 人工智能 / 科学前沿 / 数码产品 |

## 输出效果

HTML 页面包含：
- ✅ 分类筛选栏（tab 切换）
- ✅ 搜索框（按标题/标签/来源搜索）
- ✅ 标签云 + 点击筛选
- ✅ 热点趋势展示
- ✅ 实时热搜补充
- ✅ 深色模式
- ✅ 子分类折叠
- ✅ 新鲜度标注（当天/昨天/日期）
