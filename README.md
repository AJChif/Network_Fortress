# Pi-Sentry
A lightweight, Python-based network monitoring solution designed to run on resource-constrained hardware (e.g., Raspberry Pi 3B).

## Setup
```bash
# Create a virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Running the Application

Because `scapy` requires raw socket access to sniff packets and send ARP requests, the data collection script must be run with `sudo`. The dashboard, however, runs separately and does not require elevated privileges.

### 1. Start the Data Collector (Requires Sudo)
```bash
sudo ./venv/bin/python main.py
```
This process runs continuously in the background, performing ARP sweeps and sniffing traffic.

### 2. Start the Dashboard
In a separate terminal:
```bash
source venv/bin/activate
streamlit run app.py
```
Open the provided URL (default `http://localhost:8501`) in your browser to view the real-time Pi-Sentry dashboard.

## Features
- **Auto-Discovery:** Periodically scans the local subnet (ARP).
- **OUI Lookup:** Identifies device manufacturers based on MAC addresses.
- **Traffic Monitoring:** Captures packet headers to aggregate data usage per device.
- **DNS Inspection:** Sniffs DNS queries to map local IPs to external domains.
- **Real-Time Dashboard:** View "Top Talkers", active devices, recent DNS queries, and system status.