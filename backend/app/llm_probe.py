"""手动探活脚本：打印当前 Embeddings 实现的维度，用于确认 Ollama 是否可用。"""

from app.agent.llm import get_embeddings


def probe_embeddings() -> None:
    """执行一次嵌入，输出维度与实现类名（HashEmbeddings 表示已降级）。"""
    emb = get_embeddings()
    v = emb.embed_query("大模型微调 金融风控")
    print(f"[embeddings] dim={len(v)} model={type(emb).__name__}")
