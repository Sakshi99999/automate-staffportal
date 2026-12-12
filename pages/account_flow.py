# ==========================================
# EXPOPASS STAFF PORTAL
# ACCOUNT FLOW
# ==========================================

import os
import re

import pytest

from playwright.sync_api import (
    expect,
    TimeoutError as PlaywrightTimeoutError
)

from config import (
    EXISTING_ACCOUNT,
    REGISTER_ACCOUNT,
    SAFE_MODE,
    SCREENSHOT_DIR,
    DEV_URL
)

from pages.login_page import LoginPage
from pages.register_page import RegisterPage
from pages.otp_modal import OTPModal

from utils.step_tracker import record_case


class AccountFlow:

    # ======================================
    # INITIALIZATION
    # ======================================

    def __init__(
        self,
        page,
        base_url,
        account_type="existing"
    ):

        self.page = page

        self.base_url = base_url.rstrip("/")

        self.login = LoginPage(page)

        self.otp = OTPModal(page)

        self._register = None

        self.set_account(account_type)

        self.test_otp_negative = (
            os.getenv(
                "QA_TEST_OTP_NEGATIVE",
                "0"
            ) == "1"
        )

        print(
            "[OTP MODE] Direct verification",
            flush=True
        )

    # ======================================
    # ACCOUNT SELECTION
    # ======================================

    def set_account(self, account_type):

        account_type = (
            account_type.strip().lower()
        )

        if account_type == "existing":

            self.account = EXISTING_ACCOUNT

        elif account_type == "register":

            self.account = REGISTER_ACCOUNT

        else:

            raise ValueError(
                "Invalid QA account type"
            )

        self.account_type = account_type

        self._register = None

    # ======================================
    # REGISTRATION PAGE
    # ======================================

    @property
    def register(self):

        if self._register is None:

            self._register = RegisterPage(
                self.page
            )

        return self._register

    # ======================================
    # ENVIRONMENT VALIDATION
    # ======================================

    def verify_environment(self):

        assert self.base_url == DEV_URL, (
            "DEV environment only"
        )

        assert not SAFE_MODE, (
            "Safety Guard is enabled"
        )

        assert re.fullmatch(
            r"0[0-9]{9}",
            self.account.mobile
        ), "Invalid QA mobile number"

        assert re.fullmatch(
            r"[0-9]{6}",
            self.account.otp
        ), "Invalid QA OTP"

        if self.account_type == "register":

            assert (
                self.account.mobile
                != EXISTING_ACCOUNT.mobile
            ), (
                "Registration account must be "
                "different from existing account"
            )

    # ======================================
    # REGISTRATION DATA VALIDATION
    # ======================================

    def verify_registration_data(self):

        citizen_id = self.account.citizen_id

        assert re.fullmatch(
            r"[0-9]{13}",
            citizen_id
        ), "Invalid QA citizen ID"

        checksum = (
            11 - sum(
                int(citizen_id[index])
                * (13 - index)
                for index in range(12)
            ) % 11
        ) % 10

        assert checksum == int(
            citizen_id[-1]
        ), "Invalid QA citizen ID checksum"

        assert re.fullmatch(
            r"[0-9]{10}",
            self.account.bank_account
        ), "Invalid QA bank account"

        assert re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            self.account.email
        ), "Invalid QA email"

    # ======================================
    # SCREENSHOT EVIDENCE
    # ======================================

    def capture(self, name, page=None):

        target_page = page or self.page

        SCREENSHOT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        try:

            target_page.screenshot(
                path=str(
                    SCREENSHOT_DIR /
                    (
                        f"ACCOUNT-"
                        f"{self.account_type}-"
                        f"{name}.png"
                    )
                ),
                full_page=True,
                mask=[
                    target_page.locator(
                        'input[type="tel"]'
                    ),
                    target_page.locator(
                        'input[maxlength="1"]'
                    ),
                    target_page.locator(
                        '[name="citizenId"]'
                    ),
                    target_page.locator(
                        '[name="accountNo"]'
                    ),
                    target_page.locator(
                        '[name="email"]'
                    ),
                    target_page.locator(
                        '[name="mobileNo"]'
                    ),
                    target_page.locator(
                        'input[type="email"]'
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
    # OTP CHECKPOINT
    # ======================================

    def otp_checkpoint(
        self,
        case_id,
        action,
        actual
    ):

        try:

            action()

        except (
            AssertionError,
            PlaywrightTimeoutError
        ) as error:

            self.capture(
                f"{case_id}-failed"
            )

            record_case(
                case_id,
                "FAIL",
                "ผลการตรวจสอบไม่ตรงตามที่คาดหวัง "
                f"({type(error).__name__})"
            )

            return False

        else:

            self.capture(
                f"{case_id}-passed"
            )

            record_case(
                case_id,
                "PASS",
                actual
            )

            return True

    # ======================================
    # MANUAL HCAPTCHA RECOVERY
    # ======================================

    def recover_captcha(self):

        if not self.otp.is_captcha_required():

            return

        self.capture(
            "hcaptcha-required"
        )

        print(
            "[HCAPTCHA] กรุณายืนยันตัวตนด้วยตนเอง",
            flush=True
        )

        self.otp.verify_captcha_required()

        self.otp.wait_for_manual_captcha()

        self.otp.wait_for_captcha_cooldown()

        old_reference = (
            self.otp.get_reference()
        )

        self.otp.click_resend()

        expect(
            self.otp.reference
        ).not_to_have_text(
            old_reference,
            timeout=30000
        )

        self.otp.wait_for_inputs_ready()

        expect(
            self.otp.captcha_message
        ).not_to_be_visible()

        for index in range(6):

            expect(
                self.otp.otp_inputs.nth(index)
            ).to_have_value("")

        self.capture(
            "hcaptcha-completed"
        )

        print(
            "[STEP] Manual hCaptcha completed",
            flush=True
        )

    # ======================================
    # OTP MODAL
    # LOG-005
    # ======================================

    def verify_otp_request(self):

        self.otp.verify_modal_visible()

        self.otp.get_reference()

        expect(
            self.otp.otp_inputs
        ).to_have_count(6)

        expect(
            self.otp.countdown
        ).to_be_visible()

        self.capture(
            "LOG-005-otp-request"
        )

    # ======================================
    # INCOMPLETE OTP
    # LOG-006
    # ======================================

    def test_incomplete_otp(self):

        def action():

            self.otp.fill_otp("123")

            self.otp.verify_incomplete_otp()

        self.otp_checkpoint(
            "LOG-006",
            action,
            "เมื่อกรอกรหัส OTP ไม่ครบ 6 หลัก "
            "และกด Verify Account "
            "ระบบแสดงข้อความแจ้งเตือน "
            "และไม่อนุญาตให้เข้าสู่ระบบ"
        )

    # ======================================
    # INVALID OTP
    # LOG-007
    # ======================================

    def test_invalid_otp(self):

        wrong_otp = (
            "000000"
            if self.account.otp != "000000"
            else "111111"
        )

        expected_message = os.getenv(
            "QA_INVALID_OTP_MESSAGE",
            ""
        ).strip() or (
            "รหัส OTP ไม่ถูกต้อง"
        )

        def action():

            self.otp.fill_otp(
                wrong_otp
            )

            self.otp.click_verify()

            self.otp.verify_invalid_otp(
                expected_message
            )

        self.otp_checkpoint(
            "LOG-007",
            action,
            "ระบบปฏิเสธรหัส OTP ที่ไม่ถูกต้อง "
            "แสดงข้อความแจ้งเตือน "
            "และไม่อนุญาตให้เข้าสู่ระบบ"
        )

        assert not self.login.user_menu.is_visible(), (
            "Unexpected authentication "
            "after invalid OTP"
        )

        self.otp.verify_modal_visible()

    # ======================================
    # VERIFY OTP
    # ======================================

    def verify_otp(
        self,
        track_login=False
    ):

        # ==================================
        # OTP REQUEST
        # ==================================

        if track_login:

            passed = self.otp_checkpoint(
                "LOG-005",
                self.verify_otp_request,
                "ระบบแสดงหน้าต่างยืนยันหมายเลข"
                "โทรศัพท์ พร้อมช่องกรอกรหัส OTP "
                "จำนวน 6 หลัก หมายเลข Reference "
                "และข้อความนับถอยหลัง"
            )

            assert passed, (
                "OTP modal verification failed"
            )

        else:

            self.otp.verify_modal_visible()

        # ==================================
        # HANDLE HCAPTCHA IF REQUIRED
        # ==================================

        self.recover_captcha()

        # ==================================
        # NEGATIVE OTP VALIDATION
        # ==================================

        if track_login:

            self.test_incomplete_otp()

            assert not self.login.user_menu.is_visible(), (
                "Unexpected authentication "
                "after incomplete OTP"
            )

            self.otp.verify_modal_visible()

            self.recover_captcha()

            if self.test_otp_negative:

                self.test_invalid_otp()

                self.recover_captcha()

            else:

                record_case(
                    "LOG-007",
                    "SKIP",
                    "ไม่ได้เปิดการทดสอบ OTP "
                    "ที่ไม่ถูกต้องในรอบนี้"
                )

        # ==================================
        # NO EXPIRATION WAIT
        # NO CLOCK SIMULATION
        # NO ADDITIONAL BROWSER CONTEXT
        # ==================================

        assert not self.otp.expired_message.is_visible(), (
            "OTP expired before verification; "
            "a fresh authorized OTP is required"
        )

        # ==================================
        # VALID OTP
        # ==================================

        print(
            "[OTP] Continue with valid QA OTP",
            flush=True
        )

        self.otp.fill_otp(
            self.account.otp
        )

        self.otp.verify_otp_value(
            self.account.otp
        )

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

        expect(
            self.otp.heading
        ).not_to_be_visible()

    # ======================================
    # LOGIN COMPLETION
    # LOG-010
    # ======================================

    def complete_login(
        self,
        track_otp=False
    ):

        try:

            self.verify_otp(
                track_login=track_otp
            )

            self.verify_authenticated()

        except Exception as error:

            self.capture(
                "LOG-010-failed"
            )

            record_case(
                "LOG-010",
                "FAIL",
                "ไม่สามารถเข้าสู่ระบบสำเร็จ "
                f"({type(error).__name__})"
            )

            raise

        else:

            self.capture(
                "LOG-010-passed"
            )

            record_case(
                "LOG-010",
                "PASS",
                "ระบบยืนยันรหัส OTP ที่ถูกต้อง "
                "ปิดหน้าต่างยืนยันตัวตน "
                "และแสดงเมนูผู้ใช้งานสำเร็จ"
            )

            print(
                "[PASS] Login successful",
                flush=True
            )

    # ======================================
    # REGISTRATION
    # ======================================

    def register_account(self):

        self.verify_environment()

        self.verify_registration_data()

        print(
            "\n===== REGISTRATION =====",
            flush=True
        )

        self.register.open()

        self.register.fill_all(
            self.account.mobile,
            self.account.citizen_id,
            self.account.bank_account,
            email=self.account.email
        )

        self.capture(
            "01-registration-form"
        )

        self.register.submit()

        self.verify_otp(
            track_login=False
        )

        expect(
            self.page
        ).to_have_url(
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
    # OPEN LOGIN PAGE
    # LOG-001
    # ======================================

    def open_login(self):

        try:

            self.login.open(
                self.base_url
            )

            self.login.verify_login_page()

            self.capture(
                "LOG-001-login-page"
            )

            record_case(
                "LOG-001",
                "PASS",
                "ระบบแสดงหน้าเข้าสู่ระบบ "
                "พร้อมช่องกรอกหมายเลขโทรศัพท์ "
                "ปุ่ม LOGIN และ New Register "
                "ได้อย่างถูกต้อง"
            )

        except Exception:

            self.capture(
                "LOG-001-failed"
            )

            record_case(
                "LOG-001",
                "FAIL",
                "ไม่สามารถเปิดหน้าเข้าสู่ระบบ "
                "หรือไม่พบองค์ประกอบที่จำเป็น"
            )

            raise

    # ======================================
    # LOGIN
    # ======================================

    def login_account(
        self,
        track_otp=False
    ):

        self.verify_environment()

        print(
            "\n===== LOGIN =====",
            flush=True
        )

        self.open_login()

        self.login.fill_mobile(
            self.account.mobile
        )

        self.login.click_login()

        self.complete_login(
            track_otp=track_otp
        )

    # ======================================
    # CHECK ACCOUNT STATUS
    # ======================================

    def ensure_account(
        self,
        allow_registration=True,
        track_otp=False
    ):

        self.verify_environment()

        print(
            "\n===== CHECK ACCOUNT =====",
            flush=True
        )

        print(
            f"[ACCOUNT TYPE] {self.account_type}",
            flush=True
        )

        self.open_login()

        self.login.fill_mobile(
            self.account.mobile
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

        # ==================================
        # NEW ACCOUNT
        # ==================================

        if unregistered.is_visible():

            self.capture(
                "00-unregistered"
            )

            if not allow_registration:

                pytest.skip(
                    "QA account is not registered"
                )

            try:

                self.register_account()

                self.login_account(
                    track_otp=track_otp
                )

            except Exception as error:

                self.capture(
                    "REG-022-failed"
                )

                record_case(
                    "REG-022",
                    "FAIL",
                    "ไม่สามารถลงทะเบียน "
                    "และเข้าสู่ระบบได้ครบตามขั้นตอน "
                    f"({type(error).__name__})"
                )

                raise

            else:

                self.capture(
                    "REG-022-passed"
                )

                record_case(
                    "REG-022",
                    "PASS",
                    "ระบบลงทะเบียนบัญชีผู้ใช้งานใหม่ "
                    "และสามารถเข้าสู่ระบบด้วยบัญชี "
                    "ที่ลงทะเบียนได้สำเร็จ"
                )

                return "NEW_ACCOUNT"

        # ==================================
        # EXISTING ACCOUNT
        # ==================================

        if otp_heading.is_visible():

            self.complete_login(
                track_otp=track_otp
            )

            if self.account_type == "register":

                record_case(
                    "REG-022",
                    "SKIP",
                    "หมายเลขโทรศัพท์ที่กำหนด "
                    "สำหรับลงทะเบียนใหม่ "
                    "มีบัญชีอยู่ในระบบแล้ว"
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