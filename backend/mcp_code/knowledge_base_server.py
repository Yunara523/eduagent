# 将我们的Milvus检索的能力，作为MCP Server服务提供出去

import asyncio
import os

from mcp.server.fastmcp import FastMCP

"""
    参数解释：
        name：对MCP服务起个名称
        stateless_http：MCP是否要负责状态的管理。
            True：无状态。也就是每次对话是独立的
        json_response：MCP服务端会将方法的return返回值自动包装成JSON格式的字符串
"""
mcp = FastMCP(
    name="EduAgent-KnowledgeBase",
    stateless_http=True,
    json_response=True,
)


@mcp.tool()
async def search_knowledge_base(
    query: str,
    tenant_id: str,
    course_id: str | None = None,
    top_k: int = 3,
) -> list[dict]:
    """
    Hybrid semantic + keyword search over the EduAgent Milvus knowledge base.

    Uses BGE-M3 dual-vector encoding combined with Milvus hybrid_search
    and WeightedRanker fusion, followed by BGE-Reranker cross-encoder reranking.

    Args:
        query:     Search query in Chinese or English
        tenant_id: Tenant identifier for data isolation (e.g. "tenant_default")
        course_id: Optional course UUID to restrict search scope
        top_k:     Number of documents to return after reranking (default: 3)

    Returns:
        List of ranked documents, each with:
        - content:            chunk text
        - source_name:        document name and chapter
        - score:              reranker confidence score [0, 1]
        - confidence:         top document confidence score
        - is_high_confidence: whether confidence >= 0.75
    """
    from backend.core.reranker import retrieve
    from backend.core.logger import get_logger

    logger = get_logger(__name__)

    # retrieve() 内部包含 BGE-M3 编码（CPU-bound）和 CrossEncoder 推理（CPU-bound），
    # 两者都是同步阻塞操作，用 run_in_executor 避免阻塞 async 事件循环
    loop = asyncio.get_running_loop()
    ranked_docs, confidence = await loop.run_in_executor(
        None,
        lambda: retrieve(
            query=query,
            tenant_id=tenant_id,
            course_id=course_id,
            rerank_top_k=top_k,
        ),
    )

    logger.info(
        "kb_mcp.search_done",
        query_preview=query[:50],
        hits=len(ranked_docs),
        confidence=round(confidence, 4),
    )

    return [
        {
            "content":            doc.content,
            "source_name":        doc.metadata.get("source_name", ""),
            "score":              round(doc.score, 6),
            "confidence":         round(confidence, 4),
            "is_high_confidence": confidence >= 0.75,
        }
        for doc in ranked_docs
    ]


# ── 独立运行入口 ──────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("KB_MCP_SERVER_PORT", "8001"))
    uvicorn.run(mcp.streamable_http_app(), host="192.168.23.56", port=port)
