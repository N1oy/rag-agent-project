"""第二步：RAG 问答。检索知识库 → 拼 Prompt → 生成带出处的回答。

用法：
    python rag.py "定期存款和活期存款有什么区别"
"""
import sys

import chromadb

from config import (
    CHAT_MODEL,
    CHROMA_DIR,
    RERANK,
    RERANK_RECALL_K,
    TOP_K,
    get_chat_client,
)
from embed import embed_texts

# Windows 控制台可能不支持 emoji，设置容错（不影响中文）
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")


def retrieve(query: str, top_k: int = TOP_K):
    """把问题向量化，从 Chroma 检索最相关的 top_k 段资料。"""
    qvec = embed_texts([query])[0]

    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = chroma_client.get_collection("docs")
    result = collection.query(query_embeddings=[qvec], n_results=top_k)

    hits = []
    for doc, meta, dist in zip(
        result["documents"][0], result["metadatas"][0], result["distances"][0]
    ):
        hits.append({"text": doc, "source": meta["source"], "distance": round(dist, 4)})
    return hits


def ask(query: str):
    """检索 + 生成回答，返回 (回答, 命中的资料)。"""
    # 两阶段检索：先粗召回更多候选，再用大模型重排取 TOP_K
    hits = retrieve(query, RERANK_RECALL_K)
    if RERANK:
        from rerank import rerank_hits

        hits = rerank_hits(query, hits, TOP_K)
    context = "\n\n".join(
        f"[来源:{h['source']}]\n{h['text']}" for h in hits
    )
    prompt = (
        "你是一个严谨的知识库问答助手。请只根据下面给出的【资料】回答用户问题；"
        "如果资料里没有相关信息，请直接回答“资料中未找到相关内容”。\n\n"
        f"【资料】\n{context}\n\n"
        f"【问题】\n{query}"
    )
    client = get_chat_client()
    resp = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    return resp.choices[0].message.content, hits


def main():
    query = sys.argv[1] if len(sys.argv) > 1 else input("请输入问题: ")
    answer, hits = ask(query)
    print("\n===== 回答 =====\n")
    print(answer)
    print("\n===== 参考来源 =====\n")
    for h in hits:
        print(f"  [{h['source']}] 距离 {h['distance']}: {h['text'][:60]}...")


if __name__ == "__main__":
    main()
