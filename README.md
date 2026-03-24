# Pi-Sentry
A lightweight, Python-based network monitoring solution designed to run on resource-constrained hardware (e.g., Raspberry Pi 3B).

## Setup
**Note for Raspberry Pi users (ARMv7l / 32-bit OS):**
Streamlit depends on `pyarrow`, which does not provide pre-compiled wheels for 32-bit ARM architectures on standard PyPI. Building it from source will fail without a heavy C++ toolchain. To solve this, you must install the dependencies using the [piwheels](https://www.piwheels.org/) repository, or use a 64-bit OS (aarch64/arm64) on your Raspberry Pi 3/4.

```bash
# Create a virtual environment
python3.11 -m venv venv

# Activate the virtual environment
# Note: The command is `activate`, not `active`!
source venv/bin/activate

# Install dependencies (using piwheels if on 32-bit Raspbian)
pip install --extra-index-url https://www.piwheels.org/simple -r requirements.txt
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
python app.py
```
Open the provided URL (default `http://localhost:8501`) in your browser to view the real-time Pi-Sentry dashboard.

## Features
- **Auto-Discovery:** Periodically scans the local subnet (ARP).
- **OUI Lookup:** Identifies device manufacturers based on MAC addresses.
- **Traffic Monitoring:** Captures packet headers to aggregate data usage per device.
- **DNS Inspection:** Sniffs DNS queries to map local IPs to external domains.
- **Real-Time Dashboard:** View "Top Talkers", active devices, recent DNS queries, and system status.