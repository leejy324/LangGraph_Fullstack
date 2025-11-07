import os
from pydantic import BaseModel, Field
from typing import Any, Optional

# 在 LangChain/LangGraph 中，RunnableConfig是一个标准的配置对象，用于在不同的运行阶段传递配置信息
from langchain_core.runnables import RunnableConfig

# 定义了一个 Configuration 类，继承自 Pydantic 的 BaseModel，用于管理 AI Agent 的各种配置参数
class Configuration(BaseModel):
    """The configuration for the agent."""

    # "gemini-2.0-flash" - 生成查询的模型
    query_generator_model: str = Field(
        default="gemini-2.0-flash",
        metadata={
            "description": "The name of the language model to use for the agent's query generation."
        },
    )

    # "gemini-1.5-flash" - 反思阶段的模型
    reflection_model: str = Field(
        default="gemini-1.5-flash",
        metadata={
            "description": "The name of the language model to use for the agent's reflection."
        },
    )

    # "gemini-1.5-pro" - 生成最终答案的模型
    answer_model: str = Field(
        default="gemini-1.5-pro",
        metadata={
            "description": "The name of the language model to use for the agent's answer."
        },
    )

    # 初始搜索查询数量
    number_of_initial_queries: int = Field(
        default=3,
        metadata={"description": "The number of initial search queries to generate."},
    )

    # 最大研究循环次数
    max_research_loops: int = Field(
        default=2,
        metadata={"description": "The maximum number of research loops to perform."},
    )

    

    #  @classmethod = 装饰器，告诉 Python 这个方法接收 cls 而不是 self
    @classmethod
    # from_runnable_config是一个类方法
    # 这个函数就是"智能读取配置的工具"，会自动找最好的配置来源。优先级：1. 环境变量（全局设置）> 2. 临时传入（本次设置）> 3. 默认值（保底设置）
    def from_runnable_config(
        # cls 是一个特殊参数，代表类本身（而不是类的实例）。例如，在一个自定义的Person类里，self = 具体的人（张三、李四），cls = Person 类本身
        # Optional[RunnableConfig] = "可以给我配置包，也可以不给"
        cls, config: Optional[RunnableConfig] = None
    ) -> "Configuration":
        
        """Create a Configuration instance from a RunnableConfig."""
          # 第1步：检查有没有临时要求；若有临时要求，就优先使用
        configurable = (
            config["configurable"] if config and "configurable" in config else {}
        )

        # Get raw values from environment or config
         # 第2步：收集所有可能的设置
         # 这是一行"字典推导式"，会创建一个字典，把所有配置字段对应的值找出来，优先从环境变量找（os.environ.get(字段.upper())），没有就从配置里找（configurable.get(字段)）
        raw_values: dict[str, Any] = {
            name: os.environ.get(name.upper(), configurable.get(name))

            # 遍历 Configuration 类（cls就是指代Configuration类本身）中定义的所有字段名称
            # 例如，cls.model_fields.keys() = ['query_generator_model', 'max_research_loops', 'answer_model']
            # 第一次循环：name = 'query_generator_model'
            # 第二次循环：name = 'max_research_loops'
            # 第三次循环：name = 'answer_model'
            for name in cls.model_fields.keys()
        }

        # 第3步：去掉空的设置，用默认值
        # Filter out None values
        values = {k: v for k, v in raw_values.items() if v is not None}

        # **values = 解包成关键字参数，把字典的键值对变成关键字参数，{"a": 1, "b": 2} → a=1, b=2
        return cls(**values)
