"""HashEmbeddings：无需模型的降级向量化（jieba 词哈希，与 OllamaEmbeddings 同接口）。"""

import hashlib
import math

from app.core.tokenizer import cut

DIM = 256


class HashEmbeddings:
    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(t) for t in texts]

    @staticmethod
    def _embed(text: str) -> list[float]:
        """按词而不是按字切片：词哈希能让"微调"和"部署"落到不同维度，区分度更高。"""
        vec = [0.0] * DIM
        for word in cut(text):
            h = int(hashlib.md5(word.encode("utf-8")).hexdigest()[:8], 16)
            vec[h % DIM] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]
