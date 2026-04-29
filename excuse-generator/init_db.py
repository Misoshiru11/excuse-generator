import sqlite3

conn = sqlite3.connect("excuses.db")
cursor = conn.cursor()

cursor.execute('DROP TABLE IF EXISTS words')

cursor.execute('''
    CREATE TABLE words (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT,
        word TEXT,
        source TEXT 
    )
''')

# ★変更：助詞を外した単語だけのデータに変更。さらに「action（何をした）」を追加！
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