import sys
sys.stdout.reconfigure(encoding='utf-8')
from src.db import get_connection

conn = get_connection()
cur = conn.cursor()
cur.execute("SELECT id, crop, created_at FROM consultations ORDER BY id")
rows = cur.fetchall()
print(f"Total: {len(rows)} consultations")
for r in rows:
    print(f"  ID {r['id']}: {r['crop']} - {r['created_at']}")
conn.close()
