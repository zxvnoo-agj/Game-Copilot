import sqlite3
import os

db_path = "backend/data/game_copilot.db"
if not os.path.exists(db_path):
    print(f"数据库文件不存在: {db_path}")
    print("请检查数据库路径是否正确")
    exit(1)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 检查表是否存在
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='user_settings'")
if not cursor.fetchone():
    print("user_settings 表不存在")
    exit(1)

# 获取列信息
cursor.execute("PRAGMA table_info(user_settings)")
columns = cursor.fetchall()
print(f"user_settings 表结构 (共 {len(columns)} 列):")
for col in columns:
    print(f"  [{col[0]}] {col[1]} ({col[2]}) default={col[4]}")

# 查询所有设置
cursor.execute("SELECT * FROM user_settings")
rows = cursor.fetchall()

if not rows:
    print("\n数据库中没有用户设置记录")
else:
    print(f"\n找到 {len(rows)} 条设置记录:")
    col_names = [col[1] for col in columns]
    for row in rows:
        print(f"\n--- 记录 ID: {row[0]} ---")
        for i, val in enumerate(row):
            col_name = col_names[i] if i < len(col_names) else f"col_{i}"
            if "api_key" in col_name.lower() and val:
                print(f"  {col_name}: {'已设置' if val else '未设置'}")
            else:
                print(f"  {col_name}: {val}")

conn.close()
