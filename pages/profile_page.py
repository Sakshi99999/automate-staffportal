# ==========================================
# EXPOPASS STAFF PORTAL
# PROFILE MANAGEMENT PAGE
# ==========================================

import os

from playwright.sync_api import Page, expect

from config import SAFE_MODE, SCREENSHOT_DIR


class ProfilePage:

    def __init__(self, page: Page):

        self.page = page

        self.user_menu = page.get_by_role(
            "button",
            name="เปิดเมนูผู้ใช้",
            exact=True
        )

        self.profile_menu = page.get_by_role(
            "menuitem",
            name="My Profile",
            exact=True
        )

        self.edit_button = page.get_by_role(
            "button",
            name="Edit Profile",
            exact=True
        )

        self.save_button = page.get_by_role(
            "button",
            name="Save Changes",
            exact=True
        )

        self.back_button = page.get_by_role(
            "button",
            name="Back",
            exact=True
        )

        self.personal_information = (
            page.get_by_role("group")
            .filter(
                has_text=(
                    "Personal Information / ข้อมูลส่วนตัว"
                )
            )
            .filter(
                has=page.get_by_text(
                    "Nickname / ชื่อเล่น*",
                    exact=True
                )
            )
        )

    # ======================================
    # COMMON FUNCTIONS
    # ======================================

    def focus_field(self, locator):

        expect(locator).to_be_visible(
            timeout=15000
        )

        locator.scroll_into_view_if_needed()

    def click_visible(self, locator):

        self.focus_field(locator)

        expect(locator).to_be_enabled()

        locator.click()

    # ======================================
    # PRF-001: OPEN MY PROFILE
    # ======================================

    def open(self):

        print(
            "\n--- OPEN MY PROFILE ---",
            flush=True
        )

        self.click_visible(
            self.user_menu
        )

        self.click_visible(
            self.profile_menu
        )

        self.verify_profile_page()

    def verify_profile_page(self):

        expect(
            self.personal_information
        ).to_be_visible(
            timeout=15000
        )

        expect(
            self.edit_button
        ).to_be_visible(
            timeout=15000
        )

        expect(
            self.nickname_field()
        ).to_be_visible()

    # ======================================
    # PROFILE FIELD LOCATORS
    # ======================================

    def nickname_field(self):

        label = self.personal_information.get_by_text(
            "Nickname / ชื่อเล่น*",
            exact=True
        )

        return label.locator(
            "xpath=following::input"
            "[not(@type='hidden')][1]"
        )

    def field(self, name):

        return self.page.locator(
            f'[name="{name}"]'
        )

    def field_by_label(self, label_text):

        label = self.page.get_by_text(
            label_text,
            exact=True
        )

        return label.locator(
            "xpath=following::input"
            "[not(@type='hidden')][1]"
        )

    # ======================================
    # PRF-002: EDIT PROFILE
    # ======================================

    def edit(self):

        print(
            "\n--- EDIT PROFILE ---",
            flush=True
        )

        self.click_visible(
            self.edit_button
        )

        self.verify_edit_mode()

    def verify_edit_mode(self):

        expect(
            self.nickname_field()
        ).to_be_editable(
            timeout=15000
        )

        expect(
            self.save_button
        ).to_be_visible()

    # ======================================
    # READ PROFILE INFORMATION
    # ======================================

    def get_nickname(self):

        nickname = self.nickname_field()

        expect(nickname).to_be_visible()

        return nickname.input_value()

    def get_field_value(self, name):

        field = self.field(name)

        expect(field).to_be_visible()

        return field.input_value()

    # ======================================
    # PRF-003: VALID PROFILE INFORMATION
    # ======================================

    def fill_nickname(self, value):

        nickname = self.nickname_field()

        self.focus_field(nickname)

        expect(nickname).to_be_editable()

        nickname.fill(str(value))

        expect(nickname).to_have_value(
            str(value)
        )

        nickname.press("Tab")

        expect(nickname).to_have_value(str(value))
        if str(value).strip():
            expect(nickname).not_to_have_attribute("aria-invalid", "true")
            assert nickname.evaluate("el => el.validity.valid"), (
                "ชื่อเล่นไม่ผ่านการตรวจสอบรูปแบบข้อมูล"
            )
            message = os.getenv("QA_PROFILE_REQUIRED_MESSAGE", "").strip()
            if message:
                expect(self.page.get_by_text(message, exact=True).filter(visible=True)).not_to_be_visible()

        return nickname.input_value()

    def fill_field(self, name, value):

        field = self.field(name)

        self.focus_field(field)

        expect(field).to_be_editable()

        field.fill(str(value))

        expect(field).to_have_value(
            str(value)
        )

        field.press("Tab")

        return field.input_value()

    def select_field(self, name, value):

        field = self.field(name)

        self.focus_field(field)

        expect(field).to_be_enabled()

        field.select_option(
            value=str(value)
        )

        expect(field).to_have_value(
            str(value)
        )

    def verify_nickname(self, expected):

        expect(
            self.nickname_field()
        ).to_have_value(
            str(expected),
            timeout=15000
        )

    def choose_test_nickname(self):

        current = self.get_nickname()

        return (
            "มาการอง"
            if current != "มาการอง"
            else "โมจิ"
        )

    # ======================================
    # PRF-004: INVALID PROFILE INFORMATION
    # ======================================

    def clear_nickname(self):

        nickname = self.nickname_field()

        self.focus_field(nickname)

        expect(nickname).to_be_editable()

        nickname.clear()

        nickname.press("Tab")

        expect(nickname).to_have_value("")

    def verify_validation_message(self, message):

        error = self.page.get_by_text(
            message,
            exact=True
        ).filter(visible=True)

        expect(error).to_be_visible(
            timeout=15000
        )

        expect(error).to_have_text(message)
        return error.inner_text().strip()

    def verify_nickname_invalid(self):

        expect(
            self.nickname_field()
        ).to_have_attribute(
            "aria-invalid",
            "true"
        )

    def verify_required_nickname(self):
        nickname = self.nickname_field()
        expect(nickname).to_have_value("")
        expect(nickname).to_be_editable()
        message = os.getenv("QA_PROFILE_REQUIRED_MESSAGE", "").strip()
        for _ in range(15):
            if message:
                feedback = self.page.get_by_text(message, exact=True).filter(visible=True)
                if feedback.count() == 1:
                    return "ระบบแสดงข้อความแจ้งเตือน: " + self.verify_validation_message(message)
            if self.save_button.is_disabled():
                return "ระบบปิดปุ่ม Save Changes เมื่อไม่ได้กรอกชื่อเล่น"
            if nickname.evaluate("el => el.willValidate && el.validity.valueMissing"):
                return "ระบบตรวจพบว่าช่องชื่อเล่นที่จำเป็นยังไม่ได้กรอก"
            if nickname.get_attribute("aria-invalid") == "true":
                return "ระบบระบุว่าข้อมูลในช่องชื่อเล่นไม่ถูกต้อง"
            self.page.wait_for_timeout(200)
        raise AssertionError("ไม่พบหลักฐานการตรวจสอบชื่อเล่นว่าง")

    def verify_save_disabled(self):

        expect(
            self.save_button
        ).to_be_disabled()

    # ======================================
    # PRF-005: SAVE PROFILE
    # ======================================

    def save(self):

        if SAFE_MODE:

            raise RuntimeError(
                "Safety Guard is enabled. "
                "Profile saving is not permitted."
            )

        print(
            "\n--- SAVE PROFILE ---",
            flush=True
        )

        expected_nickname = self.get_nickname()

        self.click_visible(
            self.save_button
        )

        self.verify_save_success()
        self.verify_nickname(expected_nickname)

    def verify_save_success(self):

        expect(
            self.edit_button
        ).to_be_visible(
            timeout=20000
        )

        expect(
            self.save_button
        ).not_to_be_visible()

        expect(
            self.nickname_field()
        ).not_to_be_editable()

    # ======================================
    # PRF-006: VERIFY DATA AFTER RELOAD
    # ======================================

    def reload(self):

        self.page.reload(
            wait_until="domcontentloaded"
        )

        self.verify_profile_page()

    def verify_persistence(self, expected):

        print(
            "\n--- VERIFY PROFILE PERSISTENCE ---",
            flush=True
        )

        self.reload()

        self.verify_nickname(expected)

        return self.get_nickname()

    # ======================================
    # DISCARD UNSAVED CHANGES
    # ======================================

    def discard_changes(self):

        self.reload()

    # ======================================
    # RESTORE ORIGINAL PROFILE
    # ======================================

    def restore_nickname(self, original_value):

        if SAFE_MODE:

            raise RuntimeError(
                "Safety Guard is enabled. "
                "Profile restoration is not permitted."
            )

        print(
            "\n--- RESTORE ORIGINAL PROFILE ---",
            flush=True
        )

        self.reload()

        if self.get_nickname() == original_value:

            return

        self.edit()

        self.fill_nickname(
            original_value
        )

        self.save()

        self.verify_persistence(
            original_value
        )

    # ======================================
    # BACK TO PREVIOUS PAGE
    # ======================================

    def back(self):

        self.click_visible(
            self.back_button
        )

    # ======================================
    # SCREENSHOT EVIDENCE
    # ======================================

    def capture(self, filename, full_page=False):

        SCREENSHOT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        self.page.screenshot(
            path=str(
                SCREENSHOT_DIR / filename
            ),
            full_page=full_page,
            mask=[
                self.page.locator(
                    '[name="citizenId"]'
                ),
                self.page.locator(
                    '[name="mobileNo"]'
                ),
                self.page.locator(
                    '[name="accountNo"]'
                ),
                self.page.locator(
                    '[name="email"]'
                )
            ]
        )