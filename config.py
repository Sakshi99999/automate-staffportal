import os
from pathlib import Path
from dotenv import load_dotenv

# Project Directory
ROOT_DIR = Path(__file__).resolve().parent

# Load Environment Variables
load_dotenv(ROOT_DIR / ".env")

# Development Environment
DEV_URL = "https://staffportal-dev.eventpass.biz"

BASE_URL = os.getenv(
    "BASE_URL", DEV_URL
).rstrip("/")

# Allow DEV only
if BASE_URL != DEV_URL:
    raise ValueError(
        "Automation Testing is allowed on DEV only."
    )

# QA Test Account
QA_MOBILE = os.getenv("QA_MOBILE", "")
QA_OTP = os.getenv("QA_OTP", "")

# Safety Guard Configuration
SAFE_MODE = os.getenv("SAFE_MODE", "1") != "0"

# Browser Configuration
DEFAULT_TIMEOUT = 15000

# Project Directories
TEST_DATA_DIR = ROOT_DIR / "test_data"
SCREENSHOT_DIR = ROOT_DIR / "screenshots"
REPORT_DIR = ROOT_DIR / "reports"

# Create Directories
for directory in (
    TEST_DATA_DIR,
    SCREENSHOT_DIR,
    REPORT_DIR,
):
    directory.mkdir(parents=True, exist_ok=True)