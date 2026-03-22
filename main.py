import threading
import logging
import time
from scanner import scan_loop
from sniffer import start_sniffing
from database import init_db
from logger import setup_logging

def start_scanner_thread():
    # Run scan every 60 seconds
    scan_loop(interval_seconds=60)

def main():
    logger = setup_logging()
    logger.info("Starting Pi-Sentry Data Collection...")

    # Initialize DB
    init_db()

    # 1. Start Scanner (in a new thread)
    scanner_thread = threading.Thread(target=start_scanner_thread, daemon=True)
    scanner_thread.start()

    # 2. Start Sniffer (Runs sniff in the main thread)
    try:
        # Flush every 30 seconds for better real-time updates on dashboard
        start_sniffing(flush_interval=30)
    except KeyboardInterrupt:
        logging.info("Shutting down Pi-Sentry Data Collection.")

if __name__ == "__main__":
    main()
