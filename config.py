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
    # OTP Backend Requirements
OTP_LENGTH = 6
OTP_EXPIRY_SECONDS = 120
OTP_RESEND_COOLDOWN = 60
OTP_SEND_WINDOW_SECONDS = 600
OTP_MAX_SEND_PER_WINDOW = 4
OTP_MAX_FAILED_ATTEMPTS = 5
OTP_TOKEN_EXPIRY_SECONDS = 900
OTP_IP_RATE_LIMIT = 5
OTP_IP_WINDOW_SECONDS = 60
SMS_PROVIDER_TIMEOUT = 15

# Frontend hCaptcha Requirements
HCAPTCHA_FAILED_ATTEMPTS = 3
HCAPTCHA_RESEND_COOLDOWN = 60