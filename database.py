"""SQLite persistence for PlacementAI."""
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path("placementai.db")

@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS documents(
            id TEXT PRIMARY KEY, filename TEXT NOT NULL, filepath TEXT NOT NULL,
            size_bytes INTEGER NOT NULL DEFAULT 0, uploaded_at TEXT NOT NULL,
            pages INTEGER DEFAULT 0, chunks INTEGER DEFAULT 0, status TEXT NOT NULL DEFAULT 'Processed'
        );
        CREATE TABLE IF NOT EXISTS conversations(
            id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT NOT NULL,
            role TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS quiz_attempts(
            id TEXT PRIMARY KEY, subject TEXT NOT NULL, topic TEXT DEFAULT '',
            difficulty TEXT NOT NULL, total INTEGER NOT NULL, correct INTEGER NOT NULL,
            percentage REAL NOT NULL, duration_seconds INTEGER DEFAULT 0, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS quiz_answers(
            id INTEGER PRIMARY KEY AUTOINCREMENT, attempt_id TEXT NOT NULL,
            question TEXT NOT NULL, selected TEXT, correct TEXT NOT NULL,
            topic TEXT DEFAULT '', is_correct INTEGER NOT NULL,
            FOREIGN KEY(attempt_id) REFERENCES quiz_attempts(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS interview_sessions(
            id TEXT PRIMARY KEY, interview_type TEXT, score REAL DEFAULT 0,
            total_questions INTEGER DEFAULT 0, created_at TEXT NOT NULL, status TEXT DEFAULT 'completed'
        );
        CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id);
        CREATE INDEX IF NOT EXISTS idx_quiz_created ON quiz_attempts(created_at);
        """)
        # Safe, additive migration for document metadata.
        cols = {r["name"] for r in c.execute("PRAGMA table_info(documents)")}
        if "pages" not in cols: c.execute("ALTER TABLE documents ADD COLUMN pages INTEGER DEFAULT 0")
        if "chunks" not in cols: c.execute("ALTER TABLE documents ADD COLUMN chunks INTEGER DEFAULT 0")

def add_document(row):
    with db() as c:
        c.execute("""INSERT OR REPLACE INTO documents
        (id,filename,filepath,size_bytes,uploaded_at,pages,chunks,status)
        VALUES(?,?,?,?,?,?,?,?)""", tuple(row[k] for k in
        ("id","filename","filepath","size_bytes","uploaded_at","pages","chunks","status")))

def list_documents(search=""):
    with db() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM documents WHERE filename LIKE ? ORDER BY uploaded_at DESC",
            (f"%{search}%",)).fetchall()]

def delete_document(doc_id):
    with db() as c:
        c.execute("DELETE FROM documents WHERE id=?", (doc_id,))

def create_conversation(title, conversation_id, now):
    with db() as c:
        c.execute("INSERT INTO conversations(id,title,created_at,updated_at) VALUES(?,?,?,?)",
                  (conversation_id,title,now,now))

def list_conversations(search=""):
    with db() as c:
        return [dict(r) for r in c.execute("""
        SELECT c.*, COUNT(m.id) AS message_count FROM conversations c
        LEFT JOIN messages m ON m.conversation_id=c.id
        WHERE c.title LIKE ? OR EXISTS(
          SELECT 1 FROM messages x WHERE x.conversation_id=c.id AND x.content LIKE ?)
        GROUP BY c.id ORDER BY c.updated_at DESC
        """, (f"%{search}%",f"%{search}%")).fetchall()]

def get_messages(conversation_id):
    with db() as c:
        return [dict(r) for r in c.execute(
            "SELECT role,content,created_at FROM messages WHERE conversation_id=? ORDER BY id",
            (conversation_id,)).fetchall()]

def save_message(conversation_id, role, content, now):
    with db() as c:
        c.execute("INSERT INTO messages(conversation_id,role,content,created_at) VALUES(?,?,?,?)",
                  (conversation_id,role,content,now))
        c.execute("UPDATE conversations SET updated_at=? WHERE id=?", (now,conversation_id))

def rename_conversation(conversation_id, title):
    with db() as c:
        c.execute("UPDATE conversations SET title=? WHERE id=?", (title,conversation_id))

def delete_conversation(conversation_id):
    with db() as c:
        c.execute("DELETE FROM conversations WHERE id=?", (conversation_id,))

def clear_conversations():
    with db() as c:
        c.execute("DELETE FROM conversations")

def save_quiz_attempt(attempt, answers):
    with db() as c:
        c.execute("""INSERT INTO quiz_attempts
        (id,subject,topic,difficulty,total,correct,percentage,duration_seconds,created_at)
        VALUES(?,?,?,?,?,?,?,?,?)""", tuple(attempt[k] for k in
        ("id","subject","topic","difficulty","total","correct","percentage","duration_seconds","created_at")))
        c.executemany("""INSERT INTO quiz_answers
        (attempt_id,question,selected,correct,topic,is_correct) VALUES(?,?,?,?,?,?)""",
        [(attempt["id"],a["question"],a.get("selected"),a["correct"],a.get("topic",""),int(a["is_correct"])) for a in answers])

def save_interview_session(row):
    with db() as c:
        c.execute("""INSERT OR REPLACE INTO interview_sessions
        (id,interview_type,score,total_questions,created_at,status) VALUES(?,?,?,?,?,?)""",
        tuple(row[k] for k in ("id","interview_type","score","total_questions","created_at","status")))

def analytics_data():
    with db() as c:
        one = lambda q: c.execute(q).fetchone()[0]
        return {
            "documents": one("SELECT COUNT(*) FROM documents"),
            "conversations": one("SELECT COUNT(*) FROM conversations"),
            "quiz_attempts": one("SELECT COUNT(*) FROM quiz_attempts"),
            "questions_answered": one("SELECT COALESCE(SUM(total),0) FROM quiz_attempts"),
            "average_score": one("SELECT COALESCE(AVG(percentage),0) FROM quiz_attempts"),
            "interviews": one("SELECT COUNT(*) FROM interview_sessions WHERE status='completed'"),
            "quiz_trend": [dict(r) for r in c.execute("SELECT created_at,percentage,subject FROM quiz_attempts ORDER BY created_at").fetchall()],
            "subjects": [dict(r) for r in c.execute("SELECT subject,AVG(percentage) AS average,COUNT(*) AS attempts FROM quiz_attempts GROUP BY subject ORDER BY average DESC").fetchall()],
            "interviews_trend": [dict(r) for r in c.execute("SELECT created_at,score,interview_type FROM interview_sessions WHERE status='completed' ORDER BY created_at").fetchall()],
            "activity": [dict(r) for r in c.execute("""
              SELECT day, SUM(n) AS activity FROM (
                SELECT substr(created_at,1,10) day, COUNT(*) n FROM messages GROUP BY day
                UNION ALL SELECT substr(created_at,1,10), COUNT(*) FROM quiz_attempts GROUP BY 1
                UNION ALL SELECT substr(created_at,1,10), COUNT(*) FROM interview_sessions GROUP BY 1
              ) GROUP BY day ORDER BY day DESC LIMIT 30
            """).fetchall()],
            "chunks": one("SELECT COALESCE(SUM(chunks),0) FROM documents"),
            "pages": one("SELECT COALESCE(SUM(pages),0) FROM documents")
        }

init_db()
