"""项目配置：从 .env 读取密钥与模型名（对话用 DeepSeek，向量化用本地或百炼）。"""
import os

from dotenv import load_dotenv

load_dotenv()

# ---- 向量化（Embedding）：默认本地模型，也可切换回百炼 ----
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
DASHSCOPE_BASE_URL = os.getenv(
    "DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-v3")
EMBED_PROVIDER = os.getenv("EMBED_PROVIDER", "local")  # local | dashscope
LOCAL_EMBED_MODEL = os.getenv("LOCAL_EMBED_MODEL", "BAAI/bge-small-zh-v1.5")

# ---- 两阶段检索 ----
RERANK = os.getenv("RERANK", "true").lower() == "true"
RERANK_RECALL_K = int(os.getenv("RERANK_RECALL_K", "10"))

# ---- 对话生成（Chat）：默认 DeepSeek ----
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
CHAT_BASE_URL = os.getenv("CHAT_BASE_URL", "https://api.deepseek.com")
CHAT_MODEL = os.getenv("CHAT_MODEL", "deepseek-v4-flash")

# 路径（基于当前文件所在目录）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CHROMA_DIR = os.path.join(BASE_DIR, "chroma_db")

# RAG 参数
CHUNK_SIZE = 200          # 每块文本约 200 字
CHUNK_OVERLAP = 40        # 相邻块重叠 40 字，避免信息被切断
TOP_K = 3                 # 每次检索返回最相关的 3 段


def get_chat_client():
    """对话客户端（默认指向 DeepSeek）。"""
    from openai import OpenAI

    return OpenAI(api_key=DEEPSEEK_API_KEY, base_url=CHAT_BASE_URL)


def get_embed_client():
    """百炼向量化客户端（仅 EMBED_PROVIDER=dashscope 时使用）。"""
    from openai import OpenAI

    return OpenAI(api_key=DASHSCOPE_API_KEY, base_url=DASHSCOPE_BASE_URL)
