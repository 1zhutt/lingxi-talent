"""RuleModel：把 rule 抽取函数包装为 LangChain Runnable，与 ChatOllama 同接口。"""

from langchain_core.runnables import Runnable

from app.agent.rule_impl import extract_resume_fields


class RuleModel(Runnable):
    """实现 LangChain Runnable 接口的"规则模型"，输入简历全文，输出 ResumeFields dict。"""

    def invoke(self, input, config=None, **kwargs):
        return extract_resume_fields(input).model_dump()
