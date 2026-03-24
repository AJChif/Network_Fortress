import time
from scapy.all import sniff, IP, DNS, UDP, conf
import threading
import logging
from collections import defaultdict
from database import get_connection
import psutil
import os

# Disable verbose output
conf.verb = 0

def set_sniffer_status(status):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO system_status (component, status, last_updated)
            VALUES ('sniffer', ?, CURRENT_TIMESTAMP)
            ON CONFLICT(component) DO UPDATE SET
            status=excluded.status,
            last_updated=CURRENT_TIMESTAMP
        """, (status,))
        conn.commit()

def pin_to_core(core_id=0):
    try:
        p = psutil.Process(os.getpid())
        # Try to set CPU affinity to the specified core
        p.cpu_affinity([core_id])
        logging.info(f"Pinned sniffer process to CPU core {core_id}")
    except Exception as e:
        logging.warning(f"Failed to pin sniffer to CPU core {core_id}: {e}")

class TrafficMonitor:
    def __init__(self, flush_interval=60):
        self.flush_interval = flush_interval
        # Dictionary to store traffic: {(mac, ip): {'in': 0, 'out': 0}}
        self.traffic_bucket = defaultdict(lambda: {'in': 0, 'out': 0})
        self.dns_logs = []
        self.last_flush = time.time()
        self.lock = threading.Lock()

    def _get_mac_for_ip(self, ip):
        """Very basic way to try to resolve IP to MAC locally, or return None."""
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT mac FROM devices WHERE ip = ? LIMIT 1", (ip,))
            row = cursor.fetchone()
            if row:
                return row['mac']
        return "Unknown"

    def packet_callback(self, packet):
        try:
            # We only care about IP packets
            if IP in packet:
                src_ip = packet[IP].src
                dst_ip = packet[IP].dst
                length = len(packet)

                # Check for DNS traffic (UDP port 53)
                if packet.haslayer(DNS) and packet.haslayer(UDP) and packet[UDP].dport == 53:
                    if packet[DNS].qdcount > 0:
                        domain = packet[DNS].qd.qname.decode('utf-8')
                        src_mac = packet.src if hasattr(packet, 'src') else self._get_mac_for_ip(src_ip)
                        with self.lock:
                            self.dns_logs.append((src_mac, src_ip, domain))

                # We need to attribute traffic.
                # In a real scenario, we'd look at the Ethernet frame for MACs, but scapy handles
                # this weirdly for some interfaces if not using raw sockets properly.
                # Let's try to get MACs from the Ethernet layer if present, otherwise lookup by IP.
                src_mac = packet.src if hasattr(packet, 'src') else self._get_mac_for_ip(src_ip)
                dst_mac = packet.dst if hasattr(packet, 'dst') else self._get_mac_for_ip(dst_ip)

                with self.lock:
                    # Attribution logic (simplified for local broadcast/multicast or specific device traffic)
                    # Outgoing from src_ip
                    self.traffic_bucket[(src_mac, src_ip)]['out'] += length
                    # Incoming to dst_ip
                    self.traffic_bucket[(dst_mac, dst_ip)]['in'] += length

            # Flush if interval exceeded
            if time.time() - self.last_flush > self.flush_interval:
                self.flush_to_db()

        except Exception as e:
            # Silent fail for packet parsing to avoid clogging logs
            pass

    def flush_to_db(self):
        """Flushes aggregated data to the database."""
        with self.lock:
            # Make copies to process
            current_traffic = dict(self.traffic_bucket)
            current_dns = list(self.dns_logs)

            # Reset buckets
            self.traffic_bucket.clear()
            self.dns_logs.clear()
            self.last_flush = time.time()

        # Write to DB
        with get_connection() as conn:
            cursor = conn.cursor()

            # Traffic
            for (mac, ip), usage in current_traffic.items():
                if usage['in'] > 0 or usage['out'] > 0:
                    cursor.execute("""
                        INSERT INTO traffic (mac, ip, bytes_in, bytes_out)
                        VALUES (?, ?, ?, ?)
                    """, (mac, ip, usage['in'], usage['out']))

            # DNS Logs
            for mac, ip, domain in current_dns:
                cursor.execute("""
                    INSERT INTO dns_logs (mac, ip, domain)
                    VALUES (?, ?, ?)
                """, (mac, ip, domain))

            conn.commit()
            logging.info(f"Flushed {len(current_traffic)} traffic entries and {len(current_dns)} DNS logs.")

def start_sniffing(interface=None, flush_interval=60):
    """Starts the packet sniffer on a background thread."""
    # Pin to CPU 0 to prevent UI lag (as per NFR)
    pin_to_core(0)
    set_sniffer_status("Active")
    monitor = TrafficMonitor(flush_interval=flush_interval)

    logging.info(f"Starting packet sniffer on {interface if interface else 'default interface'}...")
    try:
        # sniff is a blocking call, so it runs in its own thread in the main app
        # Filter 'ip' to reduce noise, though we could be more specific
        sniff(iface=interface, filter="ip", prn=monitor.packet_callback, store=False)
    except Exception as e:
        logging.error(f"Sniffer crashed: {e}")
        set_sniffer_status(f"Error: {e}")
    finally:
        set_sniffer_status("Stopped")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    # Run a short test sniff
    monitor = TrafficMonitor(flush_interval=10) # 10 seconds for test
    logging.info("Starting short 15-second sniff test...")

    try:
        sniff(filter="ip", prn=monitor.packet_callback, store=False, timeout=15)
    except KeyboardInterrupt:
        pass
    finally:
        monitor.flush_to_db()
        logging.info("Sniff test complete.")

        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) as c FROM traffic")
            print(f"Traffic records: {cursor.fetchone()['c']}")
            cursor.execute("SELECT COUNT(*) as c FROM dns_logs")
            print(f"DNS records: {cursor.fetchone()['c']}")
