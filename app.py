"""网页界面：知识库问答（RAG）与智能体助手（Agent）双模式。

用法：
    .venv\\Scripts\\python.exe -m streamlit run app.py
"""
import os

import streamlit as st

from config import DATA_DIR

st.set_page_config(page_title="知识库问答与智能体助手", page_icon=":material/menu_book:")

st.title("知识库问答与智能体助手")
st.caption("RAG 检索增强问答 · Agent 自主调用工具（天气 / 数据库 / 知识库 / 计算）")

# 会话状态初始化（每个模式独立的对话历史）
st.session_state.setdefault("mode", "知识库问答")
st.session_state.setdefault("chat_rag", [])
st.session_state.setdefault("chat_agent", [])


def rebuild_knowledge_base():
    import ingest

    with st.spinner("正在重建知识库..."):
        ingest.main()
    st.success("知识库重建完成")


with st.sidebar:
    st.header("设置")
    mode = st.segmented_control(
        "模式",
        options=["知识库问答", "智能体助手"],
        default="知识库问答",
        key="mode",
    )
    if st.button("重建知识库", icon=":material/refresh:"):
        rebuild_knowledge_base()
    st.caption("已放入的文档：")
    for f in os.listdir(DATA_DIR):
        st.write(f"- {f}")
    if st.button("清空对话", icon=":material/delete:"):
        st.session_state["chat_rag" if mode == "知识库问答" else "chat_agent"] = []
        st.rerun()

history_key = "chat_rag" if mode == "知识库问答" else "chat_agent"
history = st.session_state[history_key]

# 渲染历史消息
for m in history:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("steps"):
            with st.expander("查看工具调用过程"):
                st.code(m["steps"])

if mode == "知识库问答":
    placeholder = "输入问题，例如：定期存款和活期存款有什么区别"
else:
    placeholder = "输入任务，例如：北京今天天气怎么样？顺便查一下数据库里40岁以上客户有多少"

prompt = st.chat_input(placeholder, submit_mode="disable")

if prompt:
    history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        if mode == "知识库问答":
            try:
                from rag import ask

                with st.spinner("检索知识库中..."):
                    answer, hits = ask(prompt)
                st.markdown(answer)
                if hits:
                    st.caption("参考来源：" + "；".join(h["source"] for h in hits))
                steps_shown = None
            except Exception as e:
                st.error(f"出错了：{e}")
                answer, steps_shown = f"出错了：{e}", None
        else:
            try:
                from agent import run_agent_collect

                with st.spinner("智能体思考中..."):
                    steps, final = run_agent_collect(prompt)
                steps_shown = "\n\n".join(steps) if steps else None
                if steps:
                    with st.expander("查看工具调用过程"):
                        st.code(steps_shown)
                st.markdown(final)
                answer = final
            except Exception as e:
                st.error(f"出错了：{e}")
                answer, steps_shown = f"出错了：{e}", None

    history.append({"role": "assistant", "content": answer, "steps": steps_shown})
