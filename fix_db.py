import psycopg2

conn = psycopg2.connect('postgresql://postgres:admin@localhost:5432/agri_agent_rag')
cur = conn.cursor()
cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS language VARCHAR(10) DEFAULT 'fr'")
conn.commit()
print("Column 'language' added")

cur.execute("SELECT id, email, language FROM users")
for r in cur.fetchall():
    print(r)

conn.close()
