import requests
import sqlite3
import logging
from database import get_connection

def lookup_mac(mac_address: str) -> str:
    """
    Looks up the MAC address vendor via macvendors.com API.
    Since we don't want to hammer the API, caching handles repeats,
    but here we'll assume this is only called for *new* devices (is_new=1).
    """
    if not mac_address:
        return "Unknown"

    # Add an alternative to MacVendors API to avoid rate limiting
    url = f"https://api.maclookup.app/v2/macs/{mac_address}"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                return data.get('company', 'Unknown')
            return "Unknown"
        else:
            logging.warning(f"MAC vendor lookup failed with status: {response.status_code}")
            return "Lookup Failed"
    except Exception as e:
        logging.error(f"Error looking up MAC vendor for {mac_address}: {e}")
        return "Unknown"

def process_unresolved_vendors():
    """
    Updates the devices table for any unresolved vendors.
    We fetch devices with no vendor or 'Unknown', and look them up.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT mac FROM devices WHERE vendor IS NULL OR vendor = 'Unknown' OR vendor = 'Lookup Failed'")
        devices = cursor.fetchall()

        for device in devices:
            mac = device['mac']
            vendor = lookup_mac(mac)

            # Update only if it's different to prevent constant rewrites
            if vendor != 'Unknown' and vendor != 'Lookup Failed':
                cursor.execute("UPDATE devices SET vendor = ? WHERE mac = ?", (vendor, mac))
                conn.commit()
                logging.info(f"Updated vendor for {mac} to {vendor}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_mac = "00:1A:2B:3C:4D:5E" # Some Ayecom Technology Co., Ltd.
    vendor = lookup_mac(test_mac)
    print(f"Vendor for {test_mac}: {vendor}")

    test_mac2 = "D4:61:9D:E4:13:B9" # Apple
    vendor2 = lookup_mac(test_mac2)
    print(f"Vendor for {test_mac2}: {vendor2}")
