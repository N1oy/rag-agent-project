"""第一步：把 data/ 目录下的文档切块、向量化，存入本地向量库 Chroma。

用法：
    python ingest.py
"""
import glob
import os

import chromadb

from config import CHROMA_DIR, CHUNK_OVERLAP, CHUNK_SIZE, DATA_DIR
from embed import embed_texts


def read_docs(data_dir: str):
    """读取 data/ 下所有 .txt / .md 文件，返回 [(路径, 全文)]。"""
    docs = []
    for pattern in ("*.txt", "*.md"):
        for path in glob.glob(os.path.join(data_dir, pattern)):
            with open(path, "r", encoding="utf-8") as f:
                docs.append((path, f.read()))
    return docs


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP):
    """把长文本切成小块，块与块之间保留重叠，防止语义被切断。"""
    text = text.strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = end - overlap
    return chunks


def main():
    docs = read_docs(DATA_DIR)
    if not docs:
        print(f"未在 {DATA_DIR} 找到任何 .txt/.md 文档，请先放入资料。")
        return

    chunks = []  # [(source, chunk_index, text)]
    for path, text in docs:
        for i, chunk in enumerate(chunk_text(text)):
            chunks.append((os.path.basename(path), i, chunk))
    print(f"共 {len(docs)} 个文档，切出 {len(chunks)} 个文本块")

    # 批量向量化（本地模型或百炼 API）
    texts = [c for _, _, c in chunks]
    embeddings = embed_texts(texts)
    print(f"向量化完成，维度: {len(embeddings[0])}")

    # 写入 Chroma
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = chroma_client.get_or_create_collection("docs")
    collection.upsert(
        ids=[str(i) for i in range(len(chunks))],
        embeddings=embeddings,
        documents=[c for _, _, c in chunks],
        metadatas=[{"source": src, "chunk": idx} for src, idx, _ in chunks],
    )
    print(f"已写入向量库 {CHROMA_DIR}，共 {len(chunks)} 条")


if __name__ == "__main__":
    main()
