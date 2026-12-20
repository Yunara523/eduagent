from langgraph.graph import StateGraph, START, END
from backend.agents.qa.state import QAState
from backend.agents.qa.nodes import (
    classify_query_node,
    hyde_generate_node,
    multi_query_rewrite_node,
    retrieve_node,
    generate_rag_node,
    web_search_node,
    generate_direct_node,
    generate_general_node,
    enqueue_pending_node,
    save_memory_node,
)
from backend.core.memory import get_memory_saver

# 条件边：意图识别
def _route_by_query_type(state: QAState) -> str:
    """
    classify_query 之后的路由：根据 query_type 和 enable_web_search 分流。

    GENERAL + enable_web_search=True  → "GENERAL_WEB"：先联网再回答
    GENERAL + enable_web_search=False → "GENERAL"：直接 LLM
    PRECISE / VAGUE / BROAD           → 直接进对应检索分支
    """
    qt = state.get("query_type", "PRECISE").upper()

    # 什么情况会对通用问题调用MCP进行网络搜索：通用问题GENERAL + enable_web_search=True
    if qt == "GENERAL" and state.get("enable_web_search", False):
        return "GENERAL_WEB"
    return qt

# 条件边：置信度
def _route_by_confidence(state: QAState) -> str:
    """
    retrieve 之后的路由：根据置信度和联网开关分流。

    is_high_confidence=True              → "high"：RAG 高质量回答
    is_high_confidence=False
      + enable_web_search=True           → "low_web"：先联网补充再直答
      + enable_web_search=False          → "low_direct"：直接 LLM 兜底
    """
    if state.get("is_high_confidence", False):
        return "high"
    if state.get("enable_web_search", False):
        return "low_web"
    return "low_direct"

# 条件边：是否要进行web_search，也就是是否要调用MCP的服务
def _route_after_web_search(state: QAState) -> str:
    """
    web_search 节点被两条路径共用，走完搜索后需要区分去向：
      - 来自 GENERAL_WEB 路径（query_type=GENERAL）→ generate_general
      - 来自低置信度路径                            → generate_direct
    """
    if state.get("query_type", "").upper() == "GENERAL":
        return "generate_general"
    return "generate_direct"

def build_qa_graph():
    """
    构建并编译 QA Agent 的 LangGraph 状态图。

    Returns:
        编译后的 CompiledGraph，供 API 层和 Orchestrator 调用。
    """
    builder = StateGraph(QAState)

    # ── 注册节点 ──────────────────────────────────────────────
    builder.add_node("classify_query",       classify_query_node)
    builder.add_node("hyde_generate",        hyde_generate_node)
    builder.add_node("multi_query_rewrite",  multi_query_rewrite_node)
    builder.add_node("retrieve",             retrieve_node)
    builder.add_node("generate_rag",         generate_rag_node)
    builder.add_node("web_search",           web_search_node)
    builder.add_node("generate_direct",      generate_direct_node)
    builder.add_node("generate_general",     generate_general_node)
    builder.add_node("enqueue_pending",      enqueue_pending_node)
    builder.add_node("save_memory",          save_memory_node)

    # ── 入口固定边 ────────────────────────────────────────────
    builder.add_edge(START, "classify_query")

    # ── 条件边①：Query 类型路由 ──────────────────────────────
    builder.add_conditional_edges(
        "classify_query",
        _route_by_query_type,
        {
            "GENERAL":     "generate_general",      # 通用问题 + 不需要进行web_search，LLM+提示词直接回答用户的问题
            "GENERAL_WEB": "web_search",            # 通用问题 + 需要进行web_search

            "PRECISE":     "retrieve",              # 专业问题 + 精确查询，直接进行Milvus的检索即可
            "VAGUE":       "hyde_generate",         # 专业问题 + 模糊问题，先进行假设性问题的回答，然后再进行Milvus的检索
            "BROAD":       "multi_query_rewrite",   # 专业问题 + 宽泛问题，先进行复杂问题的拆解，然后再进行Milvus的检索
        },
    )

    # VAGUE / BROAD 预处理完成后汇入 retrieve
    builder.add_edge("hyde_generate",       "retrieve")
    builder.add_edge("multi_query_rewrite", "retrieve")

    # ── 条件边②：置信度路由 ──────────────────────────────────
    builder.add_conditional_edges(
        "retrieve",
        _route_by_confidence,
        {
            "high":       "generate_rag",
            "low_web":    "web_search",
            "low_direct": "generate_direct",
        },
    )

    # ── 条件边③：web_search 出口路由 ─────────────────────────
    builder.add_conditional_edges(
        "web_search",
        _route_after_web_search,
        {
            "generate_general": "generate_general",
            "generate_direct":  "generate_direct",
        },
    )

    # ── 固定边：各生成节点 → 收尾节点 ────────────────────────
    builder.add_edge("generate_rag",     "save_memory")
    builder.add_edge("generate_general", "save_memory")
    builder.add_edge("generate_direct",  "enqueue_pending")
    builder.add_edge("enqueue_pending",  "save_memory")
    builder.add_edge("save_memory",      END)

    # ── 编译（绑定 MemorySaver 实现多轮记忆）────────────────
    checkpointer = get_memory_saver("qa")
    graph = builder.compile(checkpointer=checkpointer)

    # ── 【可选】绘制流程图 ────────────────
    graph.get_graph().draw_mermaid_png(output_file_path="qa问答系统.png")

    return graph

