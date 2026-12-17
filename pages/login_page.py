
import re

from playwright.sync_api import Page, expect


class LoginPage:

    INVALID_LENGTH_MESSAGE = (
        "กรุณากรอกเบอร์โทรศัพท์ให้ครบ 10 หลัก"
    )

    REPEATED_DIGITS_MESSAGE = (
        "กรุณากรอกเลขเบอร์โทรศัพท์"
    )

    def __init__(self, page: Page):

        self.page = page

        self.mobile_input = page.locator(
            'input[type="tel"]'
        )

        self.login_button = page.get_by_role(
            "button",
            name="LOGIN",
            exact=True
        )

        self.register_link = page.get_by_text(
            "New Register",
            exact=True
        )

        self.otp_heading = page.get_by_role(
            "heading",
            name="Mobile Phone Verification",
            exact=True
        )

        self.user_menu = page.get_by_role(
            "button",
            name="เปิดเมนูผู้ใช้",
            exact=True
        )

        self.logout_button = page.get_by_role(
            "menuitem",
            name="Logout",
            exact=True
        )

        self.unregistered_message = page.get_by_text(
            "ไม่พบเบอร์โทรศัพท์ในระบบ "
            "กรุณาสมัครสมาชิกก่อนเข้าสู่ระบบ",
            exact=True
        )

    # ======================================
    # OPEN LOGIN PAGE
    # ======================================

    def open(self, base_url):

        self.page.goto(
            f"{base_url.rstrip('/')}/login",
            wait_until="domcontentloaded"
        )

        self.verify_login_page()

    def verify_login_page(self):

        expect(
            self.mobile_input
        ).to_be_visible()

        expect(
            self.mobile_input
        ).to_be_editable()

        expect(
            self.login_button
        ).to_be_visible()

        expect(
            self.register_link
        ).to_be_visible()

    # ======================================
    # MOBILE INPUT
    # ======================================

    def fill_mobile(self, mobile):

        self.mobile_input.scroll_into_view_if_needed()

        self.mobile_input.fill(
            str(mobile)
        )

    def clear_mobile(self):

        self.mobile_input.clear()

        expect(
            self.mobile_input
        ).to_have_value("")

    def get_mobile_value(self):

        return self.mobile_input.input_value()

    def verify_mobile_value(self, expected):

        expect(
            self.mobile_input
        ).to_have_value(
            str(expected)
        )

    # ======================================
    # LOGIN ACTION
    # ======================================

    def click_login(self):

        self.login_button.scroll_into_view_if_needed()

        expect(
            self.login_button
        ).to_be_enabled()

        self.login_button.click()

    def request_otp(self, mobile):

        self.fill_mobile(mobile)

        self.click_login()

        self.verify_otp_requested()

    # ======================================
    # LOGIN VALIDATION
    # ======================================

    def verify_error_message(self, message):

        error = self.page.get_by_text(
            message,
            exact=True
        )

        expect(error).to_be_visible(
            timeout=10000
        )

        expect(error).to_have_text(message)

        return error.inner_text().strip()

    def verify_otp_not_opened(self):

        expect(
            self.otp_heading
        ).not_to_be_visible()

    def verify_login_rejected(self, message):

        actual_message = self.verify_error_message(
            message
        )

        self.verify_otp_not_opened()

        expect(
            self.user_menu
        ).not_to_be_visible()

        return actual_message

    def get_native_validation(self):

        return self.mobile_input.evaluate(
            """el => el.validationMessage || ''"""
        )

    def get_field_validation(self):

        return self.mobile_input.evaluate(
            """el => {
                return {
                    valid: el.validity.valid,
                    message: el.validationMessage,
                    ariaInvalid:
                        el.getAttribute('aria-invalid')
                };
            }"""
        )

    def verify_invalid_mobile(
        self,
        mobile,
        expected_message=""
    ):

        self.clear_mobile()

        if mobile:

            self.fill_mobile(mobile)

        actual = self.get_mobile_value()

        normalized = re.sub(
            r"[\s-]",
            "",
            actual
        )

        repeated = bool(
            re.fullmatch(
                r"([0-9])\1{9}",
                normalized
            )
        )

        valid_format = bool(
            re.fullmatch(
                r"0[0-9]{9}",
                normalized
            )
        )

        assert repeated or not valid_format, (
            "Test data unexpectedly became valid"
        )

        message = expected_message.strip() or (
            self.REPEATED_DIGITS_MESSAGE
            if repeated
            else self.INVALID_LENGTH_MESSAGE
        )

        self.verify_otp_not_opened()

        expect(
            self.user_menu
        ).not_to_be_visible()

        self.click_login()

        actual_message = self.verify_login_rejected(
            message
        )

        assert actual_message == message, (
            "ข้อความแจ้งเตือนไม่ตรงตามที่คาดหวัง"
        )

        return actual_message

    # ======================================
    # LOG-002
    # ======================================

    def verify_empty_mobile(
        self,
        expected_message=""
    ):

        return self.verify_invalid_mobile(
            "",
            expected_message
            or self.INVALID_LENGTH_MESSAGE
        )

    # ======================================
    # LOG-003
    # ======================================

    def verify_incomplete_mobile(
        self,
        expected_message=""
    ):

        return self.verify_invalid_mobile(
            "09999",
            expected_message
            or self.INVALID_LENGTH_MESSAGE
        )

    # ======================================
    # LOG-004
    # ======================================

    def verify_invalid_mobile_format(
        self,
        expected_message=""
    ):

        return self.verify_invalid_mobile(
            "abcdefghij",
            expected_message
            or self.INVALID_LENGTH_MESSAGE
        )

    # ======================================
    # OTP VERIFICATION
    # ======================================

    def verify_otp_requested(self):

        expect(
            self.otp_heading
        ).to_be_visible(
            timeout=30000
        )

    # ======================================
    # ACCOUNT VALIDATION
    # ======================================

    def verify_unregistered_account(self):

        expect(
            self.unregistered_message
        ).to_be_visible(
            timeout=15000
        )

        self.verify_otp_not_opened()

        return self.unregistered_message.inner_text()

    # ======================================
    # REGISTRATION NAVIGATION
    # ======================================

    def click_register(self):

        self.register_link.click()

    # ======================================
    # LOGIN SUCCESS
    # ======================================

    def verify_login_success(self):

        expect(
            self.user_menu
        ).to_be_visible(
            timeout=30000
        )

        expect(
            self.otp_heading
        ).not_to_be_visible()

    # ======================================
    # USER MENU
    # ======================================

    def open_user_menu(self):

        expect(
            self.user_menu
        ).to_be_visible()

        self.user_menu.click()

    # ======================================
    # LOGOUT
    # ======================================

    def logout(self):

        self.open_user_menu()

        expect(
            self.logout_button
        ).to_be_visible()

        self.logout_button.click()

        self.verify_logout_success()

    def verify_logout_success(self):

        expect(
            self.user_menu
        ).not_to_be_visible(
            timeout=15000
        )

    # ======================================
    # SCREENSHOT EVIDENCE
    # ======================================

    def capture(
        self,
        path,
        full_page=False
    ):

        self.page.screenshot(
            path=str(path),
            full_page=full_page,
            mask=[
                self.mobile_input,
                self.page.locator(
                    'input[maxlength="1"]'
                )
            ]
        )
