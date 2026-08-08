# RAG + Agent 知识库问答项目

一个从零手写核心流程的 RAG（检索增强生成）+ Agent（函数调用）项目，用于秋招面试作品展示。

## 项目能做什么

- 把 `data/` 目录下的文档切块、向量化，存入本地向量库 Chroma
- 用户提问时先检索相关资料，再让大模型基于资料生成带出处的回答（RAG）
- Agent 模式下，模型可以自主决定调用知识库检索、天气查询、算术等工具（Function Calling）
- 提供 Streamlit 网页界面，支持上传文档与对话

## 技术栈

- 对话生成：DeepSeek（deepseek-v4-flash，OpenAI 兼容接口）
- 向量模型：本地 BAAI/bge-small-zh-v1.5（也可切换回百炼 text-embedding-v3）
- 向量库：Chroma（本地持久化）
- 界面：Streamlit
- 语言：Python

## 快速开始

```bash
# 1. 创建虚拟环境并安装依赖
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt

# 2. 配置密钥（复制 .env.example 为 .env 并填入 DeepSeek API Key）

# 3. 放入你的文档到 data/ 目录（支持 .txt / .md）

# 4. 建立知识库
python ingest.py

# 5. 命令行问答
python rag.py "定期存款和活期存款有什么区别"

# 6. 生成示例数据库（Agent 的数据库工具需要）
python create_sample_db.py

# 7. Agent 模式（可调用知识库 / 实时天气 / 数据库 / 算术工具）
python agent.py "帮我查一下知识库里定期存款的内容，顺便看看北京今天天气"
python agent.py "查一下数据库里年龄大于40岁的客户有多少个"

# 8. 网页界面
streamlit run app.py
```

## 目录结构

```text
.
├── config.py        # 配置：密钥、模型、切块参数
├── ingest.py        # 文档 → 切块 → 向量化 → 存入 Chroma
├── rag.py           # 检索 + 生成（RAG 核心）
├── agent.py         # Function Calling 循环（Agent 核心，含天气/数据库/知识库工具）
├── create_sample_db.py  # 生成示例银行客户数据库
├── app.py           # Streamlit 界面
├── data/            # 放你的文档
└── requirements.txt
```

## 面试怎么讲

- 为什么切块要有重叠？→ 防止语义在边界被切断
- 为什么用向量检索？→ 能匹配“语义相近”而不是“关键词相同”
- 检索结果不准怎么办？→ 调切块大小、加 Rerank 重排、调整 TOP_K
- Agent 怎么决定调哪个工具？→ Function Calling：模型根据工具描述输出 JSON，代码执行后回传结果，循环直到不再调用工具
- 与 Dify 的关系？→ 平时可用 Dify 拖拽提效；本项目手写核心流程，用于理解底层原理

## 评测与量化结果

知识库已扩充到 7 个文档、19 个文本块（银行理财、基金、保险、贷款、信用卡、黄金、外汇）。

运行评测：

```bash
python eval.py
```

当前结果（`eval_results.json`）：

- 检索命中率：100%（20/20）
- 回答准确率：85%（17/20，LLM 裁判 3 次投票取多数）

评测流程：每个问题先走完整 RAG 链路（向量粗召回 Top-10 → 大模型重排 Top-3 → 生成），
再用 DeepSeek 当裁判判断回答是否覆盖标准答案要点。

## 已实现功能

- RAG：切块（200 字 + 40 字重叠）→ 本地向量化（bge-small-zh-v1.5，512 维）→ Chroma 检索 → DeepSeek 生成（带来源）
- 两阶段检索：向量粗召回 + Rerank 重排（`rerank.py`）
- Agent：Function Calling，工具含知识库检索 / 实时天气（Open-Meteo 真实数据）/ SQLite 查询（只读 SELECT）/ 算术
- 网页界面：Streamlit 双模式（知识库问答 / 智能体助手），可展开查看工具调用过程

## 后续可扩展

- 多轮对话记忆压缩
- 云端部署 / Docker
- Dify 本地部署对照（需先安装 Docker）
