from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypedDict

from langgraph.graph import add_messages
from typing_extensions import Annotated


import operator


class OverallState(TypedDict):
    messages: Annotated[list, add_messages]

    # 状态合并策略：operator.add 告诉 LangGraph 当多个节点更新同一个字段时，使用加法操作来合并这些更新
    # 当多个节点生成搜索查询时，将所有查询追加到一个列表中
    search_query: Annotated[list, operator.add]

    # 不同节点的搜索结果会被累积到列表中
    web_research_result: Annotated[list, operator.add]

    # 收集的信息源会被合并到一个列表
    sources_gathered: Annotated[list, operator.add]
    initial_search_query_count: int
    max_research_loops: int
    research_loop_count: int
    reasoning_model: str


class ReflectionState(TypedDict):
    is_sufficient: bool
    knowledge_gap: str
    follow_up_queries: Annotated[list, operator.add]
    research_loop_count: int
    number_of_ran_queries: int


class Query(TypedDict):
    query: str
    rationale: str


class QueryGenerationState(TypedDict):
    search_query: list[Query]


class WebSearchState(TypedDict):
    search_query: str
    id: str

# 这段代码定义了一个数据类，用于存储搜索状态的输出
# kw_only=True：强制所有参数必须通过关键字传递，不能使用位置参数
# 这就是位置参数的使用方式：output = SearchStateOutput("搜索结果摘要")  # 会报错
@dataclass(kw_only=True)
class SearchStateOutput:
    # field(default=None)：使用 dataclasses.field 指定默认值为 None
    running_summary: str = field(default=None)  # Final report
