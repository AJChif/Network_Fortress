import logging
from flask import Flask, render_template, request, redirect, url_for
from database import get_connection

app = Flask(__name__)

def get_system_status():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT component, status FROM system_status")
        return {row['component']: row['status'] for row in cursor.fetchall()}

def get_new_devices():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM devices WHERE is_new = 1")
        return cursor.fetchall()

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
        devices = []
        for row in cursor.fetchall():
            device = dict(row)
            # Handle NULL total_bytes gracefully
            tb = device['total_bytes'] if device['total_bytes'] is not None else 0
            device['total_mb'] = round(tb / (1024 * 1024), 2)
            devices.append(device)
        return devices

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
        return cursor.fetchall()

def get_health_stats():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(timestamp) FROM traffic")
        last_traffic = cursor.fetchone()[0]
        cursor.execute("SELECT MAX(last_seen) FROM devices")
        last_scan = cursor.fetchone()[0]
        return last_traffic, last_scan

@app.route("/")
def index():
    sys_status = get_system_status()
    scanner_status = sys_status.get('scanner', 'Unknown')
    sniffer_status = sys_status.get('sniffer', 'Unknown')

    new_devices = get_new_devices()
    top_talkers = get_top_talkers()
    dns_logs = get_dns_logs()
    last_traffic, last_scan = get_health_stats()

    return render_template('index.html',
                           scanner_status=scanner_status,
                           sniffer_status=sniffer_status,
                           new_devices=new_devices,
                           top_talkers=top_talkers,
                           dns_logs=dns_logs,
                           last_traffic=last_traffic,
                           last_scan=last_scan)

@app.route("/acknowledge", methods=["POST"])
def acknowledge():
    mac = request.form.get("mac")
    if mac:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE devices SET is_new = 0 WHERE mac = ?", (mac,))
            conn.commit()
    return redirect(url_for('index'))

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=8501, debug=True)
