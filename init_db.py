import sqlite3

conn = sqlite3.connect("excuses.db")
cursor = conn.cursor()

cursor.execute('DROP TABLE IF EXISTS words')

cursor.execute('''
    CREATE TABLE IF NOT EXISTS words (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        word TEXT NOT NULL,
        source TEXT NOT NULL,
        UNIQUE(category, word, source)
    )
''')
try:
    conn.execute(
        "INSERT INTO words (category, word, source) VALUES (?, ?, ?)",
        (data.category, clean_word, "user"),
        )
    conn.commit()
except sqlite3.IntegrityError:
    raise HTTPException(status_code=409, detail="この単語はすでに登録されているよ！")

initial_data = [
    ("where", "自宅のトイレ", "default"), 
    ("where", "宇宙空間", "default"), 
    ("where", "近所のコンビニ", "default"),
    ("who", "私", "default"), 
    ("who", "飼い猫", "default"), 
    ("who", "AI", "default"),
    ("what", "Wi-Fiルーター", "default"), 
    ("what", "パソコン", "default"), 
    ("what", "UFO", "default"),
    ("action", "破壊した", "default"),
    ("action", "発見した", "default"),
    ("action", "召喚した", "default")
]

cursor.executemany("INSERT INTO words (category, word, source) VALUES (?, ?, ?)", initial_data)

conn.commit()
conn.close()

print("新しいデータベース（4項目・単語のみ）の準備が完了しました！")