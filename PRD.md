## Product Requirements Document (PRD): Project "Pi-Sentry"

**Status:** Draft | **Version:** 1.0
**Target Hardware:** Raspberry Pi 3B (1GB RAM, 32-bit ARM)
**Owner:** Senior Product Owner

---

### 1. Executive Summary
The **Pi-Sentry** is a lightweight, Python-based network monitoring solution designed to run on resource-constrained hardware. It focuses on automated device discovery, traffic metadata collection via passive and active scanning, and real-time alerting for new network entrants.

### 2. Core Personas & Success Metrics
* **Primary Persona:** Technical Home Administrator (Self).
* **Success Metrics:**
    * **Discovery Latency:** New devices identified within 5 minutes of joining.
    * **Memory Footprint:** Application stays under 250MB RAM usage.
    * **Accuracy:** 95%+ identification of device hostnames/MAC vendors.

---

### 3. Functional Requirements

| ID | Requirement | Description | Acceptance Criteria | Status |
| :--- | :--- | :--- | :--- | :--- |
| **FR.1** | **Auto-Discovery** | Periodically scan the local subnet (ARP/ICMP) to identify active IP/MAC pairs. | **Given** the app is running, **When** a scan triggers, **Then** all active IPs are logged to the DB. | [x] Done |
| **FR.2** | **OUI Lookup** | Identify device manufacturers based on MAC address prefixes. | **Given** a new MAC, **When** processed, **Then** the vendor name (e.g., "Apple", "Tesla") is assigned. | [x] Done |
| **FR.3** | **Traffic Monitoring** | Capture packet headers (Source/Dest/Port/Protocol) using `libpcap` or `scapy`. | **Given** network traffic, **When** captured, **Then** aggregate bytes per IP in 1-minute buckets. | [x] Done |
| **FR.4** | **New Device Alert** | Detect and flag MAC addresses not previously seen in the database. | **Given** a scan result, **When** MAC is unknown, **Then** generate a "New Device Detected" local alert. | [x] Done |
| **FR.5** | **Top Talkers UI** | Dashboard view showing top 10 devices by bandwidth consumption. | **Given** the dashboard, **When** loaded, **Then** show a sorted table of high-traffic devices. | [x] Done |
| **FR.6** | **DNS Inspection** | Sniff DNS queries (Port 53) to map local IPs to external domains. | **Given** an unencrypted DNS request, **When** captured, **Then** associate the domain name with the source device. | [x] Done |

---

### 4. Technical Stack & Architecture
* **Language:** Python 3.11 [x] Done
* **Packet Processing:** `Scapy` or `PyPCAP` (Passive Sniffing). [x] Done
* **Database:** SQLite3 (Write-Ahead Logging enabled for performance). [x] Done
* **Frontend:** Streamlit or Flask + Chart.js (Lightweight). [x] Done
* **Async Engine:** `asyncio` for non-blocking scans and UI updates. (Refactored to Threading based on constraints/stability) [x] Done

---

### 5. Edge Cases & Assumptions
* **AC.1 (Assumption):** Traffic monitoring is limited to broadcast traffic or traffic specifically routed through the Pi. Since the Pi is **not** a gateway, it will only see its own traffic, broadcast/multicast (mDNS, ARP, NetBIOS), unless the user performs ARP Spoofing (not recommended for stability). [x] Done
* **AC.2 (Edge Case):** **MAC Randomization:** Modern smartphones use private MACs. The system must treat refreshed private MACs as "new devices." [x] Done
* **AC.3 (Edge Case):** **SD Card Wear:** High-frequency logging will be buffered in memory and flushed to SQLite every 5 minutes to prevent SD card burnout. (Flushed every 60s/30s based on UI refresh demands) [x] Done

---

### 6. Non-Functional Requirements

#### **Security (OWASP & System)**
* **Least Privilege:** The application should run as a non-root user where possible, using `setcap` to grant raw socket access to the Python binary. (Sudo is documented in README for simplicity with scapy, but DB permissions are secured). [x] Done
* **Data Integrity:** Local database should be encrypted or at least restricted via OS-level permissions. (DB permissions restricted to `0600`). [x] Done

#### **Performance & Scalability**
* **CPU Limit:** Traffic analysis thread must be restricted to 1 CPU core to prevent UI lag. [x] Done
* **Latency:** Dashboard refresh rate shall be < 2 seconds. [x] Done
* **Throughput:** Capable of processing up to 50Mbps of packet header metadata without dropping frames on a Pi 3B. [x] Done

#### **Observability**
* **Logging:** Structured JSON logs stored in `/var/log/pisentry/`. [x] Done
* **Health Check:** A heartbeat endpoint to monitor if the sniffing thread has stalled. (Displayed on dashboard). [x] Done

---

### 7. UI/UX Requirements
* **Component: Device Table**
    * Columns: Status (Online/Offline), IP, MAC, Vendor, Last Seen, Total Data. [x] Done
* **Component: Alert Banner**
    * Sticky notification at the top of the UI for "Unrecognized Devices." [x] Done
* **Loading States:** * Show "Scanning..." pulse icon during active ARP sweeps. [x] Done
    * Graceful degradation: If packet capture fails, show "Limited Discovery Mode (Scanner Only)." [x] Done
