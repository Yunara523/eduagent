# 场景：开始 -> 发起离职申请 -> 主管沟通 -> 离职 -> 结束

"""
    LangGraph开发流程：
        1- 定义State状态类，它是一个字典数据结构
        2- 定义Node节点函数，负责完成具体的任务
        3- 使用State状态类创建一个builder实例对象
        4- builder实例对象添加Node节点
        5- builder实例对象根据业务需求，将各个Node节点使用Edge边连起来
        6- 对builder实例对象进行编译compile，得到Graph图对象
        7- Graph图对象执行
"""

from typing import TypedDict
from langgraph.graph import StateGraph,START,END

# 1- 定义State状态类，它是一个字典数据结构
class ApplyState(TypedDict):
    reason: str # 离职原因
    name: str   # 离职人员
    flag: bool  # 是否真的要离职

    date: str   # 离职日期
    result: str # 主管沟通结果

# 2- 定义Node节点函数，负责完成具体的任务
def apply_func(state:ApplyState)->dict:
    turnover_reason = state["reason"]
    turnover_name = state["name"]
    print(f"{turnover_name}：要离职，原因是：{turnover_reason}")
    return {"flag":True}

def manager(state:ApplyState)->dict:
    return {"result":"不听劝，非得离职。上级主管意见：批准"}

def leave(state:ApplyState)->dict:
    return {"date":"2026-10-01"}

# 3- 使用State状态类创建一个builder实例对象
builder = StateGraph(ApplyState)

# 4- builder实例对象添加Node节点
# 注意：node的名称必须唯一
builder.add_node("apply_func_node",apply_func)
builder.add_node("manager_node",manager)
builder.add_node("leave_node",leave)

# 5- builder实例对象根据业务需求，将各个Node节点使用Edge边连起来
builder.add_edge(START,"apply_func_node")
builder.add_edge("apply_func_node","manager_node")
builder.add_edge("manager_node","leave_node")
builder.add_edge("leave_node",END)

# 6- 对builder实例对象进行编译compile，得到Graph图对象
graph = builder.compile()

# 7- Graph图对象执行
result = graph.invoke({"name":"小陈","reason":"钱少事多离家远"})
print(f"工作流执行结果：{result}")

# 8- 绘制LangGraph的流程图
graph.get_graph().draw_mermaid_png(output_file_path="LangGraph_基本使用.png")