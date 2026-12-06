import sys
sys.stdout.reconfigure(encoding='utf-8')
from src.db import get_connection

conn = get_connection()
cur = conn.cursor()

# Supprimer les anciennes consultations (garder les 5 plus recentes)
cur.execute("""
    DELETE FROM consultations 
    WHERE id NOT IN (
        SELECT id FROM consultations ORDER BY created_at DESC LIMIT 5
    )
""")
deleted = cur.rowcount
conn.commit()
print(f"Supprime: {deleted} anciennes consultations")

cur.execute("SELECT id, crop, created_at FROM consultations ORDER BY created_at DESC")
rows = cur.fetchall()
print(f"Reste: {len(rows)} consultations")
for r in rows:
    print(f"  ID {r['id']}: {r['crop']} - {r['created_at']}")
conn.close()
