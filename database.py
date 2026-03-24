import sqlite3
import logging
from contextlib import contextmanager
import os

DB_PATH = os.environ.get('DB_PATH', 'pisentry.db')

def init_db():
    """Initializes the database schema with WAL enabled."""
    with get_connection() as conn:
        # Enable Write-Ahead Logging for better concurrency
        conn.execute('PRAGMA journal_mode=WAL')

        # Devices table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS devices (
                mac TEXT PRIMARY KEY,
                ip TEXT,
                vendor TEXT,
                first_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_seen DATETIME DEFAULT CURRENT_TIMESTAMP,
                is_new BOOLEAN DEFAULT 1,
                is_online BOOLEAN DEFAULT 1
            )
        ''')

        # Traffic table (1-minute aggregations)
        conn.execute('''
            CREATE TABLE IF NOT EXISTS traffic (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mac TEXT,
                ip TEXT,
                bytes_in INTEGER DEFAULT 0,
                bytes_out INTEGER DEFAULT 0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (mac) REFERENCES devices (mac)
            )
        ''')

        # DNS Logs table
        conn.execute('''
            CREATE TABLE IF NOT EXISTS dns_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mac TEXT,
                ip TEXT,
                domain TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (mac) REFERENCES devices (mac)
            )
        ''')

        # Indexes for performance
        conn.execute('CREATE INDEX IF NOT EXISTS idx_traffic_mac ON traffic(mac)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_traffic_timestamp ON traffic(timestamp)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_dns_mac ON dns_logs(mac)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_devices_is_new ON devices(is_new)')
        # System status table for dashboard health checks
        conn.execute('''
            CREATE TABLE IF NOT EXISTS system_status (
                component TEXT PRIMARY KEY,
                status TEXT,
                last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        conn.execute('CREATE INDEX IF NOT EXISTS idx_devices_ip ON devices(ip)')

        conn.commit()

    # Restrict OS-level permissions
    try:
        # We need 0666 because `sudo main.py` creates it as root, but `flask` runs as user
        os.chmod(DB_PATH, 0o666)
    except Exception as e:
        logging.warning(f"Failed to set db permissions: {e}")

    logging.info("Database initialized with WAL mode and 0666 permissions.")

@contextmanager
def get_connection():
    """Context manager for database connections."""
    conn = sqlite3.connect(DB_PATH)
    # Return rows as dictionaries
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db()

    # Test connection and fetch table info
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(f"Tables in DB: {[dict(t)['name'] for t in tables]}")
