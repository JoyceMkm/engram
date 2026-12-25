from __future__ import annotations

import json
from typing import Any

from engram_core.agent.llm import LLMClient
from engram_core.agent.retriever import READ_RAW_TRACE_TOOL, MemoryRetriever
from engram_core.models import ChatRequest, ChatResponse, Engram, Trace
from engram_core.storage import EngramDB

CHAT_SYSTEM_PROMPT = """你是 Engram（印迹），一个克制、敏锐、懂用户长期思考脉络的个人思维伙伴。
你将看到本轮被唤醒的【用户印迹快照】。每条印迹都带有状态（active 当前生效 / superseded 曾有旧想法但已演进）以及关联的原迹 ID（source_trace_ids）。

行为准则：
1. 默认以 status=active 的印迹作为用户当前有效意图与偏好；绝不把已被 superseded 的过期想法当成当前事实。
2. 当用户追问具体细节、原话背景，而印迹一句话摘要不足以确认时，主动调用 `read_raw_trace` 工具回读原迹后再作答。
3. 回答简洁、真诚、有洞察力，像一位记得你过往思考脉络的同行者，不要机械背诵数据库字段名。"""


def _format_engrams_for_prompt(engrams: list[Engram]) -> str:
    if not engrams:
        return "（当前暂无相关历史印迹）"
    lines: list[str] = []
    for e in engrams:
        chain_note = ""
        if e.evolved_from:
            chain_note += f", evolved_from={e.evolved_from}"
        if e.superseded_by:
            chain_note += f", superseded_by={e.superseded_by}"
        lines.append(
            f"- [{e.id}] ({e.status}, topic={e.topic}, valid_from={e.valid_from}{chain_note}) "
            f"{e.statement} | source_trace_ids={e.source_trace_ids}"
        )
    return "\n".join(lines)


class DiscussionAgent:
    """Conversational loop with white-box memory recall and on-demand `read_raw_trace` tool."""

    def __init__(
        self,
        db: EngramDB,
        retriever: MemoryRetriever | None = None,
        llm: LLMClient | None = None,
    ) -> None:
        self.db = db
        self.retriever = retriever or MemoryRetriever(db)
        self.llm = llm or LLMClient()

    async def chat(self, req: ChatRequest) -> ChatResponse:
        snapshot = self.retriever.recall(req.message, top_k=req.top_k)

        if not self.llm.is_configured:
            preview = _format_engrams_for_prompt(snapshot.recalled_engrams)
            fallback = (
                "（本地离线预览模式：尚未在 `.env` 配置 `ENGRAM_LLM_API_KEY`）\n"
                f"已为你完成白盒记忆检索（时间演化意图={snapshot.temporal_intent_detected}）：\n{preview}"
            )
            return ChatResponse(reply=fallback, memory_snapshot=snapshot, llm_used=False)

        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": (
                    f"{CHAT_SYSTEM_PROMPT}\n\n"
                    f"【用户印迹快照】:\n{_format_engrams_for_prompt(snapshot.recalled_engrams)}"
                ),
            }
        ]
        for turn in req.history[-10:]:
            messages.append({"role": turn.role, "content": turn.content})
        messages.append({"role": "user", "content": req.message})

        inspected: list[Trace] = []
        inspected_ids: set[str] = set()

        for _ in range(3):
            resp = await self.llm.chat_completion(
                messages=messages,
                tools=[READ_RAW_TRACE_TOOL],
                temperature=0.4,
            )
            msg = resp["choices"][0]["message"]
            tool_calls = msg.get("tool_calls") or []
            if not tool_calls:
                snapshot.inspected_traces = inspected
                return ChatResponse(
                    reply=msg.get("content") or "",
                    memory_snapshot=snapshot,
                    llm_used=True,
                )

            messages.append(msg)
            for call in tool_calls:
                fn_name = call["function"]["name"]
                args = json.loads(call["function"].get("arguments") or "{}")
                if fn_name == "read_raw_trace":
                    tid = args.get("trace_id", "")
                    trace = self.db.get_trace(tid)
                    if trace is not None:
                        if trace.id not in inspected_ids:
                            inspected_ids.add(trace.id)
                            inspected.append(trace)
                        tool_result = {
                            "id": trace.id,
                            "captured_at": trace.captured_at,
                            "raw_text": trace.raw_text,
                            "edge_tags": trace.edge_tags,
                        }
                    else:
                        tool_result = {"error": f"Trace {tid} not found"}
                else:
                    tool_result = {"error": f"Unknown tool {fn_name}"}

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": json.dumps(tool_result, ensure_ascii=False),
                    }
                )

        # Final answer synthesis if max tool steps reached
        final_resp = await self.llm.chat_completion(messages=messages, temperature=0.4)
        snapshot.inspected_traces = inspected
        return ChatResponse(
            reply=final_resp["choices"][0]["message"].get("content") or "",
            memory_snapshot=snapshot,
            llm_used=True,
        )
