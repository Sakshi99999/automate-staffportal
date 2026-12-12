import pytest

from playwright.sync_api import expect

from config import (
    SAFE_MODE,
    SCREENSHOT_DIR
)

from pages.login_page import LoginPage
from utils.step_tracker import record_case


pytestmark = [
    pytest.mark.login,
    pytest.mark.regression
]


# ==========================================
# VALIDATION MESSAGES
# ==========================================

MOBILE_LENGTH_ERROR = (
    "กรุณากรอกเบอร์โทรศัพท์ให้ครบ 10 หลัก"
)

MOBILE_INVALID_ERROR = (
    "กรุณากรอกเลขเบอร์โทรศัพท์"
)


# ==========================================
# SCREENSHOT EVIDENCE
# ==========================================

def capture(page, case_id, status, suffix=""):

    try:

        SCREENSHOT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        filename = f"{case_id}-{status}"

        if suffix:
            filename += f"-{suffix}"

        page.screenshot(
            path=str(
                SCREENSHOT_DIR /
                f"{filename}.png"
            ),
            full_page=False,
            timeout=5000
        )

    except Exception as error:

        print(
            "[SCREENSHOT WARNING] "
            f"{type(error).__name__}"
        )


# ==========================================
# SAFETY GUARD
# ==========================================

def require_safe_mode(case_id):
    # Read-only guard is enforced by conftest.py.
    return None


# ==========================================
# VERIFY INVALID MOBILE
# ==========================================

def verify_rejected_mobile(
    login,
    mobile,
    expected_message,
    blocked_requests
):

    login.fill_mobile(mobile)

    if login.login_button.is_disabled():

        expect(
            login.login_button
        ).to_be_disabled()

        actual = "LOGIN button is disabled"

    else:

        login.click_login()

        actual = login.verify_login_rejected(
            expected_message
        )

    login.verify_otp_not_opened()

    expect(
        login.user_menu
    ).not_to_be_visible()

    assert not blocked_requests, (
        "Invalid mobile triggered "
        "a blocked network request"
    )

    return actual


# ==========================================
# LOG-001
# OPEN LOGIN PAGE
# ==========================================

@pytest.mark.tc("LOG-001")
def test_open_login_page(
    page,
    base_url
):

    case_id = "LOG-001"

    login = LoginPage(page)

    try:

        login.open(base_url)

        login.verify_login_page()

        record_case(
            case_id,
            "PASS",
            "Mobile No., LOGIN and "
            "New Register are visible"
        )

        capture(
            page,
            case_id,
            "PASS"
        )

    except Exception as error:

        record_case(
            case_id,
            "FAIL",
            str(error)
        )

        capture(
            page,
            case_id,
            "FAIL"
        )

        raise


# ==========================================
# LOG-002
# EMPTY MOBILE NUMBER
# ==========================================

@pytest.mark.tc("LOG-002")
def test_empty_mobile(
    page,
    base_url,
    blocked_requests
):

    case_id = "LOG-002"

    require_safe_mode(case_id)

    login = LoginPage(page)

    try:

        login.open(base_url)

        actual = verify_rejected_mobile(
            login=login,
            mobile="",
            expected_message=MOBILE_LENGTH_ERROR,
            blocked_requests=blocked_requests
        )

        record_case(
            case_id,
            "PASS",
            f"Empty mobile rejected: {actual}"
        )

        capture(
            page,
            case_id,
            "PASS"
        )

    except Exception as error:

        record_case(
            case_id,
            "FAIL",
            str(error)
        )

        capture(
            page,
            case_id,
            "FAIL"
        )

        raise


# ==========================================
# LOG-003
# INCOMPLETE MOBILE NUMBER
# ==========================================

@pytest.mark.tc("LOG-003")
def test_incomplete_mobile(
    page,
    base_url,
    blocked_requests
):

    case_id = "LOG-003"

    require_safe_mode(case_id)

    login = LoginPage(page)

    try:

        login.open(base_url)

        actual = verify_rejected_mobile(
            login=login,
            mobile="081234567",
            expected_message=MOBILE_LENGTH_ERROR,
            blocked_requests=blocked_requests
        )

        record_case(
            case_id,
            "PASS",
            f"9-digit mobile rejected: {actual}"
        )

        capture(
            page,
            case_id,
            "PASS"
        )

    except Exception as error:

        record_case(
            case_id,
            "FAIL",
            str(error)
        )

        capture(
            page,
            case_id,
            "FAIL"
        )

        raise


# ==========================================
# LOG-004
# INVALID MOBILE NUMBER
# ==========================================

@pytest.mark.tc("LOG-004")
@pytest.mark.parametrize(
    "mobile, expected_message, description, suffix",
    [
        (
            "1812345678",
            MOBILE_LENGTH_ERROR,
            "Invalid prefix",
            "invalid-prefix"
        ),
        (
            "0000000000",
            MOBILE_INVALID_ERROR,
            "Repeated digits",
            "repeated-digits"
        )
    ],
    ids=[
        "invalid-prefix",
        "repeated-digits"
    ]
)
def test_invalid_mobile(
    page,
    base_url,
    blocked_requests,
    mobile,
    expected_message,
    description,
    suffix
):

    case_id = "LOG-004"

    require_safe_mode(case_id)

    login = LoginPage(page)

    try:

        login.open(base_url)

        actual = verify_rejected_mobile(
            login=login,
            mobile=mobile,
            expected_message=expected_message,
            blocked_requests=blocked_requests
        )

        record_case(
            case_id,
            "PASS",
            f"{description}: {actual}"
        )

        capture(
            page,
            case_id,
            "PASS",
            suffix
        )

    except Exception as error:

        record_case(
            case_id,
            "FAIL",
            f"{description}: {error}"
        )

        capture(
            page,
            case_id,
            "FAIL",
            suffix
        )

        raise