"""
              开始
               |
            主管沟通
      |                  |
    离职               不离职
              |
             结束
"""
import random
from typing import TypedDict
from langgraph.graph import StateGraph,START,END

# 1- 定义State状态类，它是一个字典数据结构
class ApplyState(TypedDict):
    reason: str # 离职原因
    name: str   # 离职人员

    money_rate: float   # 沟通后的加薪幅度

    flag: bool  # 是否真的要离职
    date: str   # 离职时间

# 2- 定义Node节点函数，负责完成具体的任务
def manager(state:ApplyState)->dict:
    rate = random.Random().random()
    return {"money_rate":rate}

# 离职
def leave(state:ApplyState)->dict:
    return {"date":"2026-10-01"}

# 不离职
def not_leave(state:ApplyState)->dict:
    return {}

# 涨薪幅度的判断函数。不是节点
def judge_money(state:ApplyState)->str:
    rate = state["money_rate"]

    flag = "not"
    if rate<0.5:
        # 离职
        flag = "yes"
    else:
        # 不离职
        flag = "not"

    return flag

# 3- 使用State状态类创建一个builder实例对象
builder = StateGraph(ApplyState)

# 4- builder实例对象添加Node节点
builder.add_node("manager_node",manager)
builder.add_node("leave_node",leave)
builder.add_node("not_leave_node",not_leave)

# 5- builder实例对象根据业务需求，将各个Node节点使用Edge边连起来
builder.add_edge(START, "manager_node")

# 设置条件边
builder.add_conditional_edges(
"manager_node",
        judge_money,
{
            "yes":"leave_node",
            "not":"not_leave_node"
        }
)

builder.add_edge("leave_node",END)
builder.add_edge("not_leave_node",END)

# 6- 对builder实例对象进行编译compile，得到Graph图对象
graph = builder.compile()

# 7- Graph图对象执行
result = graph.invoke({"name":"小陈","reason":"钱少事多离家远"})
print(f"工作流执行结果：{result}")

# 8- 绘制LangGraph的流程图
graph.get_graph().draw_mermaid_png(output_file_path="LangGraph_条件边.png")