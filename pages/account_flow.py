import os
import re

import pytest

from playwright.sync_api import expect

from config import (
    QA_MOBILE,
    QA_OTP,
    SAFE_MODE,
    SCREENSHOT_DIR,
    DEV_URL
)

from pages.login_page import LoginPage
from pages.register_page import RegisterPage
from pages.otp_modal import OTPModal


class AccountFlow:

    def __init__(self, page, base_url):

        self.page = page
        self.base_url = base_url.rstrip("/")

        self.login = LoginPage(page)
        self.register = RegisterPage(page)
        self.otp = OTPModal(page)

    # ======================================
    # ENVIRONMENT
    # ======================================

    def verify_environment(self):

        assert self.base_url == DEV_URL

        assert not SAFE_MODE, (
            "Safety Guard is enabled"
        )

        assert re.fullmatch(
            r"0[0-9]{9}",
            QA_MOBILE
        ), "Invalid QA mobile number"

        assert re.fullmatch(
            r"[0-9]{6}",
            QA_OTP
        ), "Invalid QA OTP"

    # ======================================
    # SCREENSHOT
    # ======================================

    def capture(self, name):

        SCREENSHOT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        try:

            self.page.screenshot(
                path=str(
                    SCREENSHOT_DIR /
                    f"ACCOUNT-{name}.png"
                ),
                full_page=True,
                mask=[
                    self.page.locator(
                        'input[type="tel"]'
                    ),
                    self.page.locator(
                        'input[maxlength="1"]'
                    ),
                    self.page.locator(
                        '[name="citizenId"]'
                    ),
                    self.page.locator(
                        '[name="accountNo"]'
                    ),
                    self.page.locator(
                        '[name="email"]'
                    ),
                    self.page.locator(
                        '[name="mobileNo"]'
                    )
                ]
            )

        except Exception as error:

            print(
                "[SCREENSHOT WARNING] "
                f"{type(error).__name__}",
                flush=True
            )

    # ======================================
    # OTP
    # ======================================

    def verify_otp(self):

        self.otp.verify_modal_visible()

        if self.otp.is_captcha_required():

            pytest.skip(
                "Manual CAPTCHA verification required"
            )

        self.otp.fill_otp(QA_OTP)

        self.otp.verify_otp_value(QA_OTP)

        self.otp.click_verify()

    # ======================================
    # AUTHENTICATION
    # ======================================

    def verify_authenticated(self):

        expect(
            self.login.user_menu
        ).to_be_visible(
            timeout=30000
        )

    # ======================================
    # REGISTER
    # ======================================

    def register_account(self):

        self.verify_environment()

        print(
            "\n===== REGISTRATION =====",
            flush=True
        )

        citizen_id = os.getenv(
            "QA_CITIZEN_ID", ""
        ).strip()

        account_no = os.getenv(
            "QA_BANK_ACCOUNT", ""
        ).strip()

        assert re.fullmatch(
            r"[0-9]{13}",
            citizen_id
        ), "Invalid QA citizen ID"

        assert re.fullmatch(
            r"[0-9]{10}",
            account_no
        ), "Invalid QA bank account"

        self.register.open()

        self.register.fill_all(
            QA_MOBILE,
            citizen_id,
            account_no
        )

        self.capture(
            "01-registration-form"
        )

        self.register.submit()

        self.verify_otp()

        expect(self.page).to_have_url(
            re.compile(
                r"/login\?.*fromRegister=true"
            ),
            timeout=30000
        )

        self.capture(
            "02-registration-success"
        )

        print(
            "[PASS] Registration successful",
            flush=True
        )

    # ======================================
    # LOGIN
    # ======================================

    def login_account(self):

        self.verify_environment()

        print(
            "\n===== LOGIN =====",
            flush=True
        )

        self.login.open(
            self.base_url
        )

        self.login.fill_mobile(
            QA_MOBILE
        )

        self.login.click_login()

        self.verify_otp()

        self.verify_authenticated()

        self.capture(
            "03-login-success"
        )

        print(
            "[PASS] Login successful",
            flush=True
        )

    # ======================================
    # CHECK ACCOUNT
    # ======================================

    def ensure_account(
        self,
        allow_registration=True
    ):

        self.verify_environment()

        print(
            "\n===== CHECK ACCOUNT =====",
            flush=True
        )

        self.login.open(
            self.base_url
        )

        self.login.fill_mobile(
            QA_MOBILE
        )

        self.login.click_login()

        unregistered = self.page.get_by_text(
            "ไม่พบเบอร์โทรศัพท์ในระบบ "
            "กรุณาสมัครสมาชิกก่อนเข้าสู่ระบบ",
            exact=True
        )

        otp_heading = self.page.get_by_role(
            "heading",
            name="Mobile Phone Verification",
            exact=True
        )

        expect(
            unregistered.or_(
                otp_heading
            ).first
        ).to_be_visible(
            timeout=30000
        )

        if unregistered.is_visible():

            self.capture(
                "00-unregistered"
            )

            if not allow_registration:

                pytest.skip(
                    "QA account is not registered"
                )

            self.register_account()

            self.login_account()

            return "NEW_ACCOUNT"

        if otp_heading.is_visible():

            self.verify_otp()

            self.verify_authenticated()

            self.capture(
                "03-login-success"
            )

            return "EXISTING_ACCOUNT"

        raise AssertionError(
            "Unable to determine account status"
        )

    # ======================================
    # LOGOUT
    # ======================================

    def logout_account(self):

        print(
            "\n===== LOGOUT =====",
            flush=True
        )

        if not self.login.user_menu.is_visible():

            print(
                "[STEP] Return to Event List "
                "before Logout",
                flush=True
            )

            self.page.goto(
                self.base_url,
                wait_until="domcontentloaded"
            )

        expect(
            self.login.user_menu
        ).to_be_visible(
            timeout=15000
        )

        self.login.logout()

        self.login.verify_logout_success()

        self.capture(
            "04-logout-success"
        )

        print(
            "[PASS] Logout successful",
            flush=True
        )