"""统一切词：jieba + 停用词 + 业务自定义词典 + LRU 缓存。

设计决策：
- 降级向量、语义检索、技能匹配三处共用同一套切词口径，避免各自实现导致不一致
- 启动时用标签名/技能名灌入 jieba 词典，否则"大模型""微服务架构"会被切成碎片
- lru_cache 走进程内缓存，批量匹配时同一段文本只切一次
"""

import re
from functools import lru_cache

import jieba

# 停用词：过滤"熟悉/经验"这类无区分度的虚词/要求词，避免污染关键词命中率
STOPWORDS = set("""
的 了 和 与 或 及 在 有 是 对 能 会 可 可以 熟悉 掌握 了解 熟练 具备 相关
经验 负责 优先 要求 以上 以及 进行 使用 通过 一个 我们 你 我 具备 优先考虑
""".split())

# 纯符号/单字通常没有检索价值，直接丢弃
_TOKEN_RE = re.compile(r"[a-z0-9\u4e00-\u9fff]")


def add_terms(words: list[str] | None) -> None:
    """把业务词灌进 jieba 词典（幂等）：标签名、技能名等专有名词。"""
    for w in set(words or []):
        w = (w or "").strip()
        if len(w) > 1:
            jieba.add_word(w)


@lru_cache(maxsize=4096)
def cut(text: str) -> tuple[str, ...]:
    """切词并过滤停用词/纯符号，返回元组（可直接参与集合运算且可被缓存）。"""
    if not text:
        return ()
    tokens: list[str] = []
    for w in jieba.lcut(re.sub(r"\s+", " ", text.lower())):
        w = w.strip()
        if not w or w in STOPWORDS:
            continue
        if len(w) < 2 and not w.isascii():
            continue
        if not _TOKEN_RE.search(w):
            continue
        tokens.append(w)
    return tuple(tokens)
