"""按 AI_MODE 装配 LangChain 底层模型与 Embeddings（同接口，一行配置切换）。"""

from app.config import settings

_embeddings_cache = None


def get_chat_model():
    """ollama → ChatOllama；rule → None（各 Agent 走自带规则实现）。

    num_predict 是硬性输出上限：本地小模型在长提示词下偶发「复读」，
    没有上限时会一直生成（实测出现单次 3700+ token 停不下来），
    既拖死解析队列，也让结构化输出永远无法完成。
    """
    if settings.ai_mode == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=settings.llm_model, base_url=settings.ollama_base_url,
                          temperature=0.1, num_predict=768)
    return None


def get_embeddings():
    """Embeddings 单例：bge-m3 首次加载慢（Ollama 首次推理要初始化模型权重几十秒），只探活一次。

    设计决策：ollama embeddings 失败时自动回落 HashEmbeddings（字符二元组哈希向量），
    同接口、同维度、确定性结果，保证语义搜索功能在 rule 模式也可运行。
    """
    global _embeddings_cache
    if _embeddings_cache is not None:
        return _embeddings_cache
    if settings.ai_mode == "ollama":
        try:
            from langchain_ollama import OllamaEmbeddings
            emb = OllamaEmbeddings(model=settings.embed_model, base_url=settings.ollama_base_url)
            emb.embed_query("warmup")  # 探活：失败则回落 HashEmbeddings
            _embeddings_cache = emb
            return emb
        except Exception:
            pass
    from app.agent.embeddings import HashEmbeddings
    _embeddings_cache = HashEmbeddings()
    return _embeddings_cache
