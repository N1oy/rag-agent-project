"""项目评测：检索命中率 + 回答准确率（用大模型当裁判）。

用法：
    .venv\\Scripts\\python.exe eval.py
"""
import json
import os
import sys

from config import BASE_DIR, CHAT_MODEL, get_chat_client
from rag import ask

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")

QUESTIONS_PATH = os.path.join(BASE_DIR, "eval_questions.json")
RESULT_PATH = os.path.join(BASE_DIR, "eval_results.json")


def judge(question: str, gold_answer: str, model_answer: str) -> bool:
    """让大模型判断回答是否覆盖了标准答案要点（单次）。"""
    client = get_chat_client()
    prompt = (
        "你是评测裁判。判断模型的回答是否准确、完整地覆盖了标准答案的核心要点。"
        "只要模型回答包含了标准答案的所有核心要点且没有事实错误，就输出 1；"
        "个别用词或表述与标准答案不同不算错；只有遗漏要点或存在事实错误时才输出 0。"
        "只输出 JSON：{\"score\": 0 或 1, \"reason\": \"简短原因\"}。\n\n"
        f"【问题】{question}\n"
        f"【标准答案要点】{gold_answer}\n"
        f"【模型回答】{model_answer}"
    )
    try:
        resp = client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0,
            max_tokens=1000,
        )
        content = resp.choices[0].message.content or "{}"
        import re

        match = re.search(r"\{.*\}", content, re.S)
        data = json.loads(match.group(0)) if match else {}
        return int(data.get("score", 0)) == 1
    except Exception:
        return False


def judge_majority(question: str, gold_answer: str, model_answer: str, rounds: int = 3) -> tuple[bool, list[bool]]:
    """多次评测取多数，降低裁判模型自身波动带来的误差。"""
    votes = [judge(question, gold_answer, model_answer) for _ in range(rounds)]
    return sum(votes) >= (rounds + 1) // 2, votes


def main():
    with open(QUESTIONS_PATH, "r", encoding="utf-8") as f:
        questions = json.load(f)

    results = []
    retrieval_hits = 0
    answer_passes = 0

    for i, q in enumerate(questions, 1):
        print(f"[{i}/{len(questions)}] {q['question']}")
        try:
            answer, hits = ask(q["question"])
        except Exception as e:
            print(f"   回答失败：{e}")
            results.append({**q, "answer": "", "retrieval_hit": False, "answer_pass": False})
            continue

        retrieved_text = " ".join(h["text"] for h in hits)
        retrieval_hit = any(kw in retrieved_text for kw in q["keywords"])
        answer_pass, votes = judge_majority(q["question"], q["answer"], answer)
        retrieval_hits += int(retrieval_hit)
        answer_passes += int(answer_pass)
        results.append(
            {
                **q,
                "answer": answer,
                "retrieval_hit": retrieval_hit,
                "answer_pass": answer_pass,
                "judge_votes": votes,
            }
        )
        print(f"   检索命中: {retrieval_hit}  回答通过: {answer_pass}")

    n = len(questions)
    summary = {
        "total": n,
        "retrieval_hit_rate": round(retrieval_hits / n, 3),
        "answer_accuracy": round(answer_passes / n, 3),
    }
    with open(RESULT_PATH, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "results": results}, f, ensure_ascii=False, indent=2)

    print("\n===== 评测汇总 =====")
    print(f"题目总数: {n}")
    print(f"检索命中率: {retrieval_hits}/{n} = {summary['retrieval_hit_rate']:.1%}")
    print(f"回答准确率: {answer_passes}/{n} = {summary['answer_accuracy']:.1%}")
    print(f"详细结果已保存: {RESULT_PATH}")


if __name__ == "__main__":
    main()
