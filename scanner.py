from scapy.all import ARP, Ether, srp, conf
import logging
from database import get_connection
from oui import lookup_mac
import socket
import time

# Disable verbose output from scapy
conf.verb = 0

def get_local_subnet():
    """Gets the local IP and subnet to scan."""
    # Dummy way to get the local IP
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # doesn't even have to be reachable
        s.connect(('10.255.255.255', 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()

    # Very crude assumption of a /24 network for simplicity
    subnet = f"{'.'.join(ip.split('.')[:-1])}.0/24"
    return subnet

def set_scanner_status(status):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO system_status (component, status, last_updated)
            VALUES ('scanner', ?, CURRENT_TIMESTAMP)
            ON CONFLICT(component) DO UPDATE SET
            status=excluded.status,
            last_updated=CURRENT_TIMESTAMP
        """, (status,))
        conn.commit()

def perform_scan(subnet):
    """Performs an ARP sweep of the given subnet."""
    logging.info(f"Starting ARP scan on {subnet}...")
    set_scanner_status("Scanning...")

    # Create an ARP request packet
    arp_request = ARP(pdst=subnet)
    # Create an Ethernet broadcast packet
    broadcast = Ether(dst="ff:ff:ff:ff:ff:ff")
    # Stack them
    arp_request_broadcast = broadcast/arp_request

    # Send the packet and receive the response
    answered_list = srp(arp_request_broadcast, timeout=2, verbose=False)[0]

    active_devices = []
    for element in answered_list:
        device_dict = {"ip": element[1].psrc, "mac": element[1].hwsrc}
        active_devices.append(device_dict)

    logging.info(f"Scan complete. Found {len(active_devices)} devices.")
    set_scanner_status("Idle")
    return active_devices

def update_database(devices):
    """Updates the SQLite database with scan results."""
    with get_connection() as conn:
        cursor = conn.cursor()

        # Mark all as offline initially (we'll update active ones)
        cursor.execute("UPDATE devices SET is_online = 0")

        for device in devices:
            mac = device['mac']
            ip = device['ip']

            # Check if device exists
            cursor.execute("SELECT * FROM devices WHERE mac = ?", (mac,))
            existing = cursor.fetchone()

            if not existing:
                logging.info(f"New device detected! MAC: {mac}, IP: {ip}")
                # Lookup vendor
                vendor = lookup_mac(mac)

                # Insert new device
                cursor.execute("""
                    INSERT INTO devices (mac, ip, vendor, is_new, is_online)
                    VALUES (?, ?, ?, 1, 1)
                """, (mac, ip, vendor))
            else:
                # Update existing device
                cursor.execute("""
                    UPDATE devices SET ip = ?, last_seen = CURRENT_TIMESTAMP, is_online = 1
                    WHERE mac = ?
                """, (ip, mac))

        conn.commit()

def scan_loop(interval_seconds=60):
    """Main loop to periodically scan."""
    subnet = get_local_subnet()
    while True:
        try:
            devices = perform_scan(subnet)
            update_database(devices)
        except Exception as e:
            logging.error(f"Error during scan cycle: {e}")
            set_scanner_status(f"Error: {e}")

        # Wait for the next cycle
        time.sleep(interval_seconds)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    subnet = get_local_subnet()
    print(f"Detected subnet: {subnet}")

    # Run a single scan for testing
    devices = perform_scan(subnet)
    update_database(devices)
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM devices")
        for row in cursor.fetchall():
            print(dict(row))
