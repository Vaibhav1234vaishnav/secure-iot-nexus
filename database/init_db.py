import sqlite3
import os
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Create tables
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin','data_owner','authorized_user')),
        created_at TEXT NOT NULL
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        original_filename TEXT NOT NULL,
        file_path TEXT NOT NULL,
        upload_time TEXT NOT NULL,
        owner_id INTEGER NOT NULL,
        FOREIGN KEY (owner_id) REFERENCES users (id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS iot_devices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_name TEXT NOT NULL,
        device_type TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('online','offline','warning')),
        last_active TEXT NOT NULL,
        security_status TEXT NOT NULL CHECK(security_status IN ('secure','vulnerable','compromised')),
        owner_id INTEGER DEFAULT 1,
        FOREIGN KEY (owner_id) REFERENCES users (id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS search_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        query TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id)
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS permissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        file_id INTEGER NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (file_id) REFERENCES files (id),
        UNIQUE(user_id, file_id)
    )''')

    # Seed admin user if not exists
    existing_admin = c.execute("SELECT id FROM users WHERE email = 'admin@secureiot.nexus'").fetchone()
    if not existing_admin:
        admin_pass = generate_password_hash('Admin@123')
        c.execute("INSERT INTO users (name, email, password, role, created_at) VALUES (?, ?, ?, ?, ?)",
                  ('Administrator', 'admin@secureiot.nexus', admin_pass, 'admin', datetime.utcnow().isoformat()))

    # Seed IoT devices
    existing_devices = c.execute("SELECT COUNT(*) FROM iot_devices").fetchone()[0]
    if existing_devices == 0:
        devices = [
            ('Temperature Sensor Alpha', 'Temperature Sensor', 'online', 'secure'),
            ('Humidity Monitor 2', 'Humidity Sensor', 'warning', 'vulnerable'),
            ('Smart Meter West', 'Smart Meter', 'online', 'secure'),
            ('Camera Node 7', 'Camera Node', 'offline', 'compromised'),
            ('GPS Tracker #1', 'GPS Tracker', 'online', 'secure'),
            ('Temperature Sensor Beta', 'Temperature Sensor', 'online', 'secure'),
            ('Smart Meter East', 'Smart Meter', 'offline', 'compromised'),
            ('Humidity Monitor 3', 'Humidity Sensor', 'online', 'secure'),
            ('Camera Node 9', 'Camera Node', 'warning', 'vulnerable'),
            ('GPS Tracker #2', 'GPS Tracker', 'offline', 'secure'),
        ]
        now = datetime.utcnow()
        for name, dtype, status, sec in devices:
            # random last active within past 2 hours
            delta = random.randint(0, 7200)
            last = (now - timedelta(seconds=delta)).isoformat()
            c.execute("INSERT INTO iot_devices (device_name, device_type, status, last_active, security_status, owner_id) VALUES (?, ?, ?, ?, ?, ?)",
                      (name, dtype, status, last, sec, 1))  # owner_id = 1 (admin)

    conn.commit()
    conn.close()
    print("Database initialized successfully.")

if __name__ == '__main__':
    init_db()