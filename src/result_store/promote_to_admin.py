# src/result_store/promote_admin.py
from src.result_store.db import get_connection

def promote_to_admin(username: str):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET role = 'admin' WHERE username = ?", (username,))
    conn.commit()
    conn.close()
    print(f"{username} promoted to admin")

if __name__ == "__main__":
    promote_to_admin("ivan")  # change to your actual registered username