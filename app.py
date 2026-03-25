from flask import Flask, render_template, redirect, url_for, request
from database import get_connection
import sqlite3

app = Flask(__name__)

# --- Data Fetching ---
def get_new_devices():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM devices WHERE is_new = 1")
        return [dict(row) for row in cursor.fetchall()]

def get_top_talkers():
    with get_connection() as conn:
        query = """
        SELECT
            d.mac,
            d.ip,
            d.vendor,
            SUM(t.bytes_in + t.bytes_out) as total_bytes,
            d.is_online,
            d.last_seen
        FROM devices d
        LEFT JOIN traffic t ON d.mac = t.mac OR d.ip = t.ip
        GROUP BY d.mac, d.ip, d.vendor, d.is_online, d.last_seen
        ORDER BY total_bytes DESC
        LIMIT 10
        """
        cursor = conn.cursor()
        cursor.execute(query)
        rows = cursor.fetchall()

    formatted_rows = []
    for row in rows:
        row_dict = dict(row)
        total_bytes = row_dict['total_bytes'] if row_dict['total_bytes'] is not None else 0

        # Format bytes to MB
        row_dict['total_mb'] = round(total_bytes / (1024 * 1024), 2)

        # Map online status
        row_dict['status'] = '🟢 Online' if row_dict['is_online'] else '⚪ Offline'

        formatted_rows.append(row_dict)

    return formatted_rows

def acknowledge_device(mac):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE devices SET is_new = 0 WHERE mac = ?", (mac,))
        conn.commit()

def get_system_status():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT component, status FROM system_status")
        return {row['component']: row['status'] for row in cursor.fetchall()}

def get_dns_logs():
    with get_connection() as conn:
        query = """
        SELECT
            l.ip,
            l.domain,
            MAX(l.timestamp) as last_seen
        FROM dns_logs l
        GROUP BY l.ip, l.domain
        ORDER BY last_seen DESC
        LIMIT 10
        """
        cursor = conn.cursor()
        cursor.execute(query)
        return [dict(row) for row in cursor.fetchall()]

# --- Routes ---

@app.route('/')
def dashboard():
    new_devices = get_new_devices()
    sys_status = get_system_status()
    top_talkers = get_top_talkers()
    dns_logs = get_dns_logs()

    # Get the most recent packet or scan time to indicate health
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(timestamp) FROM traffic")
        last_traffic_row = cursor.fetchone()
        last_traffic = last_traffic_row[0] if last_traffic_row else None

        cursor.execute("SELECT MAX(last_seen) FROM devices")
        last_scan_row = cursor.fetchone()
        last_scan = last_scan_row[0] if last_scan_row else None

    return render_template(
        'index.html',
        new_devices=new_devices,
        sys_status=sys_status,
        top_talkers=top_talkers,
        dns_logs=dns_logs,
        last_traffic=last_traffic,
        last_scan=last_scan
    )

@app.route('/ack/<mac>', methods=['POST'])
def ack_device(mac):
    acknowledge_device(mac)
    return redirect(url_for('dashboard'))

@app.route('/force_refresh', methods=['GET'])
def force_refresh():
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    # Run the app on all interfaces at port 5000
    app.run(host='0.0.0.0', port=5000, debug=False)
