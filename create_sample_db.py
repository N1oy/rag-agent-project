"""生成示例银行客户数据库 bank.db，供 Agent 的数据库查询工具使用。

用法：
    python create_sample_db.py
"""
import os
import sqlite3

from config import BASE_DIR

DB_PATH = os.path.join(BASE_DIR, "bank.db")


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE customers (
            id INTEGER PRIMARY KEY,
            name TEXT,
            age INTEGER,
            job TEXT,
            marital TEXT,
            balance REAL,
            subscribed TEXT
        )
        """
    )

    rows = [
        (1, "张伟", 28, "技术员", "未婚", 23500.5, "no"),
        (2, "李娜", 35, "教师", "已婚", 51200.0, "yes"),
        (3, "王强", 47, "工人", "已婚", 8200.0, "no"),
        (4, "刘洋", 52, "公务员", "已婚", 98000.0, "yes"),
        (5, "陈静", 24, "销售", "未婚", 15000.0, "no"),
        (6, "杨帆", 39, "经理", "已婚", 120000.0, "yes"),
        (7, "赵磊", 61, "退休", "已婚", 76000.0, "no"),
        (8, "孙丽", 33, "医生", "未婚", 88000.0, "yes"),
        (9, "周杰", 45, "个体户", "已婚", 43000.0, "no"),
        (10, "吴敏", 29, "设计师", "未婚", 32000.0, "no"),
        (11, "郑浩", 55, "技术员", "离异", 60500.0, "no"),
        (12, "冯雪", 42, "教师", "已婚", 71000.0, "yes"),
        (13, "蒋涛", 23, "学生", "未婚", 3000.0, "no"),
        (14, "韩梅", 50, "销售", "已婚", 46000.0, "no"),
        (15, "唐亮", 37, "公务员", "已婚", 67000.0, "no"),
        (16, "曹颖", 26, "护士", "未婚", 21000.0, "no"),
        (17, "许峰", 58, "工人", "已婚", 39000.0, "yes"),
        (18, "邓超", 31, "程序员", "未婚", 54000.0, "no"),
    ]
    cur.executemany(
        "INSERT INTO customers (id, name, age, job, marital, balance, subscribed) "
        "VALUES (?,?,?,?,?,?,?)",
        rows,
    )
    conn.commit()
    conn.close()
    print(f"bank.db 已生成：{DB_PATH}")
    print(f"共 {len(rows)} 条客户记录")


if __name__ == "__main__":
    main()
