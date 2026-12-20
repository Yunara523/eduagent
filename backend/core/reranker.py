# backend/core/reranker.py

import os
from dataclasses import dataclass
from typing import Optional

import torch
from sentence_transformers import CrossEncoder

from backend.config import get_settings
from backend.core.logger import get_logger

logger = get_logger(__name__)
backend_path = os.path.dirname(os.path.dirname(__file__))
RERANK_MAX_INPUT_CHARS = 1200   # 截断过长文档，防止超出 CrossEncoder max_length=512


@dataclass
class RankedDocument:
    """精排后的单个文档结果"""
    content:        str    # 文档文本
    score:          float  # BGE-Reranker 输出的相关性概率 [0, 1]
    original_index: int    # 在原始召回列表中的位置（0 起）
    metadata:       dict   # 来源元数据（source_name / chunk_type / course_id 等）

class BGEReranker:
    """
    BGE-Reranker-v2-m3 精排服务（单例）。

    对 Hybrid 召回的候选文档做 CrossEncoder 精排，
    直接返回 [0, 1] 置信度，无需额外归一化。

    用法：
        reranker = BGEReranker.get_instance()
        docs, confidence = reranker.rerank_with_confidence(
            query="什么是 Spring IOC？",
            documents=candidates,
            top_k=3,
        )
    """

    _instance: Optional["BGEReranker"] = None

    def __init__(self):
        os.environ["ACCELERATE_USE_META_DEVICE"] = "0"
        settings = get_settings()
        model_path = os.path.join(backend_path, settings.reranker_model_path)

        use_local = (
            os.path.exists(model_path)
            and os.path.isdir(model_path)
            and any(f.endswith((".bin", ".safetensors", ".json")) for f in os.listdir(model_path))
        )
        model_path = model_path if use_local else "BAAI/bge-reranker-v2-m3"
        device = "cuda" if torch.cuda.is_available() else "cpu"

        logger.info("reranker.loading", model_id=model_path, device=device)

        # 核心代码：加载BGE-rerank模型
        self._model = CrossEncoder(model_path, device=device, max_length=512)
        self._model.model.to(device)
        logger.info("reranker.loaded", model_id=model_path)

    @classmethod
    def get_instance(cls) -> "BGEReranker":
        """获取单例，首次调用时加载模型"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def rerank_with_confidence(
        self,
        query: str,
        documents: list[dict],
        top_k: int = 3,
    ) -> tuple[list[RankedDocument], float]:
        """
        精排并返回置信度。

        Args:
            query:     用户 Query
            documents: 候选文档列表，每项含 "content" 字段
            top_k:     返回文档数量

        Returns:
            (ranked_docs, confidence)
            ranked_docs:  按相关性降序排列的 RankedDocument，长度 <= top_k
            confidence:   Top-1 文档的 BGE 相关性概率 [0, 1]，
                          ≥ 0.75 → 高置信度，直接走 LLM 生成；
                          < 0.75 → 低置信度，触发 Web 兜底，也就是需要通过网络搜索对问题的答案进行补充
        """

        # 如果传递给到精排的方法的数据是空的，那么直接结束
        if not documents:
            return [], 0.0

        # CrossEncoder 输入：(query, document) 对，截断过长文档
        pairs = [
            (query, (doc.get("content") or "")[:RERANK_MAX_INPUT_CHARS])
            for doc in documents
        ]

        # CrossEncoder 默认 sigmoid 激活，predict() 直接输出 [0, 1] 概率
        scores: list[float] = self._model.predict(pairs).tolist()

        # 按照检索结果的相似性得分进行【降序】排序，也就是置信度最高的在前面
        ranked = sorted(
            [
                RankedDocument(
                    content=documents[i].get("content", ""),
                    score=scores[i],
                    original_index=i,
                    metadata=documents[i].get("metadata", {}),
                )
                for i in range(len(documents))
            ],
            key=lambda x: x.score,
            reverse=True,
        )

        top_results = ranked[:top_k]
        # confidence返回的是相似度得分【最高】的分数
        confidence = top_results[0].score if top_results else 0.0

        logger.info(
            "reranker.done",
            candidates=len(documents),
            top_k=top_k,
            confidence=round(confidence, 4),
        )

        # 返回前3个高相关性的检索结果，相似度得分【最高】的分数
        return top_results, confidence

# 下面的方法负责：向量化 -> 混合检索、粗排 -> 精排
def retrieve(
    query: str,
    tenant_id: str,
    course_id: Optional[str] = None,
    recall_top_k: int = 10,
    rerank_top_k: int = 3,
) -> tuple[list[RankedDocument], float]:
    """
    Hybrid 召回 → BGE 精排一体化 Pipeline。

    调用方只需传 Query 文本和租户/课程参数，向量化在内部完成。

    Args:
        query:        用户 Query 文本
        tenant_id:    租户 ID（Milvus 过滤条件）
        course_id:    课程 ID（可选，进一步缩小检索范围）
        recall_top_k: Hybrid 召回数量（默认 10，送给精排）
        rerank_top_k: 精排后返回数量（默认 3，送给 LLM）

    Returns:
        (ranked_docs, confidence)
        ranked_docs:  精排后 Top-rerank_top_k 文档
        confidence:   Top-1 文档的 BGE 置信度 [0, 1]
    """
    from backend.core.knowledge_base import BGEMEmbedder, KnowledgeBaseClient  # 延迟导入，避免循环依赖

    # ── 第一步：向量化（在 Pipeline 内部完成，调用方无需感知）──────
    # ①：通过BGE-M3对用户的检索问题query进行向量化，得到稠密向量、稀疏向量
    embedder = BGEMEmbedder.get_instance()
    dense_vec, sparse_vec = embedder.encode_query(query)

    # ── 第二步：Hybrid 召回 ─────────────────────────────────────────
    # ②：稠密向量、稀疏向量混合检索，然后进行加权（稠密向量占70%、稀疏向量30%）粗排，返回前10条
    kb = KnowledgeBaseClient()
    filters = kb._build_filter(tenant_id, course_id)
    candidates = kb._hybrid_search(
        query_embedding=dense_vec,
        query_sparse=sparse_vec,
        top_k=recall_top_k,
        filters=filters,
    )

    if not candidates:
        logger.info("retrieve.empty", query_preview=query[:50])
        return [], 0.0

    # ── 第三步：精排 ────────────────────────────────────────────────
    # ③：使用BGE-rerank模型，对粗排的结果进行精排，返回前3条数据，以及最高的置信度得分
    reranker = BGEReranker.get_instance()
    return reranker.rerank_with_confidence(query, candidates, top_k=rerank_top_k)

if __name__ == '__main__':
    # ⚠：.env.local配置文件中的BGE-M3、BGE-rerank模型的地址需要换成自己的

    top_results, confidence = retrieve(query="什么是智能问答系统",tenant_id="tenant_default",course_id="ai")
    print(f"前top3的查询结果：{len(top_results)}-->{top_results}")
    print(f"最高的置信度得分：{confidence}")
