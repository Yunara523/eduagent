from backend.agents.resume.nodes import (
    upload_to_minio_node,
    download_pdf_node,
    extract_text_node,
    extract_structured_node,
    run_six_dimensions_node,
    diagnose_issues_node,
    generate_summary_node,
    save_results_node
)
from langgraph.graph import StateGraph,START,END
from backend.agents.resume.state import ResumeState

def build_resume_graph():
    # 1- 创建builder对象
    builder = StateGraph(ResumeState)

    # 2- 添加节点Node
    builder.add_node("upload_to_minio",upload_to_minio_node)
    builder.add_node("download_pdf",download_pdf_node)
    builder.add_node("extract_text",extract_text_node)
    builder.add_node("extract_structured",extract_structured_node)
    builder.add_node("run_six_dimensions",run_six_dimensions_node)
    builder.add_node("diagnose_issues",diagnose_issues_node)
    builder.add_node("generate_summary",generate_summary_node)
    builder.add_node("save_results",save_results_node)

    # 3- 添加边Edge
    builder.add_edge(START,"upload_to_minio")
    builder.add_edge("upload_to_minio","download_pdf")
    builder.add_edge("download_pdf","extract_text")
    builder.add_edge("extract_text","extract_structured")
    builder.add_edge("extract_structured","run_six_dimensions")
    builder.add_edge("run_six_dimensions","diagnose_issues")
    builder.add_edge("diagnose_issues","generate_summary")
    builder.add_edge("generate_summary","save_results")
    builder.add_edge("save_results",END)

    # 4- 编译得到图对象
    graph = builder.compile()

    # 5- 【可选】输出工作流图形
    graph.get_graph().draw_mermaid_png(output_file_path="简历审查流程图.png")

    return graph