import os
import re

from playwright.sync_api import Page, expect


class OTPModal:

    def __init__(self, page: Page):

        self.page = page

        self.heading = page.get_by_text(
            "Mobile Phone Verification",
            exact=True
        )

        self.otp_inputs = page.locator(
            'input[maxlength="1"]'
        )

        self.verify_button = page.get_by_role(
            "button",
            name="Verify Account",
            exact=True
        )

        self.resend_button = page.get_by_text(
            "ขอ OTP ใหม่",
            exact=True
        )

        self.expired_message = page.get_by_text(
            "รหัส OTP หมดเวลาแล้ว กรุณาขอรหัสใหม่",
            exact=True
        )

        self.reference = page.get_by_text(
            re.compile(r"^Reference:")
        )

        self.user_menu = page.get_by_role(
            "button",
            name="เปิดเมนูผู้ใช้",
            exact=True
        )

    def verify_modal_visible(self):

        expect(
            self.heading
        ).to_be_visible(
            timeout=30000
        )

        expect(
            self.otp_inputs
        ).to_have_count(6)

        expect(
            self.verify_button
        ).to_be_visible()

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

        self.page.wait_for_timeout(500)

        self.clear_otp()

        for index, digit in enumerate(otp):

            field = self.otp_inputs.nth(index)

            print(
                f"[OTP] Entering digit {index + 1}/6",
                flush=True
            )

            field.scroll_into_view_if_needed()

            field.fill(digit)

            expect(field).to_have_value(digit)

            if os.getenv("QA_VISUAL", "1") != "0":

                self.page.wait_for_timeout(300)

        for index in range(6):

            expected = (
                otp[index]
                if index < len(otp)
                else ""
            )

            expect(
                self.otp_inputs.nth(index)
            ).to_have_value(expected)

        if os.getenv("QA_VISUAL", "1") != "0":

            self.page.wait_for_timeout(1000)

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

        assert self.get_otp_value() == str(expected), (
            "OTP input value does not match"
        )

    def verify_incomplete_otp(self):

        actual = self.get_otp_value()

        assert len(actual) < 6

        expect(
            self.verify_button
        ).to_be_disabled()

        expect(
            self.user_menu
        ).not_to_be_visible()

        return len(actual)

    def click_verify(self):

        self.verify_modal_visible()

        for index in range(6):

            assert re.fullmatch(
                r"[0-9]",
                self.otp_inputs.nth(index).input_value()
            ), f"Missing OTP digit {index + 1}"

        expect(
            self.verify_button
        ).to_be_enabled()

        print(
            "[OTP] Clicking Verify Account",
            flush=True
        )

        self.verify_button.click()

    def verify_error_message(self, message):

        error = self.page.get_by_text(
            message,
            exact=True
        )

        expect(error).to_be_visible(
            timeout=15000
        )

        return error.inner_text()

    def verify_invalid_otp(self, message):

        actual = self.verify_error_message(
            message
        )

        expect(
            self.heading
        ).to_be_visible()

        expect(
            self.user_menu
        ).not_to_be_visible()

        return actual

    def get_reference(self):

        expect(
            self.reference
        ).to_be_visible()

        return self.reference.inner_text().strip()

    def wait_for_expiration(
        self,
        timeout=180000
    ):

        print(
            "[OTP] Waiting for expiration",
            flush=True
        )

        expect(
            self.expired_message
        ).to_be_visible(
            timeout=timeout
        )

        return self.expired_message.inner_text()

    def verify_expired_otp(self):

        expect(
            self.expired_message
        ).to_be_visible()

        expect(
            self.verify_button
        ).to_be_disabled()

        expect(
            self.user_menu
        ).not_to_be_visible()

    def wait_for_resend(
        self,
        timeout=180000
    ):

        expect(
            self.resend_button
        ).to_be_visible(
            timeout=timeout
        )

        expect(
            self.resend_button
        ).to_be_enabled(
            timeout=timeout
        )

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

        return {
            "old_reference": old_reference,
            "new_reference": self.get_reference()
        }

    def verify_login_success(self):

        expect(
            self.user_menu
        ).to_be_visible(
            timeout=30000
        )

        expect(
            self.heading
        ).not_to_be_visible()

    def is_captcha_required(self):

        frames = self.page.locator(
            'iframe[src*="hcaptcha.com"]'
        )

        for index in range(frames.count()):

            frame = frames.nth(index)

            if not frame.is_visible():

                continue

            title = (
                frame.get_attribute("title") or ""
            ).lower()

            src = (
                frame.get_attribute("src") or ""
            ).lower()

            if (
                "challenge" in title
                or "frame=challenge" in src
                or "checkbox" in title
            ):

                return True

        return False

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