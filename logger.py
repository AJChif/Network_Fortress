import logging
import json
import os
import datetime

LOG_DIR = "/var/log/pisentry"
LOG_FILE = os.path.join(LOG_DIR, "pisentry.log")

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
            "lineNo": record.lineno
        }
        if record.exc_info:
            log_record["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_record)

def setup_logging():
    global LOG_FILE
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        # Attempt to create file and set permissions to 600
        if not os.path.exists(LOG_FILE):
            open(LOG_FILE, 'a').close()
            os.chmod(LOG_FILE, 0o600)
    except PermissionError:
        print(f"Warning: Cannot write to {LOG_DIR}. Falling back to local pisentry.log")
        LOG_FILE = "pisentry.log"
        if not os.path.exists(LOG_FILE):
            open(LOG_FILE, 'a').close()
            os.chmod(LOG_FILE, 0o600)

    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Remove existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # File Handler with JSON formatter
    file_handler = logging.FileHandler(LOG_FILE)
    file_handler.setFormatter(JSONFormatter())
    logger.addHandler(file_handler)

    # Console Handler for development (optional, can be disabled in prod)
    console_handler = logging.StreamHandler()
    console_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    logging.info("Logging initialized.")
    return logger
