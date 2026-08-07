"""两阶段检索：先用向量库粗召回 Top-K，再用大模型重排取 Top-N。

原理：向量检索擅长“广撒网”（召回），但可能混入相似但不相关的资料；
重排阶段让模型结合问题与资料内容做精排，提升最终进入 Prompt 的资料质量。
"""
import json
import re

from config import CHAT_MODEL, get_chat_client

_SYSTEM = (
    "你是一个信息检索重排器。根据【问题】判断哪些【资料】与问题最相关，"
    "并按相关度从高到低排序。只输出最相关的几个资料编号。"
)


def rerank_hits(query: str, hits: list, final_k: int = 3) -> list:
    """对粗召回结果用大模型重排；失败时退回原始顺序。"""
    if len(hits) <= final_k:
        return hits

    numbered = "\n".join(f"[{i}] {h['text'][:120]}" for i, h in enumerate(hits))
    prompt = (
        f"【问题】\n{query}\n\n【资料】\n{numbered}\n\n"
        f"请选出与问题最相关的 {final_k} 个资料编号，按相关度从高到低排列，"
        "只输出一个 JSON 数组，例如 [3, 0, 5]。不要输出其他内容。"
    )
    client = get_chat_client()
    try:
        resp = client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[
                {"role": "system", "content": _SYSTEM},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0,
            max_tokens=500,
        )
        content = resp.choices[0].message.content or ""
        match = re.search(r"\[[^\]]*\]", content)
        indices = json.loads(match.group(0)) if match else []
        ranked = [
            hits[i]
            for i in indices
            if isinstance(i, int) and 0 <= i < len(hits)
        ]
        return (ranked + hits)[:final_k]
    except Exception:
        return hits[:final_k]
