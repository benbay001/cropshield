import sys
sys.stdout.reconfigure(encoding='utf-8')
from src.db import get_connection

conn = get_connection()
cur = conn.cursor()
cur.execute("SELECT id, answer, question FROM consultations ORDER BY id DESC LIMIT 3")
rows = cur.fetchall()
for r in rows:
    print(f"--- ID {r['id']} ---")
    print(f"  question: {repr(r['question'][:150])}")
    print(f"  answer: {repr(r['answer'][:200])}")
    print(f"  answer_len: {len(r['answer'])}")
conn.close()
