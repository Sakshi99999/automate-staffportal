# ==========================================
# EXPOPASS STAFF PORTAL
# OTP MODAL
# ==========================================

import os
import re

from playwright.sync_api import Page, expect


class OTPModal:

    OTP_DURATION_SECONDS = 120
    RESEND_COOLDOWN_SECONDS = 60

    INCOMPLETE_MESSAGE = (
        "กรุณากรอกรหัส OTP ให้ครบ 6 หลัก"
    )

    INVALID_MESSAGE = (
        "รหัส OTP ไม่ถูกต้อง"
    )

    EXPIRED_MESSAGE = (
        "รหัส OTP หมดเวลาแล้ว กรุณาขอรหัสใหม่"
    )

    CAPTCHA_MESSAGE = (
        "กรอกรหัส OTP ไม่ถูกต้องครบ 3 ครั้ง"
    )

    RESEND_MESSAGE = (
        "ไม่ได้รับรหัส ส่งรหัสอีกครั้ง"
    )

    # ======================================
    # INITIALIZATION
    # ======================================

    def __init__(self, page: Page):

        self.page = page

        self.dialog = page.get_by_role(
            "dialog",
            name="Mobile Phone Verification"
        )

        self.heading = self.dialog.get_by_role(
            "heading",
            name="Mobile Phone Verification",
            exact=True
        )

        self.otp_inputs = self.dialog.locator(
            'input[maxlength="1"]'
        )

        self.verify_button = self.dialog.get_by_role(
            "button",
            name="Verify Account",
            exact=True
        )

        self.resend_button = self.dialog.get_by_role(
            "button",
            name=self.RESEND_MESSAGE,
            exact=True
        )

        self.resend_control = self.dialog.get_by_role(
            "button",
            name=re.compile(
                r"ไม่ได้รับรหัส ส่งรหัสอีกครั้ง"
                r"|ส่งรหัสอีกครั้งได้ใน"
                r"|กำลังส่งรหัสใหม่"
            )
        )

        self.close_button = self.dialog.get_by_role(
            "button",
            name="ปิดหน้าต่าง OTP",
            exact=True
        )

        self.expired_message = self.dialog.get_by_text(
            self.EXPIRED_MESSAGE,
            exact=True
        )

        self.reference = self.dialog.get_by_text(
            re.compile(r"^Reference:")
        )

        self.countdown = self.dialog.get_by_role(
            "status"
        )

        self.user_menu = page.get_by_role(
            "button",
            name="เปิดเมนูผู้ใช้",
            exact=True
        )

        self.captcha_message = self.dialog.get_by_text(
            self.CAPTCHA_MESSAGE,
            exact=False
        )

        self.captcha_success = self.dialog.get_by_text(
            re.compile(r"^ยืนยันตัวตนสำเร็จ")
        )

        self.captcha_ready = self.dialog.get_by_text(
            "ยืนยันตัวตนสำเร็จ กรุณากดขอรหัส OTP ใหม่",
            exact=True
        )

    # ======================================
    # VERIFY OTP MODAL
    # ======================================

    def verify_modal_visible(self):

        expect(
            self.heading
        ).to_be_visible(timeout=30000)

        expect(
            self.otp_inputs
        ).to_have_count(6)

        expect(
            self.verify_button
        ).to_be_visible()

        expect(
            self.reference
        ).to_be_visible()

    # ======================================
    # COUNTDOWN
    # ======================================

    def get_remaining_seconds(self):
        # Accept a visible timer with either one or two minute digits.
        timer = self.dialog.get_by_text(
            re.compile(r"(?:รหัส OTP จะหมดอายุใน|OTP.*(?:expire|remaining))\s*[:：]?\s*\d{1,2}:\d{2}", re.I)
        ).filter(visible=True)
        expect(timer.first).to_be_visible(timeout=15000)
        text = timer.first.inner_text()
        match = re.search(r"(\d{1,2}):(\d{2})", text)
        assert match, "OTP countdown not found"
        minutes, seconds = map(int, match.groups())
        assert 0 <= seconds < 60, "Invalid countdown seconds"
        return minutes * 60 + seconds

    def verify_active_countdown(self):
        remaining = self.get_remaining_seconds()
        assert 0 < remaining <= self.OTP_DURATION_SECONDS, "Invalid OTP countdown range"
        print(f"[OTP] Countdown verified: {remaining} seconds remaining", flush=True)
        return remaining

    # ======================================
    # OTP INPUT
    # ======================================

    def wait_for_inputs_ready(self):

        self.verify_modal_visible()

        for index in range(6):

            field = self.otp_inputs.nth(index)

            expect(field).to_be_visible()

            expect(field).to_be_enabled()

            expect(field).to_be_editable()

    def clear_otp(self):

        self.wait_for_inputs_ready()

        for index in range(6):

            field = self.otp_inputs.nth(index)

            if field.input_value():

                field.clear()

        for index in range(6):

            expect(
                self.otp_inputs.nth(index)
            ).to_have_value("")

    def fill_otp(self, otp):

        otp = str(otp)

        if not re.fullmatch(
            r"[0-9]{0,6}",
            otp
        ):

            raise ValueError(
                "OTP must contain 0-6 digits"
            )

        self.wait_for_inputs_ready()

        self.clear_otp()

        for index, digit in enumerate(otp):

            field = self.otp_inputs.nth(index)

            print(
                f"[OTP] Entering digit {index + 1}/6",
                flush=True
            )

            field.scroll_into_view_if_needed()

            field.fill(digit)

            expect(
                field
            ).to_have_value(digit)

            if os.getenv(
                "QA_VISUAL",
                "1"
            ) == "1":

                self.page.wait_for_timeout(150)

        for index in range(6):

            expected = (
                otp[index]
                if index < len(otp)
                else ""
            )

            expect(
                self.otp_inputs.nth(index)
            ).to_have_value(expected)

        self.verify_otp_value(otp)

        print(
            f"[OTP] Verified {len(otp)}/6 digits",
            flush=True
        )

    def get_otp_value(self):

        return "".join(
            self.otp_inputs.nth(index).input_value()
            for index in range(
                self.otp_inputs.count()
            )
        )

    def verify_otp_value(self, expected):

        assert (
            self.get_otp_value() == str(expected)
        ), "OTP input value does not match"

    # ======================================
    # INCOMPLETE OTP
    # LOG-006
    # ======================================

    def verify_incomplete_otp(self):

        actual = self.get_otp_value()

        assert len(actual) < 6, (
            "OTP must contain fewer than 6 digits"
        )

        expect(
            self.verify_button
        ).to_be_enabled()

        self.verify_button.click()

        self.verify_error_message(
            self.INCOMPLETE_MESSAGE
        )

        expect(
            self.heading
        ).to_be_visible()

        expect(
            self.user_menu
        ).not_to_be_visible()

        return len(actual)

    # ======================================
    # VERIFY ACCOUNT
    # ======================================

    def click_verify(self):

        self.verify_modal_visible()

        assert re.fullmatch(
            r"[0-9]{6}",
            self.get_otp_value()
        ), "OTP must contain 6 digits"

        expect(
            self.verify_button
        ).to_be_enabled()

        print(
            "[OTP] Clicking Verify Account",
            flush=True
        )

        self.verify_button.click()

    # ======================================
    # ERROR VALIDATION
    # LOG-007
    # ======================================

    def verify_error_message(self, message):

        # Match the complete warning, not a substring of another alert.
        expected = " ".join(message.split())
        if not expected:
            raise ValueError("Expected OTP message must not be empty")

        pattern = re.compile(
            r"^\s*" + r"\s+".join(re.escape(part) for part in expected.split()) + r"\s*$"
        )
        error = self.dialog.get_by_role("alert").filter(has_text=pattern)
        expect(error).to_be_visible(timeout=15000)
        expect(error).to_have_text(expected)
        actual = error.inner_text().strip()
        assert " ".join(actual.split()) == expected, "Unexpected OTP warning"
        return actual

    def verify_invalid_otp(
        self,
        message=None
    ):

        actual = self.verify_error_message(
            message or self.INVALID_MESSAGE
        )

        expect(
            self.heading
        ).to_be_visible()

        expect(
            self.user_menu
        ).not_to_be_visible()

        return actual

    # ======================================
    # REFERENCE
    # ======================================

    def get_reference(self):

        expect(
            self.reference
        ).to_be_visible()

        text = self.reference.inner_text().strip()
        assert re.fullmatch(r"Reference:\s*\S.*", text), (
            "OTP reference value is missing"
        )
        return text

    # ======================================
    # OTP EXPIRATION - REAL MODE
    # LOG-008
    # ======================================

    def wait_for_expiration(
        self,
        timeout=120000
    ):

        print(
            "[OTP] Waiting for real expiration",
            flush=True
        )

        expect(
            self.expired_message
        ).to_be_visible(timeout=timeout)

        return self.expired_message.inner_text()

    # ======================================
    # OTP EXPIRATION - FAST UI MODE
    # LOG-008
    # ======================================

    def simulate_expiration(self):

        # ต้องติดตั้ง page.clock.install()
        # ก่อนเปิดหน้าเว็บไซต์ใน Context แยก

        assert not self.is_captcha_required(), (
            "Cannot simulate timer during hCaptcha"
        )

        remaining = (
            self.verify_active_countdown()
        )

        print(
            "[OTP FAST] Simulating UI countdown",
            flush=True
        )

        self.page.clock.run_for(
            (remaining + 2) * 1000
        )

        expect(
            self.expired_message
        ).to_be_visible(timeout=10000)

        self.verify_expired_otp()

        print(
            "[OTP FAST] UI expiration verified",
            flush=True
        )

    def verify_expired_otp(self):

        expect(
            self.expired_message
        ).to_be_visible()

        expect(
            self.verify_button
        ).to_be_disabled()

        for index in range(6):

            expect(
                self.otp_inputs.nth(index)
            ).to_be_disabled()

        expect(
            self.resend_button
        ).to_be_enabled()

        expect(
            self.user_menu
        ).not_to_be_visible()

    # ======================================
    # RESEND OTP
    # LOG-009
    # ======================================

    def wait_for_resend(
        self,
        timeout=120000
    ):

        expect(
            self.resend_button
        ).to_be_visible(timeout=timeout)

        expect(
            self.resend_button
        ).to_be_enabled(timeout=timeout)

    def click_resend(self):

        self.wait_for_resend()

        self.resend_button.click()

    def resend_otp(self):

        old_reference = self.get_reference()

        self.click_resend()

        expect(
            self.reference
        ).not_to_have_text(
            old_reference,
            timeout=30000
        )

        self.verify_modal_visible()

        self.wait_for_inputs_ready()

        new_reference = self.get_reference()

        assert (
            new_reference != old_reference
        ), "OTP reference did not change"

        for index in range(6):

            expect(
                self.otp_inputs.nth(index)
            ).to_have_value("")

        self.verify_active_countdown()

        expect(
            self.resend_button
        ).to_be_disabled()

        print(
            "[OTP] Resend verified",
            flush=True
        )

        return {
            "old_reference": old_reference,
            "new_reference": new_reference
        }

    # ======================================
    # HCAPTCHA DETECTION
    # ======================================

    def is_captcha_required(self):

        if self.captcha_message.is_visible():

            return True

        frames = self.dialog.locator(
            'iframe[src*="hcaptcha.com"]'
        )

        for index in range(frames.count()):

            if frames.nth(index).is_visible():

                return True

        return False

    def verify_captcha_required(self):

        expect(
            self.captcha_message
        ).to_be_visible(timeout=15000)

        for index in range(6):

            expect(
                self.otp_inputs.nth(index)
            ).to_be_disabled()

        expect(
            self.verify_button
        ).to_be_disabled()

        expect(
            self.resend_control
        ).to_be_disabled()

    # ======================================
    # MANUAL HCAPTCHA
    # ======================================

    def wait_for_manual_captcha(
        self,
        timeout=300000
    ):

        self.verify_captcha_required()

        print(
            "\n" + "=" * 60,
            flush=True
        )

        print(
            "[HCAPTCHA] กรุณายืนยันตัวตนด้วยตนเอง",
            flush=True
        )

        print(
            "=" * 60,
            flush=True
        )

        expect(
            self.captcha_success
        ).to_be_visible(timeout=timeout)

        for index in range(6):

            expect(
                self.otp_inputs.nth(index)
            ).to_have_value("")

            expect(
                self.otp_inputs.nth(index)
            ).to_be_disabled()

        expect(
            self.verify_button
        ).to_be_disabled()

        print(
            "[HCAPTCHA] ยืนยันตัวตนสำเร็จ",
            flush=True
        )

    def wait_for_captcha_cooldown(self):

        print(
            "[HCAPTCHA] Waiting for real cooldown",
            flush=True
        )

        expect(
            self.captcha_ready
        ).to_be_visible(timeout=90000)

        self.wait_for_resend(
            timeout=15000
        )

        print(
            "[HCAPTCHA] Resend available",
            flush=True
        )

    def complete_manual_captcha(self):

        self.wait_for_manual_captcha()

        self.wait_for_captcha_cooldown()

        result = self.resend_otp()

        expect(
            self.captcha_message
        ).not_to_be_visible()

        return result

    # ======================================
    # CLOSE MODAL
    # ======================================

    def close(self):

        expect(
            self.close_button
        ).to_be_enabled()

        self.close_button.click()

        expect(
            self.heading
        ).not_to_be_visible()

    # ======================================
    # LOGIN SUCCESS
    # ======================================

    def verify_login_success(self):

        expect(
            self.user_menu
        ).to_be_visible(timeout=30000)

        expect(
            self.heading
        ).not_to_be_visible()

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
                self.otp_inputs,
                self.page.locator(
                    'input[type="tel"]'
                )
            ]
        )