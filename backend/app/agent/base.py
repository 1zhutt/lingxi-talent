"""AgentRunner：统一执行/重试≤2/失败回落规则/留痕 llm_call_logs。"""

import time
from typing import Callable, Optional

from app.agent.llm import get_chat_model
from app.config import settings
from app.database import SessionLocal
from app.models.system import LLMCallLog


def _log(purpose: str, adapter: str, model: Optional[str], status: str,
         duration_ms: int, error: Optional[str], ref_type: Optional[str], ref_id: Optional[int]):
    """记录一次 AI 调用（独立 session，避免污染业务事务）。"""
    db = SessionLocal()
    try:
        db.add(LLMCallLog(purpose=purpose, adapter=adapter, model=model, status=status,
                          duration_ms=duration_ms, error_message=(error or "")[:500] or None,
                          ref_type=ref_type, ref_id=ref_id))
        db.commit()
    except Exception as e:
        # 留痕失败绝不能影响主流程（SQLite 写锁冲突时会抛 "database is locked"）
        print(f"[llm-log] write failed: {e}")
    finally:
        db.close()


def run_agent(purpose: str, chain: Optional[object], payload, rule_fn: Callable,
              ref_type: Optional[str] = None, ref_id: Optional[int] = None):
    """执行一条 LangChain 链，带重试 + 回落 + 留痕（所有 AI 调用的统一入口）。

    设计决策：
    - 最大重试 2 次（首次 + 重试 1 次），避免 ollama 偶发超时/解析失败直接中断主流程
    - chain=None 表示 AI_MODE=rule，直接走 rule_fn，记 adapter="rule"
    - 两次都失败 → 回落 rule_fn（保证主流程不挂），status="failed" 让审计能看到降级
    - 无论成功/重试/失败都写 llm_call_logs，前端 llm-logs 接口可查看调用历史
    """
    t0 = time.monotonic()
    if chain is None:
        out = rule_fn()
        _log(purpose, "rule", None, "success", int((time.monotonic() - t0) * 1000),
             None, ref_type, ref_id)
        return out

    last_err = None
    for attempt in range(2):  # 首次 + 重试1次
        try:
            out = chain.invoke(payload)
            _log(purpose, "ollama", settings.llm_model,
                 "success" if attempt == 0 else "retried",
                 int((time.monotonic() - t0) * 1000), None, ref_type, ref_id)
            return out
        except Exception as e:  # noqa: 任何模型/解析异常都进入重试与回落
            last_err = e

    out = rule_fn()
    _log(purpose, "rule", settings.llm_model, "failed",
         int((time.monotonic() - t0) * 1000), str(last_err), ref_type, ref_id)
    return out


def ollama_chain(prompt, schema):
    """构建 LangChain Runnable：prompt | ChatOllama.with_structured_output(schema)。

    rule 模式下返回 None（三个 Agent 拿到 None 后会各自走 rule_fn 降级）。
    with_structured_output 保证模型输出直接 Pydantic 校验，省去手动 JSON 解析。
    """
    model = get_chat_model()
    if model is None:
        return None
    return prompt | model.with_structured_output(schema)
