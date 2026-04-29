from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
# ★追加：ファイルを読み込んで返すための機能をインポート
from fastapi.responses import FileResponse 

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class WordData(BaseModel):
    category: str
    word: str

def get_random_word(category_name, source_type):
    # （...今のコードのまま...）
    conn = sqlite3.connect("excuses.db")
    cursor = conn.cursor()
    if source_type == "all":
        cursor.execute("SELECT word FROM words WHERE category = ? ORDER BY RANDOM() LIMIT 1", (category_name,))
    else:
        cursor.execute("SELECT word FROM words WHERE category = ? AND source = ? ORDER BY RANDOM() LIMIT 1", (category_name, source_type))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else "（？？？）"

# ★変更：トップページ（/）にアクセスされたら、文字ではなく index.html を表示する
@app.get("/")
def read_root():
    return FileResponse("index.html")

# （...以下の /excuse や /add は今のコードのまま...）

@app.get("/excuse")
def generate_excuse(source_type: str = "all"):
    # ★変更：4つの要素をそれぞれ取得する
    where = get_random_word("where", source_type)
    who = get_random_word("who", source_type)
    what = get_random_word("what", source_type)
    action = get_random_word("action", source_type)

    # ★変更：ここで固定の助詞（で、が、を、ので）を挟んで合体させる！
    excuse_text = f"{where}で、{who}が、{what}を{action}ので、ちょっと抜けます！"

    return {
        "where": where,
        "who": who,
        "what": what,
        "action": action,
        "excuse": excuse_text
    }

@app.post("/add")
def add_word(data: WordData):
    conn = sqlite3.connect("excuses.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO words (category, word, source) VALUES (?, ?, ?)", (data.category, data.word, "user"))
    conn.commit()
    conn.close()
    
    return {"message": f"「{data.word}」を追加しました！"}