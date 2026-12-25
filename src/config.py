import logging
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
LOGS_DIR = ROOT_DIR / "logs"
SCREENSHOTS_DIR = ROOT_DIR / "screenshots"

INPUT_FILE = DATA_DIR / "entrada.xlsx"
REPORT_FILE = DATA_DIR / "relatorio_final.xlsx"
LOG_FILE = LOGS_DIR / "execucao.log"

BASE_URL = os.getenv("BASE_URL", "https://www.saucedemo.com")
APP_USER = os.getenv("APP_USER", "standard_user")
APP_PASSWORD = os.getenv("APP_PASSWORD", "secret_sauce")
HEADLESS = os.getenv("HEADLESS", "false").lower() == "true"
TIMEOUT_SECONDS = int(os.getenv("TIMEOUT_SECONDS", "10"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "2"))

for directory in (DATA_DIR, LOGS_DIR, SCREENSHOTS_DIR):
    directory.mkdir(parents=True, exist_ok=True)

def setup_logger() -> logging.Logger:
    logger = logging.getLogger("rpa_pedidos")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger