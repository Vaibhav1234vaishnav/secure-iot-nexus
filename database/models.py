import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ---------- User ----------
class User:
    @staticmethod
    def create(name, email, password_hash, role='data_owner'):
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password, role, created_at) VALUES (?, ?, ?, ?, ?)",
                (name, email, password_hash, role, datetime.utcnow().isoformat())
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    @staticmethod
    def find_by_email(email):
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()
        return user

    @staticmethod
    def find_by_id(user_id):
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return user

    @staticmethod
    def all_users():
        conn = get_db()
        users = conn.execute("SELECT id, name, email, role, created_at FROM users").fetchall()
        conn.close()
        return users

    @staticmethod
    def count():
        conn = get_db()
        cnt = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        conn.close()
        return cnt

# ---------- File ----------
class File:
    @staticmethod
    def create(filename, original_name, file_path, owner_id):
        conn = get_db()
        conn.execute(
            "INSERT INTO files (filename, original_filename, file_path, upload_time, owner_id) VALUES (?, ?, ?, ?, ?)",
            (filename, original_name, file_path, datetime.utcnow().isoformat(), owner_id)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def get_all_for_user(user_id, role):
        conn = get_db()
        if role == 'admin':
            files = conn.execute("SELECT * FROM files").fetchall()
        elif role == 'data_owner':
            files = conn.execute("SELECT * FROM files WHERE owner_id = ?", (user_id,)).fetchall()
        else:  # authorized_user
            # files where user has explicit permission
            files = conn.execute("""
                SELECT f.* FROM files f
                JOIN permissions p ON f.id = p.file_id
                WHERE p.user_id = ?
            """, (user_id,)).fetchall()
        conn.close()
        return files

    @staticmethod
    def find_by_id(file_id):
        conn = get_db()
        file = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
        conn.close()
        return file

    @staticmethod
    def delete(file_id):
        conn = get_db()
        file = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
        if file:
            # delete from disk
            try:
                os.remove(file['file_path'])
            except FileNotFoundError:
                pass
            conn.execute("DELETE FROM permissions WHERE file_id = ?", (file_id,))
            conn.execute("DELETE FROM files WHERE id = ?", (file_id,))
            conn.commit()
        conn.close()

    @staticmethod
    def count():
        conn = get_db()
        cnt = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
        conn.close()
        return cnt

    @staticmethod
    def search(query, user_id, role):
        conn = get_db()
        if role == 'admin':
            rows = conn.execute(
                "SELECT * FROM files WHERE original_filename LIKE ? OR filename LIKE ?",
                (f'%{query}%', f'%{query}%')
            ).fetchall()
        elif role == 'data_owner':
            rows = conn.execute(
                "SELECT * FROM files WHERE (original_filename LIKE ? OR filename LIKE ?) AND owner_id = ?",
                (f'%{query}%', f'%{query}%', user_id)
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT f.* FROM files f
                   JOIN permissions p ON f.id = p.file_id
                   WHERE (f.original_filename LIKE ? OR f.filename LIKE ?) AND p.user_id = ?""",
                (f'%{query}%', f'%{query}%', user_id)
            ).fetchall()
        conn.close()
        return rows

# ---------- IoT Device ----------
class IoTDevice:
    @staticmethod
    def all_devices():
        conn = get_db()
        devices = conn.execute("SELECT * FROM iot_devices ORDER BY last_active DESC").fetchall()
        conn.close()
        return devices

    @staticmethod
    def count():
        conn = get_db()
        cnt = conn.execute("SELECT COUNT(*) FROM iot_devices").fetchone()[0]
        conn.close()
        return cnt

# ---------- Search Log ----------
class SearchLog:
    @staticmethod
    def log(user_id, query):
        conn = get_db()
        conn.execute(
            "INSERT INTO search_logs (user_id, query, timestamp) VALUES (?, ?, ?)",
            (user_id, query, datetime.utcnow().isoformat())
        )
        conn.commit()
        conn.close()

    @staticmethod
    def recent(limit=5):
        conn = get_db()
        logs = conn.execute(
            "SELECT s.*, u.name FROM search_logs s JOIN users u ON s.user_id = u.id ORDER BY s.timestamp DESC LIMIT ?",
            (limit,)
        ).fetchall()
        conn.close()
        return logs

    @staticmethod
    def count():
        conn = get_db()
        cnt = conn.execute("SELECT COUNT(*) FROM search_logs").fetchone()[0]
        conn.close()
        return cnt

# ---------- Permission ----------
class Permission:
    @staticmethod
    def grant(user_id, file_id):
        conn = get_db()
        try:
            conn.execute("INSERT INTO permissions (user_id, file_id) VALUES (?, ?)", (user_id, file_id))
            conn.commit()
        except sqlite3.IntegrityError:
            pass
        finally:
            conn.close()

    @staticmethod
    def revoke(user_id, file_id):
        conn = get_db()
        conn.execute("DELETE FROM permissions WHERE user_id = ? AND file_id = ?", (user_id, file_id))
        conn.commit()
        conn.close()

    @staticmethod
    def get_all():
        conn = get_db()
        rows = conn.execute("""
            SELECT p.id, u.name as user_name, f.original_filename, p.user_id, p.file_id
            FROM permissions p
            JOIN users u ON p.user_id = u.id
            JOIN files f ON p.file_id = f.id
            ORDER BY u.name
        """).fetchall()
        conn.close()
        return rows

    @staticmethod
    def exists(user_id, file_id):
        conn = get_db()
        row = conn.execute(
            "SELECT 1 FROM permissions WHERE user_id = ? AND file_id = ?",
            (user_id, file_id)
        ).fetchone()
        conn.close()
        return row is not None