"""第三步：Agent。让模型自己决定调用哪些工具（Function Calling 循环）。

用法：
    python agent.py "帮我查一下知识库里定期存款的内容，顺便看看北京今天天气"
    python agent.py "查一下数据库里年龄大于40岁的客户有多少个"
"""
import json
import os
import sqlite3
import sys
import urllib.parse
import urllib.request

from config import BASE_DIR, CHAT_MODEL, get_chat_client
from rag import retrieve

# Windows 控制台可能不支持 emoji，设置容错（遇到打不出的字符用 ? 代替，不影响中文）
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")

# ---------- 工具：天气（真实接口 Open-Meteo，免费无需 key） ----------
_CITY_COORDS = {
    "北京": (39.9042, 116.4074),
    "上海": (31.2304, 121.4737),
    "广州": (23.1291, 113.2644),
    "深圳": (22.5431, 114.0579),
    "杭州": (30.2741, 120.1551),
    "成都": (30.5728, 104.0668),
    "武汉": (30.5928, 114.3055),
    "西安": (34.3416, 108.9398),
    "南京": (32.0603, 118.7969),
    "重庆": (29.5630, 106.5516),
    "天津": (39.3434, 117.3616),
    "苏州": (31.2989, 120.5853),
}

_WEATHER_CODE = {
    0: "晴",
    1: "基本晴朗",
    2: "多云",
    3: "阴天",
    45: "雾",
    48: "雾凇",
    51: "毛毛雨",
    53: "小雨",
    55: "中雨",
    61: "小雨",
    63: "中雨",
    65: "大雨",
    71: "小雪",
    73: "中雪",
    75: "大雪",
    80: "阵雨",
    81: "强阵雨",
    82: "暴雨",
    95: "雷阵雨",
    96: "雷阵雨伴冰雹",
    99: "强雷暴伴冰雹",
}


def _geocode(city: str):
    """兜底：调用 Open-Meteo 地理编码接口解析未知城市。"""
    url = (
        "https://geocoding-api.open-meteo.com/v1/search?name="
        + urllib.parse.quote(city)
        + "&count=1&language=zh&format=json"
    )
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        if data.get("results"):
            return data["results"][0]["latitude"], data["results"][0]["longitude"]
    except Exception:
        pass
    return None


def tool_get_weather(city: str):
    """工具：查询某个城市的实时天气（真实数据）。"""
    coord = _CITY_COORDS.get(city) or _geocode(city)
    if not coord:
        return {"error": f"未找到城市：{city}"}
    lat, lon = coord
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        "&current=temperature_2m,weather_code,wind_speed_10m"
        "&timezone=auto"
    )
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        cur = data["current"]
        return {
            "city": city,
            "weather": _WEATHER_CODE.get(cur["weather_code"], "未知"),
            "temperature_c": cur["temperature_2m"],
            "wind_speed_kmh": cur["wind_speed_10m"],
        }
    except Exception as e:
        return {"error": f"天气接口调用失败：{e}"}


# ---------- 工具：数据库查询（真实 SQLite，只读 SELECT） ----------
DB_PATH = os.path.join(BASE_DIR, "bank.db")


def tool_query_database(sql: str):
    """工具：对示例银行客户库执行只读 SELECT 查询。"""
    sql = sql.strip().rstrip(";").strip()
    if not sql.upper().startswith("SELECT"):
        return {"error": "只允许执行 SELECT 查询"}
    if not os.path.exists(DB_PATH):
        return {"error": "数据库不存在，请先运行 python create_sample_db.py"}
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cur = conn.execute(sql)
        rows = [dict(row) for row in cur.fetchmany(20)]
        conn.close()
        return {"rows": rows, "row_count": len(rows)}
    except Exception as e:
        return {"error": f"SQL 执行失败：{e}"}


def tool_search_knowledge(query: str):
    """工具：检索知识库。"""
    hits = retrieve(query)
    return {"results": [{"source": h["source"], "text": h["text"][:200]} for h in hits]}


def tool_add_numbers(a: float, b: float):
    """工具：简单算术，演示数字计算。"""
    return {"result": a + b}


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": "从知识库中检索相关资料",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "要检索的问题"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询某个城市的实时天气",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名，如 北京"}
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "query_database",
            "description": "对银行客户数据库执行只读 SELECT 查询，可用于统计客户数量、年龄分布、余额等",
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {"type": "string", "description": "一条 SELECT 语句"}
                },
                "required": ["sql"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_numbers",
            "description": "计算两个数字的和",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"},
                },
                "required": ["a", "b"],
            },
        },
    },
]


TOOL_IMPL = {
    "search_knowledge": lambda args: tool_search_knowledge(args["query"]),
    "get_weather": lambda args: tool_get_weather(args["city"]),
    "query_database": lambda args: tool_query_database(args["sql"]),
    "add_numbers": lambda args: tool_add_numbers(args["a"], args["b"]),
}


def run_agent_collect(user_query: str, max_steps: int = 5):
    """运行 Agent，返回 (步骤列表, 最终回答)。命令行与网页端共用。"""
    client = get_chat_client()
    messages = [{"role": "user", "content": user_query}]
    steps: list[str] = []

    for step in range(max_steps):
        resp = client.chat.completions.create(
            model=CHAT_MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        msg = resp.choices[0].message

        if not msg.tool_calls:
            return steps, msg.content or ""

        lines = [f"[第 {step + 1} 步] 模型决定调用 {len(msg.tool_calls)} 个工具"]
        messages.append(msg)  # 把带 tool_calls 的助手消息加入历史
        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments or "{}")
            result = TOOL_IMPL[name](args)
            lines.append(
                f"  -> {name}({args}) = {json.dumps(result, ensure_ascii=False)}"
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, ensure_ascii=False),
                }
            )
        steps.append("\n".join(lines))

    return steps, "达到最大步数，停止。"


def run_agent(user_query: str, max_steps: int = 5):
    """命令行入口：打印步骤与最终回答。"""
    steps, final = run_agent_collect(user_query, max_steps)
    for s in steps:
        print(s)
    print("===== 最终回答 =====\n")
    print(final)


if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "帮我查一下知识库里关于定期存款的内容"
    run_agent(query)
