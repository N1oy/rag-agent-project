"""向量化统一入口：本地 ONNX 模型（默认，无需 GPU/大依赖）或百炼 API。"""
import os

from config import (
    BASE_DIR,
    DASHSCOPE_API_KEY,
    DASHSCOPE_BASE_URL,
    EMBEDDING_MODEL,
    EMBED_PROVIDER,
    LOCAL_EMBED_MODEL,
)

_local_model = None
_MODEL_CACHE = os.path.join(BASE_DIR, "models")


def _get_local_model():
    global _local_model
    if _local_model is None:
        from fastembed import TextEmbedding

        os.makedirs(_MODEL_CACHE, exist_ok=True)
        _local_model = TextEmbedding(
            model_name=LOCAL_EMBED_MODEL, cache_dir=_MODEL_CACHE
        )
    return _local_model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """把一批文本转成向量。"""
    if EMBED_PROVIDER == "local":
        return [v.tolist() for v in _get_local_model().embed(texts)]

    # 百炼 API 模式
    from openai import OpenAI

    client = OpenAI(api_key=DASHSCOPE_API_KEY, base_url=DASHSCOPE_BASE_URL)
    resp = client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return [item.embedding for item in resp.data]
