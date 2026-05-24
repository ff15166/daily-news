"""翻译模块 — 英文→中文标题翻译"""

import json
import re
from pathlib import Path
from typing import Optional

# 翻译规则：专有名词 + 科技词汇 + 常见动词/名词/介词
TRANSLATION_RULES: dict[str, str] = {
    # === 科技巨头 ===
    r"\bOpenAI\b": "OpenAI",
    r"\bGoogle\b": "谷歌",
    r"\bAlphabet\b": "谷歌母公司",
    r"\bApple\b": "苹果",
    r"\bMicrosoft\b": "微软",
    r"\bTesla\b": "特斯拉",
    r"\bMeta\b": "Meta",
    r"\bAmazon\b": "亚马逊",
    r"\bAWS\b": "亚马逊云",
    r"\bNVIDIA\b": "英伟达",
    r"\bNetflix\b": "Netflix",
    r"\bTwitter\b": "Twitter",
    r"\bX\b(?=\s|[:,.!?]|$)(?!\s+AI|\s+ray|\s+box)": "X",
    r"\bYouTube\b": "YouTube",
    r"\bInstagram\b": "Instagram",
    r"\bThreads\b": "Threads",
    r"\bTikTok\b": "TikTok",
    r"\bSpotify\b": "Spotify",
    r"\bSamsung\b": "三星",
    r"\bIntel\b": "英特尔",
    r"\bAMD\b": "AMD",
    r"\bQualcomm\b": "高通",
    r"\bAdobe\b": "Adobe",
    r"\bSalesforce\b": "Salesforce",
    r"\bOracle\b": "甲骨文",
    r"\bIBM\b": "IBM",
    r"\bUber\b": "优步",
    r"\bAirbnb\b": "爱彼迎",
    r"\bPalantir\b": "Palantir",
    r"\bUnity\b": "Unity",
    r"\bGitHub\b": "GitHub",
    r"\bDocker\b": "Docker",
    r"\bZoom\b": "Zoom",
    r"\bSlack\b": "Slack",
    r"\bDiscord\b": "Discord",
    r"\bReddit\b": "Reddit",
    r"\bSnapchat\b": "Snapchat",
    r"\bPinterest\b": "Pinterest",
    r"\bLinkedIn\b": "领英",
    r"\bPayPal\b": "PayPal",
    r"\bStripe\b": "Stripe",
    r"\bSquare\b": "Square",
    r"\bCoinbase\b": "Coinbase",
    r"\bCloudflare\b": "Cloudflare",
    r"\bPalantir\b": "Palantir",
    r"\bASML\b": "ASML",
    r"\bTSMC\b": "台积电",
    r"\bBroadcom\b": "博通",
    r"\bMicron\b": "美光",
    r"\bARM\b": "ARM",
    r"\bRISC-V\b": "RISC-V",
    r"\bByteDance\b": "字节跳动",
    r"\bTencent\b": "腾讯",
    r"\bAlibaba\b": "阿里巴巴",
    r"\bBaidu\b": "百度",
    r"\bXiaomi\b": "小米",
    r"\bHuawei\b": "华为",
    r"\bDJI\b": "大疆",
    r"\bMeituan\b": "美团",
    r"\bDidi\b": "滴滴",
    r"\bPinduoduo\b": "拼多多",
    r"\bJD\.com\b": "京东",
    r"\bNetEase\b": "网易",
    r"\bBilibili\b": "B站",
    r"\bWeChat\b": "微信",
    r"\bWeibo\b": "微博",

    # === 科技应用/产品 ===
    r"\biPhone\b": "iPhone",
    r"\biPad\b": "iPad",
    r"\biMac\b": "iMac",
    r"\bMacBook\b": "MacBook",
    r"\bAirPods\b": "AirPods",
    r"\bVision Pro\b": "Vision Pro",
    r"\bAndroid\b": "安卓",
    r"\bChrome\b": "Chrome",
    r"\bWindows\b": "Windows",
    r"\bLinux\b": "Linux",
    r"\biOS\b": "iOS",
    r"\bmacOS\b": "macOS",
    r"\bChatGPT\b": "ChatGPT",
    r"\bGPT-?\d*\b": "GPT",
    r"\bClaude\b": "Claude",
    r"\bGemini\b": "Gemini",
    r"\bCopilot\b": "Copilot",
    r"\bSiri\b": "Siri",
    r"\bAlexa\b": "Alexa",
    r"\bDeepSeek\b": "DeepSeek",
    r"\bStarlink\b": "星链",
    r"\bFSD\b": "全自动驾驶",

    # === 科技名词 ===
    r"\bAPI\b": "API接口",
    r"\bSDK\b": "开发工具包",
    r"\bapp\b": "应用",
    r"\bApps?\b": "应用",
    r"\bcloud\b": "云",
    r"\bdata\b": "数据",
    r"\bbig data\b": "大数据",
    r"\bdatabase\b": "数据库",
    r"\balgorithm\b": "算法",
    r"\bplatform\b": "平台",
    r"\bsoftware\b": "软件",
    r"\bhardware\b": "硬件",
    r"\bunderdog\b": "开源",
    r"\bstartup\b": "创业公司",
    r"\bfounder\b": "创始人",
    r"\binvestor\b": "投资者",
    r"\bventure\b": "风投",
    r"\bfunding\b": "融资",
    r"\brevenue\b": "营收",
    r"\bprofit\b": "利润",
    r"\bloss\b": "亏损",
    r"\bsubscriber\b": "订阅用户",
    r"\buser\b": "用户",
    r"\bdeveloper\b": "开发者",
    r"\bfeature\b": "功能",
    r"\bupdate\b": "更新",
    r"\bversion\b": "版本",
    r"\bpatch\b": "补丁",
    r"\bbug\b": "漏洞",
    r"\bsecurity\b": "安全",
    r"\bprivacy\b": "隐私",
    r"\bpassword\b": "密码",
    r"\bencryption\b": "加密",
    r"\bauth\b": "认证",
    r"\bdevice\b": "设备",
    r"\bscreen\b": "屏幕",
    r"\bdisplay\b": "显示屏",
    r"\bbattery\b": "电池",
    r"\bchip\b": "芯片",
    r"\bprocessor\b": "处理器",
    r"\bsemiconductor\b": "半导体",
    r"\bserver\b": "服务器",
    r"\bnetwork\b": "网络",
    r"\bbandwidth\b": "带宽",
    r"\brouter\b": "路由器",
    r"\bsensor\b": "传感器",
    r"\brobot\b": "机器人",
    r"\bdrone\b": "无人机",
    r"\bself-driving\b": "自动驾驶",
    r"\bautonomous\b": "自动驾驶",
    r"\belectric vehicle\b": "电动车",
    r"\bEV\b": "电动车",
    r"\bbattery\b": "电池",

    # === AI / 机器学习相关 ===
    r"\bAGI\b": "通用人工智能",
    r"\bLLM\b": "大语言模型",
    r"\bgenerative AI\b": "生成式AI",
    r"\bmachine learning\b": "机器学习",
    r"\bdeep learning\b": "深度学习",
    r"\bneural network\b": "神经网络",
    r"\btransformer\b": "Transformer",
    r"\btraining\b": "训练",
    r"\binference\b": "推理",
    r"\bfine-tuning\b": "微调",
    r"\btoken\b": "Token",
    r"\bparameter\b": "参数",
    r"\bmodel\b": "模型",
    r"\bopen source\b": "开源",
    r"\bopen-source\b": "开源",
    r"\bdataset\b": "数据集",

    # === 机构/组织 ===
    r"\bNASA\b": "NASA",
    r"\bSpaceX\b": "SpaceX",
    r"\bEU\b": "欧盟",
    r"\bEuropean Union\b": "欧盟",
    r"\bUN\b": "联合国",
    r"\bUnited Nations\b": "联合国",
    r"\bWTO\b": "世贸组织",
    r"\bIMF\b": "国际货币基金组织",
    r"\bWHO\b": "世卫组织",
    r"\bWorld Bank\b": "世界银行",
    r"\bFBI\b": "FBI",
    r"\bCIA\b": "中情局",
    r"\bSEC\b": "美国证监会",
    r"\bFCC\b": "美国通信委员会",
    r"\bFDA\b": "美国药监局",
    r"\bFed\b": "美联储",
    r"\bFederal Reserve\b": "美联储",
    r"\bNATO\b": "北约",
    r"\bG7\b": "七国集团",
    r"\bG20\b": "二十国集团",
    r"\bOPEC\b": "欧佩克",

    # === 经济/金融 ===
    r"\bGDP\b": "GDP",
    r"\bCPI\b": "CPI",
    r"\bAI\b": "AI",
    r"\bCEO\b": "CEO",
    r"\bCFO\b": "CFO",
    r"\bCTO\b": "技术总监",
    r"\bIPO\b": "IPO上市",
    r"\bGDPR\b": "GDPR",
    r"\b5G\b": "5G",
    r"\b6G\b": "6G",
    r"\bstock\b": "股票",
    r"\bshares\b": "股价",
    r"\bmarket\b": "市场",
    r"\btrade\b": "交易",
    r"\btariff\b": "关税",
    r"\binflation\b": "通胀",
    r"\brecession\b": "衰退",
    r"\binterest rate\b": "利率",
    r"\bindex\b": "指数",

    # === 常用介词/连接词（翻译后中文语序调整） ===
    r"\bwith\b": "与",
    r"\bwithout\b": "无",
    r"\bagainst\b": "反对",
    r"\bover\b": "超",
    r"\bunder\b": "在...之下",
    r"\bamong\b": "之中",
    r"\bbetween\b": "之间",
    r"\bduring\b": "期间",
    r"\bthrough\b": "通过",
    r"\bvia\b": "通过",
    r"\bdespite\b": "尽管",
    r"\bamid\b": "在...中",
    r"\bthanks to\b": "得益于",
    r"\bdue to\b": "由于",
    r"\bas\b": "作为",
    r"\bfor\b": "为了",
    r"\bfrom\b": "来自",
    r"\binto\b": "进入",
    r"\bto\b": "将",
    r"\bthe\b": "",
    r"\ba\b(?=\s+[A-Z])": "",
    r"\ban\b(?=\s+[A-Z])": "",
    r"\bis\b": "是",
    r"\bare\b": "是",
    r"\bwas\b": "曾",
    r"\bwere\b": "曾",
    r"\bhas\b": "已",
    r"\bhave\b": "已",
    r"\bhad\b": "已",
    r"\bwill\b": "将",
    r"\bcan\b": "可",
    r"\bcould\b": "或",
    r"\bwould\b": "将",
    r"\bshould\b": "应",
    r"\bmay\b": "可能",
    r"\bmight\b": "可能",
    r"\bmust\b": "必须",
    r"\bnot\b": "不",
    r"\bno\b": "无",
    r"\band\b": "与",
    r"\bor\b": "或",
    r"\bbut\b": "但",
    r"\byet\b": "然而",
    r"\bso\b": "因此",
    r"\bif\b": "如果",
    r"\bhow\b": "如何",
    r"\bwhy\b": "为何",
    r"\bwhat\b": "什么",
    r"\bwhen\b": "何时",
    r"\bwhere\b": "哪里",

    # === 常见动词 ===
    r"\b(?:is\s+)?launch(?:es|ed|ing)?\b": "发布",
    r"\b(?:is\s+)?unveil(?:s|ed|ing)?\b": "发布",
    r"\b(?:is\s+)?debut(?:s|ed|ing)?\b": "发布",
    r"\b(?:is\s+)?announce(?:s|d)?\b": "宣布",
    r"\b(?:is\s+)?acquire(?:s|d)?\b": "收购",
    r"\b(?:is\s+)?merge(?:s|d)?\b": "合并",
    r"\b(?:is\s+)?partner(?:s|ed)?\b": "合作",
    r"\b(?:is\s+)?invest(?:s|ed|ing)?\b": "投资",
    r"\braise(?:s|d)?\b": "融资",
    r"\b(?:is\s+)?ban(?:s|ned|ning)?\b": "禁止",
    r"\b(?:is\s+)?block(?:s|ed|ing)?\b": "封禁",
    r"\breport(?:s|ed|ing)?\b": "报告",
    r"\b(?:is\s+)?warn(?:s|ed|ing)?\b": "警告",
    r"\bplan(?:s|ned|ning)?\b": "计划",
    r"\b(?:is\s+)?approve(?:s|d)?\b": "批准",
    r"\b(?:is\s+)?propose(?:s|d)?\b": "提议",
    r"\b(?:is\s+)?delay(?:s|ed)?\b": "推迟",
    r"\b(?:is\s+)?cancel(?:s|led|l)?\b": "取消",
    r"\b(?:is\s+)?sue(?:s|d)?\b": "起诉",
    r"\b(?:is\s+)?fine(?:s|d)?\b": "处以罚款",
    r"\b(?:is\s+)?cut(?:s|ting)?\b": "削减",
    r"\bbuy(?:s|ing)?\b": "收购",
    r"\bsell(?:s|ing)?\b": "出售",
    r"\bgrow(?:s|th)?\b": "增长",
    r"\b(?:is\s+)?decline(?:s|d)?\b": "下滑",
    r"\b(?:is\s+)?surge(?:s|d)?\b": "飙升",
    r"\b(?:is\s+)?plunge(?:s|d)?\b": "暴跌",
    r"\b(?:is\s+)?crash(?:es|ed|ing)?\b": "崩盘",
    r"\b(?:is\s+)?soar(?:s|ed|ing)?\b": "大涨",
    r"\b(?:is\s+)?recover(?:s|ed|y)?\b": "复苏",
    r"\b(?:is\s+)?explore(?:s|d)?\b": "探索",
    r"\b(?:is\s+)?develop(?:s|ed|ing)?\b": "开发",
    r"\brelease(?:s|d)?\b": "发布",
    r"\b(?:is\s+)?reveal(?:s|d)?\b": "披露",
    r"\b(?:is\s+)?upgrade(?:s|d)?\b": "升级",
    r"\b(?:is\s+)?expand(?:s|ed)?\b": "扩张",
    r"\b(?:is\s+)?shrink(?:s|ing)?\b": "收缩",
    r"\b(?:is\s+)?hit(?:s)?\b": "冲击",
    r"\b(?:is\s+)?target(?:s|ed|ing)?\b": "瞄准",
    r"\b(?:is\s+)?boost(?:s|ed|ing)?\b": "推动",
    r"\b(?:is\s+)?slump(?:s|ed)?\b": "暴跌",
    r"\b(?:is\s+)?rally(?:ies|ed)?\b": "反弹",
    r"\b(?:is\s+)?climb(?:s|ed)?\b": "攀升",
    r"\b(?:is\s+)?drop(?:s|ped|ping)?\b": "下跌",
    r"\b(?:is\s+)?rise(?:s|rose|risen)?\b": "上涨",
    r"\b(?:is\s+)?fall(?:s|fell|fallen)?\b": "下跌",
    r"\b(?:is\s+)?jump(?:s|ed|ing)?\b": "跳涨",
    r"\b(?:is\s+)?dump(?:s|ed|ing)?\b": "抛售",
    r"\b(?:is\s+)?overtake(?:s|n)?\b": "超越",
    r"\b(?:is\s+)?surpass(?:es|ed)?\b": "超越",
    r"\b(?:is\s+)?outpace(?:s|d)?\b": "领先",
    r"\b(?:is\s+)?beat(?:s)?\b": "击败",
    r"\b(?:is\s+)?face(?:s|d)?\b": "面临",
    r"\b(?:is\s+)?urge(?:s|d)?\b": "敦促",
    r"\b(?:is\s+)?welcome(?:s|d)?\b": "欢迎",
    r"\b(?:is\s+)?praise(?:s|d)?\b": "赞扬",
    r"\b(?:is\s+)?criticize(?:s|d)?\b": "批评",
    r"\b(?:is\s+)?blame(?:s|d)?\b": "指责",
    r"\b(?:is\s+)?accuse(?:s|d)?\b": "指控",
    r"\b(?:is\s+)?charge(?:s|d)?\b": "指控",
    r"\b(?:is\s+)?resign(?:s|ed)?\b": "辞职",
    r"\b(?:is\s+)?step(?:s)? down\b": "辞职",
    r"\b(?:is\s+)?fire(?:s|d)?\b": "解雇",
    r"\b(?:is\s+)?hire(?:s|d)?\b": "聘用",
    r"\b(?:is\s+)?appoint(?:s|ed)?\b": "任命",
    r"\b(?:is\s+)?elect(?:s|ed)?\b": "选举",
    r"\b(?:is\s+)?name(?:s|d)?\b": "任命",
    r"\b(?:is\s+)?replace(?:s|d)?\b": "取代",
    r"\b(?:is\s+)?return(?:s|ed|ing)?\b": "回归",
    r"\b(?:is\s+)?quit(?:s|ting)?\b": "退出",
    r"\b(?:is\s+)?join(?:s|ed)?\b": "加入",
    r"\b(?:is\s+)?leave(?:s)?\b": "离开",
    r"\b(?:is\s+)?create(?:s|d)?\b": "创建",
    r"\b(?:is\s+)?build(?:s|ing|built)?\b": "构建",
    r"\b(?:is\s+)?design(?:s|ed)?\b": "设计",
    r"\b(?:is\s+)?test(?:s|ed|ing)?\b": "测试",
    r"\b(?:is\s+)?deploy(?:s|ed)?\b": "部署",
    r"\b(?:is\s+)?integrate(?:s|d)?\b": "集成",
    r"\b(?:is\s+)?optimize(?:s|d)?\b": "优化",
    r"\b(?:is\s+)?improve(?:s|d)?\b": "改进",
    r"\b(?:is\s+)?enhance(?:s|d)?\b": "增强",
    r"\b(?:is\s+)?transform(?:s|ed)?\b": "转型",
    r"\b(?:is\s+)?disrupt(?:s|ed)?\b": "颠覆",
    r"\b(?:is\s+)?break(?:s)?\b": "打破",
    r"\b(?:is\s+)?make(?:s)?\b": "做",
    r"\b(?:is\s+)?show(?:s|ed)?\b": "展示",
    r"\b(?:is\s+)?demonstrate(?:s|d)?\b": "展示",
    r"\b(?:is\s+)?claim(?:s|ed)?\b": "声称",
    r"\b(?:is\s+)?say(?:s)?\b": "表示",
    r"\b(?:is\s+)?tell(?:s)?\b": "告诉",
    r"\b(?:is\s+)?add(?:s|ed)?\b": "补充道",
    r"\b(?:is\s+)?note(?:s|d)?\b": "指出",
    r"\b(?:is\s+)?explain(?:s|ed)?\b": "解释",
    r"\b(?:is\s+)?confirm(?:s|ed)?\b": "确认",
    r"\b(?:is\s+)?deny(?:ies|ied)?\b": "否认",
    r"\b(?:is\s+)?agree(?:s|d)?\b": "同意",
    r"\b(?:is\s+)?reject(?:s|ed)?\b": "拒绝",
    r"\b(?:is\s+)?support(?:s|ed)?\b": "支持",
    r"\b(?:is\s+)?oppose(?:s|d)?\b": "反对",
    r"\b(?:is\s+)?allow(?:s|ed)?\b": "允许",
    r"\b(?:is\s+)?require(?:s|d)?\b": "要求",
    r"\b(?:is\s+)?order(?:s|ed)?\b": "命令",
    r"\b(?:is\s+)?demand(?:s|ed)?\b": "要求",
    r"\b(?:is\s+)?call(?:s|ed)? for\b": "呼吁",
    r"\b(?:is\s+)?push(?:es|ed)?\b": "推动",
    r"\b(?:is\s+)?urge(?:s|d)?\b": "敦促",
    r"\b(?:is\s+)?try(?:ies|ied)?\b": "试图",
    r"\b(?:is\s+)?seek(?:s)?\b": "寻求",
    r"\b(?:is\s+)?aim(?:s|ed)? (?:to|for)\b": "旨在",
    r"\b(?:is\s+)?set(?:s)? to\b": "将",
    r"\b(?:is\s+)?expected to\b": "预计",
    r"\b(?:is\s+)?likely to\b": "可能",
    r"\b(?:is\s+)?set(?:s|ting)?\b": "设定",
    r"\b(?:is\s+)?lead(?:s)? to\b": "导致",
    r"\b(?:is\s+)?result(?:s|ed)? in\b": "导致",
    r"\b(?:is\s+)?cause(?:s|d)?\b": "导致",
    r"\b(?:is\s+)?trigger(?:s|ed)?\b": "引发",
    r"\b(?:is\s+)?spark(?:s|ed)?\b": "引发",
    r"\b(?:is\s+)?fuel(?:s|ed)?\b": "加剧",
    r"\b(?:is\s+)?threaten(?:s|ed)?\b": "威胁",
    r"\b(?:is\s+)?risk(?:s|ed)?\b": "风险",
    r"\b(?:is\s+)?struggle(?:s|d)?\b": "挣扎",
    r"\b(?:is\s+)?suffer(?:s|ed)?\b": "遭受",
    r"\b(?:is\s+)?survive(?:s|d)?\b": "生存",
    r"\b(?:is\s+)?thrive(?:s|d)?\b": "蓬勃发展",
    r"\b(?:is\s+)?emerge(?:s|d)?\b": "出现",
    r"\b(?:is\s+)?race(?:s|d)?\b": "竞争",
    r"\b(?:is\s+)?compete(?:s|d)?\b": "竞争",
    r"\b(?:is\s+)?win(?:s|ning|won)?\b": "赢得",
    r"\b(?:is\s+)?lose(?:s)?\b": "失去",
}

# === 科技译法补充（纯中文映射，用于display_title自动生成） ===
TECH_CATEGORY_SUFFIX = "[科技]"


class TranslationCache:
    """翻译缓存，避免重复调用"""

    def __init__(self, cache_file: str = "output/.translation_cache.json"):
        self.cache_file = Path(cache_file)
        self.data: dict[str, dict] = self._load()

    def _load(self) -> dict:
        if self.cache_file.exists():
            try:
                return json.loads(self.cache_file.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                return {}
        return {}

    def _save(self):
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self.cache_file.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get(self, title_hash: str) -> Optional[dict]:
        return self.data.get(title_hash)

    def set(self, title_hash: str, result: dict):
        self.data[title_hash] = result
        self._save()

    def has(self, title_hash: str) -> bool:
        return title_hash in self.data


def translate_title_rule(title: str) -> str:
    """基于规则的标题翻译"""
    result = title
    for pattern, replacement in TRANSLATION_RULES.items():
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
    # 清理多余空格
    result = re.sub(r'\s+', ' ', result).strip()
    return result


def translate_title(title: str, lang: str, cache: Optional[TranslationCache] = None) -> tuple[str, str]:
    """翻译标题

    Args:
        title: 原标题
        lang: 原始语言代码
        cache: 可选翻译缓存

    Returns:
        (translated_title, method)
        method: "skip" | "rule" | "llm"
    """
    if lang == "zh":
        return title, "skip"

    if cache:
        import hashlib
        h = hashlib.sha256(title.encode("utf-8")).hexdigest()[:16]
        cached = cache.get(h)
        if cached:
            return cached.get("title_zh", ""), cached.get("method", "rule")

    translated = translate_title_rule(title)
    return translated, "rule"
