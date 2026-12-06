from src.db import get_user_by_email, get_connection

try:
    conn = get_connection()
    with conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id, email, name, role FROM users;")
            rows = cur.fetchall()
            for r in rows:
                print(f"id={r['id']} email={r['email']} name={r['name']} role={r['role']}")
    conn.close()
except Exception as e:
    print("DB ERROR:", e)
