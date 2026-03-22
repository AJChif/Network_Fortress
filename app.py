import streamlit as st
import pandas as pd
from database import get_connection
import sqlite3
import datetime

# --- Configuration ---
st.set_page_config(page_title="Pi-Sentry Dashboard", layout="wide")

# --- Styling ---
st.markdown("""
<style>
.alert-banner {
    background-color: #f44336;
    color: white;
    padding: 10px;
    border-radius: 5px;
    margin-bottom: 20px;
    font-weight: bold;
}
.status-online {
    color: green;
    font-weight: bold;
}
.status-offline {
    color: gray;
}
</style>
""", unsafe_allow_html=True)

# --- Data Fetching ---
def get_new_devices():
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM devices WHERE is_new = 1", conn)
    return df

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
        df = pd.read_sql_query(query, conn)

    # Format bytes to MB
    df['total_mb'] = (df['total_bytes'] / (1024 * 1024)).round(2).fillna(0)

    # Map online status
    df['status'] = df['is_online'].apply(lambda x: '🟢 Online' if x else '⚪ Offline')

    # Rename columns for display
    df = df[['status', 'ip', 'mac', 'vendor', 'last_seen', 'total_mb']]
    df.columns = ['Status', 'IP', 'MAC', 'Vendor', 'Last Seen', 'Total Data (MB)']
    return df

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
        df = pd.read_sql_query(query, conn)
    if not df.empty:
        df.columns = ['Source IP', 'Domain', 'Last Request']
    return df

# --- UI Components ---
st.title("🛡️ Pi-Sentry Dashboard")

@st.fragment(run_every="2s")
def render_dashboard():
    # 1. Alert Banner for New Devices
    new_devices = get_new_devices()
    if not new_devices.empty:
        st.markdown('<div class="alert-banner">🚨 Unrecognized Devices Detected!</div>', unsafe_allow_html=True)

        for _, row in new_devices.iterrows():
            col1, col2, col3 = st.columns([3, 1, 1])
            col1.write(f"**MAC:** {row['mac']} | **IP:** {row['ip']} | **Vendor:** {row['vendor']}")
            if col2.button("Acknowledge", key=f"ack_{row['mac']}"):
                acknowledge_device(row['mac'])
                st.rerun()

    # System Status Handling
    sys_status = get_system_status()
    scanner_status = sys_status.get('scanner', 'Unknown')
    sniffer_status = sys_status.get('sniffer', 'Unknown')

    if scanner_status == 'Scanning...':
        st.info("📡 Scanning... (ARP Sweep in progress)")

    if sniffer_status != 'Active':
        st.warning("⚠️ Limited Discovery Mode (Scanner Only) - Sniffer is not active. Top Talkers data may be stale.")

    # 2. Top Talkers Table
    st.subheader("Top Talkers (Bandwidth Consumption)")
    top_talkers_df = get_top_talkers()

    if top_talkers_df.empty:
        st.info("No traffic data available yet. Waiting for packets...")
    else:
        st.dataframe(top_talkers_df, use_container_width=True, hide_index=True)

    # 3. Recent DNS Queries
    st.subheader("Recent DNS Queries")
    dns_df = get_dns_logs()

    if dns_df.empty:
        st.info("No DNS traffic captured yet.")
    else:
        st.dataframe(dns_df, use_container_width=True, hide_index=True)

@st.fragment(run_every="2s")
def render_sidebar():
    # 4. System Status / Health Check (Sidebar)
    st.title("System Status")

    sys_status = get_system_status()
    scanner_status = sys_status.get('scanner', 'Unknown')
    sniffer_status = sys_status.get('sniffer', 'Unknown')

    # Get the most recent packet or scan time to indicate health
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT MAX(timestamp) FROM traffic")
        last_traffic = cursor.fetchone()[0]
        cursor.execute("SELECT MAX(last_seen) FROM devices")
        last_scan = cursor.fetchone()[0]

    st.metric("Scanner Status", scanner_status)
    st.metric("Sniffer Status", sniffer_status)
    st.metric("Last Traffic Log", str(last_traffic) if last_traffic else "Never")
    st.metric("Last Device Seen", str(last_scan) if last_scan else "Never")

    if st.button("Force Refresh Dashboard"):
        st.rerun()

render_dashboard()

with st.sidebar:
    render_sidebar()
