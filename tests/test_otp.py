import os
import re

from contextlib import contextmanager

import pytest

from playwright.sync_api import expect

from config import (
    BASE_URL,
    DEV_URL,
    QA_MOBILE,
    QA_OTP,
    SAFE_MODE,
    SCREENSHOT_DIR
)

from pages.login_page import LoginPage
from pages.otp_modal import OTPModal
from pages.account_flow import AccountFlow

from utils.step_tracker import record_case


pytestmark = [
    pytest.mark.login,
    pytest.mark.otp,
    pytest.mark.regression
]


# ==========================================
# CASE RESULT
# ==========================================

@contextmanager
def case_result(otp, case_id):

    result = {}

    print(
        f"\n===== {case_id} =====",
        flush=True
    )

    try:

        yield result

        assert result.get("actual")

    except pytest.skip.Exception as error:

        record_case(
            case_id,
            "SKIP",
            str(error)
        )

        raise

    except Exception as error:

        record_case(
            case_id,
            "FAIL",
            f"{type(error).__name__}: "
            "OTP assertion failed"
        )

        try:

            otp.capture(
                SCREENSHOT_DIR /
                f"{case_id}-FAIL.png"
            )

        except Exception:

            pass

        raise

    else:

        record_case(
            case_id,
            "PASS",
            result["actual"]
        )

        try:

            otp.capture(
                SCREENSHOT_DIR /
                f"{case_id}-PASS.png"
            )

        except Exception:

            pass


# ==========================================
# ENVIRONMENT
# ==========================================

def require_account():

    assert BASE_URL == DEV_URL

    if SAFE_MODE:

        pytest.skip(
            "OTP requires authorized DEV account"
        )

    if not re.fullmatch(
        r"0[0-9]{9}",
        QA_MOBILE
    ):

        pytest.skip(
            "QA mobile is not configured"
        )

    if not re.fullmatch(
        r"[0-9]{6}",
        QA_OTP
    ):

        pytest.skip(
            "QA OTP is not configured"
        )


# ==========================================
# OPEN OTP
# ==========================================

def open_otp(page, base_url):

    require_account()

    login = LoginPage(page)

    otp = OTPModal(page)

    login.open(base_url)

    login.fill_mobile(QA_MOBILE)

    login.click_login()

    unregistered = page.get_by_text(
        "ไม่พบเบอร์โทรศัพท์ในระบบ "
        "กรุณาสมัครสมาชิกก่อนเข้าสู่ระบบ",
        exact=True
    )

    expect(
        otp.heading.or_(
            unregistered
        ).first
    ).to_be_visible(
        timeout=30000
    )

    if unregistered.is_visible():

        pytest.skip(
            "QA account is not registered"
        )

    otp.verify_modal_visible()

    if otp.is_captcha_required():

        pytest.skip(
            "Manual CAPTCHA verification required"
        )

    return otp


# ==========================================
# LOG-005 / LOG-006 / LOG-010
# ==========================================

def test_login_otp_flow(
    page,
    base_url
):

    otp = OTPModal(page)

    with case_result(
        otp,
        "LOG-005"
    ) as result:

        otp = open_otp(
            page,
            base_url
        )

        otp.verify_modal_visible()

        result["actual"] = (
            "OTP verification modal displayed "
            "with six input fields"
        )

    with case_result(
        otp,
        "LOG-006"
    ) as result:

        otp.fill_otp("123")

        count = otp.verify_incomplete_otp()

        result["actual"] = (
            f"Entered {count}/6 digits; "
            "Verify Account is disabled"
        )

    with case_result(
        otp,
        "LOG-010"
    ) as result:

        otp.fill_otp(QA_OTP)

        otp.verify_otp_value(QA_OTP)

        otp.click_verify()

        otp.verify_login_success()

        result["actual"] = (
            "Valid OTP authentication successful"
        )

    account = AccountFlow(
        page,
        base_url
    )

    account.logout_account()


# ==========================================
# LOG-007: INVALID OTP
# ==========================================

@pytest.mark.tc("LOG-007")
def test_invalid_otp(
    page,
    base_url
):

    otp = OTPModal(page)

    with case_result(
        otp,
        "LOG-007"
    ) as result:

        message = os.getenv(
            "QA_INVALID_OTP_MESSAGE",
            ""
        ).strip()

        if not message:

            pytest.skip(
                "Expected invalid OTP message "
                "is not configured"
            )

        otp = open_otp(
            page,
            base_url
        )

        invalid_otp = (
            "000000"
            if QA_OTP != "000000"
            else "111111"
        )

        otp.fill_otp(invalid_otp)

        otp.click_verify()

        actual = otp.verify_invalid_otp(
            message
        )

        result["actual"] = actual


# ==========================================
# LOG-008 / LOG-009
# ==========================================

def test_otp_expiration_and_resend(
    page,
    base_url
):

    otp = OTPModal(page)

    with case_result(
        otp,
        "LOG-008"
    ) as result:

        otp = open_otp(
            page,
            base_url
        )

        otp.wait_for_expiration(
            timeout=180000
        )

        otp.verify_expired_otp()

        result["actual"] = (
            "OTP expiration message displayed "
            "and Verify Account disabled"
        )

    with case_result(
        otp,
        "LOG-009"
    ) as result:

        if otp.is_captcha_required():

            pytest.skip(
                "Manual CAPTCHA verification required"
            )

        references = otp.resend_otp()

        assert (
            references["old_reference"]
            != references["new_reference"]
        )

        result["actual"] = (
            "OTP resent successfully "
            "with a new reference"
        )