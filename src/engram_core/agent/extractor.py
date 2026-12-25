from __future__ import annotations

import json

from engram_core.agent.llm import LLMClient
from engram_core.models import (
    Echo,
    Engram,
    EngramCreate,
    ExtractionDecision,
    Trace,
)
from engram_core.storage import EngramDB

EXTRACTOR_SYSTEM_PROMPT = """你是 Engram（印迹）的个人演化记忆整理器。
给定用户刚刚记录的一条【新闪念】以及系统检索到的【当前生效旧印迹】，请判断该如何更新长期印迹库。

严格输出 JSON 对象，格式如下：
{
  "decisions": [
    {
      "action": "NOOP" | "ADD" | "SUPERSEDE",
      "kind": "idea" | "plan" | "preference" | "belief",
      "topic": "简短主题域（2~8字，如：架构选型、存储演进、阅读习惯）",
      "statement": "独立完整、第三人称或第一人称规范化的一句话认知陈述",
      "target_engram_id": "当 action 为 SUPERSEDE 时必填被替代的旧印迹 id，否则为 null",
      "confidence": 0.9,
      "echo_question": "若该新闪念与某条旧印迹产生有趣的呼应或张力，给出一句启发讨论的追问；否则为 null"
    }
  ]
}

规则：
1. 纯寒暄、无信息量的情绪感叹输出 action = "NOOP"。
2. 若用户的计划、偏好或核心想法相比某条旧印迹发生了改变、修正或演进，必须使用 "SUPERSEDE" 并指明 target_engram_id，而不是重复 ADD 一条矛盾记录。
3. statement 必须忠实于原话，不捏造原话未提及的事实。"""


class MemoryExtractor:
    """Consolidates fleeting traces into versioned Engrams and proactive Echo sparks."""

    def __init__(self, db: EngramDB, llm: LLMClient | None = None) -> None:
        self.db = db
        self.llm = llm or LLMClient()

    async def process_trace(
        self,
        trace: Trace,
    ) -> tuple[list[Engram], list[str], Echo | None]:
        if not trace.worth_extracting or not self.llm.is_configured:
            return [], [], None

        related_active = self.db.search_engrams(
            trace.clean_text,
            include_superseded=False,
            limit=8,
        )
        active_context = [
            {
                "id": e.id,
                "kind": e.kind,
                "topic": e.topic,
                "statement": e.statement,
                "valid_from": e.valid_from,
            }
            for e in related_active
        ]
        user_prompt = (
            f"【新闪念】(id={trace.id}, captured_at={trace.captured_at}, tags={trace.edge_tags}):\n"
            f"{trace.clean_text}\n\n"
            f"【当前生效旧印迹】:\n{json.dumps(active_context, ensure_ascii=False, indent=2)}"
        )

        raw_result = await self.llm.structured_json(EXTRACTOR_SYSTEM_PROMPT, user_prompt)
        raw_decisions = raw_result.get("decisions", [])

        created: list[Engram] = []
        superseded_ids: list[str] = []
        created_echo: Echo | None = None

        for item in raw_decisions:
            decision = ExtractionDecision.model_validate(item)
            if decision.action == "NOOP" or not decision.statement.strip():
                continue

            payload = EngramCreate(
                kind=decision.kind,
                topic=decision.topic or (trace.edge_tags[0] if trace.edge_tags else "日常闪念"),
                statement=decision.statement,
                source_trace_ids=[trace.id],
                confidence=decision.confidence,
                valid_from=trace.captured_at,
            )

            if (
                decision.action == "SUPERSEDE"
                and decision.target_engram_id
                and self.db.get_engram(decision.target_engram_id) is not None
            ):
                eng = self.db.supersede_engram(decision.target_engram_id, payload)
                superseded_ids.append(decision.target_engram_id)
                created.append(eng)
            else:
                eng = self.db.add_engram(payload)
                created.append(eng)

            if decision.echo_question and created_echo is None:
                related_ids = [eng.id]
                if decision.target_engram_id:
                    related_ids.append(decision.target_engram_id)
                created_echo = self.db.insert_echo(
                    trigger_trace_id=trace.id,
                    related_engram_ids=related_ids,
                    prompt_question=decision.echo_question,
                )

        return created, superseded_ids, created_echo
