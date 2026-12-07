from contextlib import asynccontextmanager
from pathlib import Path
import sqlite3
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, StringConstraints
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

# ==========================================
# 1. パス・定数・型定義
# ==========================================
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "excuses.db"
INDEX_HTML_PATH = BASE_DIR / "index.html"

ExcuseCategory = Literal["where", "who", "what", "action"]
ExcuseSource = Literal["all", "default", "user"]

# 前後の空白を自動除去した上で、30文字以内の文字列のみ許可
CleanWordStr = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=30),
]

INITIAL_WORDS: list[tuple[ExcuseCategory, str, str]] = [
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
    ("action", "召喚した", "default"),
]


# ==========================================
# 2. リクエスト・レスポンスのデータ構造
# ==========================================
class WordCreateRequest(BaseModel):
    category: ExcuseCategory
    word: CleanWordStr


class ExcuseResponse(BaseModel):
    where: str
    who: str
    what: str
    action: str
    excuse: str


class MessageResponse(BaseModel):
    message: str


# ==========================================
# 3. データベース初期化・接続管理
# ==========================================
def initialize_database() -> None:
    """テーブルとインデックスを作成し、データが空の場合のみ初期単語を登録する"""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                word TEXT NOT NULL,
                source TEXT NOT NULL,
                UNIQUE(category, word)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_words_category_source
            ON words(category, source)
        """)

        word_count = conn.execute("SELECT COUNT(*) FROM words").fetchone()[0]
        if word_count == 0:
            conn.executemany(
                "INSERT INTO words (category, word, source) VALUES (?, ?, ?)",
                INITIAL_WORDS,
            )


def get_db_connection():
    """1リクエストにつき1つのDB接続を開き、処理終了後に確実に閉じる"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def fetch_random_word(
    conn: sqlite3.Connection,
    category: ExcuseCategory,
    source_type: ExcuseSource,
) -> str:
    """指定されたカテゴリとソースからランダムに単語を1つ取得する"""
    if source_type == "all":
        row = conn.execute(
            "SELECT word FROM words WHERE category = ? ORDER BY RANDOM() LIMIT 1",
            (category,),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT word FROM words WHERE category = ? AND source = ? ORDER BY RANDOM() LIMIT 1",
            (category, source_type),
        ).fetchone()

    return row["word"] if row else "（？？？）"


# ==========================================
# 4. アプリケーション起動設定・レート制限
# ==========================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="退室言い訳ジェネレーター", lifespan=lifespan)
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded):
    """レート制限超過時のレスポンス形式をFastAPI標準のdetail形式に統一する"""
    return JSONResponse(
        status_code=429,
        content={"detail": "投稿ペースが速すぎます。1分ほど待ってから再度お試しください。"},
    )


# ==========================================
# 5. APIエンドポイント
# ==========================================
@app.get("/")
def serve_index_page():
    return FileResponse(INDEX_HTML_PATH)


@app.get("/excuse", response_model=ExcuseResponse)
def generate_excuse(
    source_type: ExcuseSource = "all",
    conn: sqlite3.Connection = Depends(get_db_connection),
):
    where = fetch_random_word(conn, "where", source_type)
    who = fetch_random_word(conn, "who", source_type)
    what = fetch_random_word(conn, "what", source_type)
    action = fetch_random_word(conn, "action", source_type)

    excuse_text = f"{where}で、{who}が、{what}を{action}ので、ちょっと抜けます！"

    return ExcuseResponse(
        where=where,
        who=who,
        what=what,
        action=action,
        excuse=excuse_text,
    )


@app.post("/add", response_model=MessageResponse)
@limiter.limit("5/minute")
def register_word(
    request: Request,
    payload: WordCreateRequest,
    conn: sqlite3.Connection = Depends(get_db_connection),
):
    try:
        conn.execute(
            "INSERT INTO words (category, word, source) VALUES (?, ?, ?)",
            (payload.category, payload.word, "user"),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail=f"「{payload.word}」はそのカテゴリにすでに登録されています！",
        )

    return MessageResponse(message=f"「{payload.word}」を追加しました！")