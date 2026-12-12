
import os
from pathlib import Path
from dataclasses import dataclass

from dotenv import load_dotenv


# ==========================================
# PROJECT DIRECTORY
# ==========================================

ROOT_DIR = Path(__file__).resolve().parent

load_dotenv(ROOT_DIR / ".env")


# ==========================================
# DEVELOPMENT ENVIRONMENT
# ==========================================

DEV_URL = "https://staffportal-dev.eventpass.biz"

BASE_URL = os.getenv(
    "BASE_URL",
    DEV_URL
).strip().rstrip("/")

if BASE_URL != DEV_URL:

    raise ValueError(
        "Automation Testing is allowed on DEV only."
    )


# ==========================================
# EXISTING QA ACCOUNT
# ==========================================

QA_MOBILE = os.getenv(
    "QA_MOBILE", ""
).strip()

QA_OTP = os.getenv(
    "QA_OTP", ""
).strip()

QA_EMAIL = os.getenv(
    "QA_EMAIL", ""
).strip()

QA_CITIZEN_ID = os.getenv(
    "QA_CITIZEN_ID", ""
).strip()

QA_BANK_ACCOUNT = os.getenv(
    "QA_BANK_ACCOUNT", ""
).strip()


# ==========================================
# NEW QA ACCOUNT
# ==========================================

QA_REGISTER_MOBILE = os.getenv(
    "QA_REGISTER_MOBILE", ""
).strip()

QA_REGISTER_OTP = os.getenv(
    "QA_REGISTER_OTP", ""
).strip()

QA_REGISTER_EMAIL = os.getenv(
    "QA_REGISTER_EMAIL", ""
).strip()

QA_REGISTER_CITIZEN_ID = os.getenv(
    "QA_REGISTER_CITIZEN_ID", ""
).strip()

QA_REGISTER_BANK_ACCOUNT = os.getenv(
    "QA_REGISTER_BANK_ACCOUNT", ""
).strip()


# ==========================================
# QA ACCOUNT CONFIGURATION
# ==========================================

@dataclass(frozen=True)
class QAAccount:

    mobile: str
    otp: str
    email: str
    citizen_id: str
    bank_account: str


EXISTING_ACCOUNT = QAAccount(
    mobile=QA_MOBILE,
    otp=QA_OTP,
    email=QA_EMAIL,
    citizen_id=QA_CITIZEN_ID,
    bank_account=QA_BANK_ACCOUNT
)


REGISTER_ACCOUNT = QAAccount(
    mobile=QA_REGISTER_MOBILE,
    otp=QA_REGISTER_OTP,
    email=QA_REGISTER_EMAIL,
    citizen_id=QA_REGISTER_CITIZEN_ID,
    bank_account=QA_REGISTER_BANK_ACCOUNT
)


# ==========================================
# SAFETY GUARD CONFIGURATION
# ==========================================

SAFE_MODE = os.getenv(
    "SAFE_MODE", "1"
) != "0"

QA_VISUAL = os.getenv(
    "QA_VISUAL", "1"
) != "0"


# ==========================================
# BROWSER CONFIGURATION
# ==========================================

DEFAULT_TIMEOUT = 15000


# ==========================================
# PROJECT DIRECTORIES
# ==========================================

TEST_DATA_DIR = ROOT_DIR / "test_data"

SCREENSHOT_DIR = ROOT_DIR / "screenshots"

REPORT_DIR = ROOT_DIR / "reports"


for directory in (
    TEST_DATA_DIR,
    SCREENSHOT_DIR,
    REPORT_DIR
):

    directory.mkdir(
        parents=True,
        exist_ok=True
    )


# ==========================================
# OTP BACKEND REQUIREMENTS
# ==========================================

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


# ==========================================
# FRONTEND HCAPTCHA REQUIREMENTS
# ==========================================

HCAPTCHA_FAILED_ATTEMPTS = 3

HCAPTCHA_RESEND_COOLDOWN = 60
