# ==========================================
# EXPOPASS STAFF PORTAL
# EVENT LIST & APPLY EVENT PAGE
# ==========================================

import os
import re

from playwright.sync_api import Page, expect

from config import SAFE_MODE, SCREENSHOT_DIR


class EventListPage:

    FILTER_OPTIONS = (
        "All Events",
        "Apply Now",
        "Coming Soon",
        "Closed"
    )

    CONSENT_TEXT = (
        "ฉันได้อ่านและยอมรับเงื่อนไขการเก็บรวบรวม "
        "ใช้ และเปิดเผยข้อมูลส่วนบุคคลข้างต้น*"
    )

    def __init__(self, page: Page, base_url):

        self.page = page
        self.base_url = base_url.rstrip("/")

        self.heading = page.get_by_text(
            "Event List",
            exact=True
        )

        self.search_input = page.get_by_placeholder(
            "Event search..."
        )

        self.event_filter = page.get_by_role(
            "combobox"
        ).filter(
            has=page.locator("option").filter(
                has_text=re.compile(r"^All Events$")
            )
        )

        self.apply_button = page.get_by_role(
            "button",
            name="Apply Now",
            exact=True
        )

        self.update_profile_button = page.get_by_role(
            "button",
            name="Update your Profile",
            exact=True
        )

        self.submit_button = page.get_by_role(
            "button",
            name="Submit",
            exact=True
        )

        self.homepage_button = page.get_by_role(
            "button",
            name="Homepage",
            exact=True
        )

        self.my_event_link = page.get_by_role(
            "link",
            name="My Event",
            exact=True
        )

        self.my_event_heading = page.get_by_role(
            "heading",
            name="My Event",
            exact=True
        )

        self.consent = page.get_by_role(
            "checkbox",
            name=self.CONSENT_TEXT,
            exact=True
        )

        self.questionnaire_radio = page.get_by_role(
            "radio",
            name="1",
            exact=True
        )

        self.close_button = page.get_by_role(
            "button",
            name="ปิดหน้าต่าง",
            exact=True
        )

        self.update_event_button = page.get_by_role(
            "button",
            name="Update Event",
            exact=True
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

    def require_write_permission(self):

        assert self.base_url == (
            "https://staffportal-dev.eventpass.biz"
        ), "Event submission is allowed on DEV only"

        if SAFE_MODE:

            raise RuntimeError(
                "Safety Guard is enabled"
            )

        if os.getenv("QA_ALLOW_EVENT_APPLY") != "1":

            raise RuntimeError(
                "Event submission is not authorized"
            )

    # ======================================
    # EVT-001: OPEN EVENT LIST
    # ======================================

    def open(self):

        print(
            "\n--- OPEN EVENT LIST ---",
            flush=True
        )

        self.page.goto(
            self.base_url,
            wait_until="domcontentloaded"
        )

        self.verify_event_list()

    def verify_event_list(self):

        expect(
            self.heading
        ).to_be_visible(
            timeout=20000
        )

        expect(
            self.search_input
        ).to_be_visible()

        expect(
            self.event_filter
        ).to_have_count(1)

        expect(
            self.event_filter
        ).to_be_visible()

    # ======================================
    # EVENT LOCATORS
    # ======================================

    def event_title(self, event_name):

        return self.page.get_by_text(
            event_name,
            exact=True
        ).filter(visible=True)

    def event_card(self, event_name):

        return self.page.get_by_role(
            "article"
        ).filter(
            has=self.page.get_by_text(
                event_name,
                exact=True
            )
        ).filter(visible=True)

    # ======================================
    # EVT-002: SEARCH EXISTING EVENT
    # ======================================

    def search(self, keyword):

        print(
            f"\n--- SEARCH EVENT: {keyword} ---",
            flush=True
        )

        self.focus_field(
            self.search_input
        )

        self.search_input.fill(
            str(keyword)
        )

        expect(
            self.search_input
        ).to_have_value(
            str(keyword)
        )

    def search_existing_event(self, event_name):

        self.select_filter("All Events")

        self.search(event_name)

        expect(
            self.event_title(event_name)
        ).to_be_visible(
            timeout=15000
        )

    def clear_search(self):

        self.search_input.clear()

        expect(
            self.search_input
        ).to_have_value("")

    # ======================================
    # EVT-003: SEARCH NONEXISTENT EVENT
    # ======================================

    def verify_no_results(self, expected_message):

        empty_message = self.page.get_by_text(
            expected_message,
            exact=True
        ).filter(visible=True)

        expect(
            empty_message
        ).to_be_visible(
            timeout=15000
        )

        return empty_message.inner_text()

    def search_nonexistent_event(
        self,
        keyword,
        expected_message
    ):

        self.select_filter("All Events")

        self.search(keyword)

        actual = self.verify_no_results(
            expected_message
        )

        expect(
            self.event_title(keyword)
        ).not_to_be_visible()

        return actual

    # ======================================
    # EVT-004: FILTER EVENT
    # ======================================

    def select_filter(self, option):

        if option not in self.FILTER_OPTIONS:

            raise ValueError(
                f"Unknown event filter: {option}"
            )

        print(
            f"\n--- EVENT FILTER: {option} ---",
            flush=True
        )

        self.focus_field(
            self.event_filter
        )

        self.event_filter.click()

        self.event_filter.select_option(
            label=option
        )

        expect(
            self.event_filter.locator(
                "option:checked"
            )
        ).to_have_text(option)

    def verify_filter_selection(self, option):

        expect(
            self.event_filter.locator(
                "option:checked"
            )
        ).to_have_text(option)

    def verify_filtered_results(
        self,
        option,
        card_selector,
        status_selector,
        empty_message
    ):

        self.verify_filter_selection(option)

        cards = self.page.locator(
            card_selector
        ).filter(visible=True)

        empty = self.page.get_by_text(
            empty_message,
            exact=True
        ).filter(visible=True)

        expect(
            cards.first.or_(empty.first).first
        ).to_be_visible(
            timeout=15000
        )

        if empty.is_visible():

            expect(cards).to_have_count(0)

            return 0

        if option != "All Events":

            for index in range(cards.count()):

                status = cards.nth(index).locator(
                    status_selector
                )

                expect(status).to_have_text(
                    option
                )

        return cards.count()

    def reset_filter(self):

        self.select_filter("All Events")

        self.verify_filter_selection(
            "All Events"
        )

    # ======================================
    # EVT-005: OPEN EVENT DETAIL
    # ======================================

    def open_event(self, event_name):

        self.search_existing_event(
            event_name
        )

        expect(
            self.apply_button
        ).to_have_count(
            1,
            timeout=15000
        )

        self.click_visible(
            self.apply_button
        )

        self.verify_event_detail(
            event_name
        )

    def verify_event_detail(self, event_name):

        expect(
            self.event_title(event_name)
        ).to_be_visible(
            timeout=15000
        )

        expect(
            self.update_profile_button
        ).to_be_visible(
            timeout=15000
        )

    # ======================================
    # PROFILE FROM EVENT
    # ======================================

    def open_profile_from_event(self):

        self.click_visible(
            self.update_profile_button
        )

        expect(
            self.page.get_by_role(
                "button",
                name="Edit Profile",
                exact=True
            )
        ).to_be_visible(
            timeout=15000
        )

    def back_from_profile(self):

        back = self.page.get_by_role(
            "button",
            name="Back",
            exact=True
        )

        self.click_visible(back)

        expect(
            self.position_fields()[0]
        ).to_be_visible(
            timeout=15000
        )

    # ======================================
    # EVT-006: DESIRED POSITIONS
    # ======================================

    def position_fields(self):

        position1 = self.page.get_by_label(
            "ตำแหน่งที่ต้องการสมัครอันดับที่ 1 "
            "/ 1st Desired Position"
        )

        position2 = self.page.get_by_label(
            "ตำแหน่งที่ต้องการสมัครอันดับที่ 2 "
            "/ 2nd Desired Position"
        )

        position3 = self.page.get_by_label(
            "ตำแหน่งที่ต้องการสมัครอันดับที่ 3 "
            "/ 3rd Desired Position"
        )

        return (
            position1,
            position2,
            position3
        )

    def get_positions(self):

        return tuple(
            field.input_value()
            for field in self.position_fields()
        )

    def get_available_positions(self, index):

        field = self.position_fields()[index]

        expect(field).to_be_visible()

        return field.locator(
            "option"
        ).evaluate_all("""
            options => options
                .filter(option =>
                    option.value &&
                    !option.disabled
                )
                .map(option => ({
                    value: option.value,
                    label: option.textContent.trim()
                }))
        """)

    def select_positions(
        self,
        first,
        second,
        third
    ):

        values = (
            str(first),
            str(second),
            str(third)
        )

        assert all(values), (
            "Position values must not be empty"
        )

        assert len(set(values)) == 3, (
            "Test positions must be different"
        )

        fields = self.position_fields()

        for field, value in zip(
            fields,
            values
        ):

            self.focus_field(field)

            field.select_option(
                value=value
            )

            expect(field).to_have_value(
                value
            )

        self.verify_positions(
            *values
        )

    def verify_positions(
        self,
        first,
        second,
        third
    ):

        for field, value in zip(
            self.position_fields(),
            (first, second, third)
        ):

            expect(field).to_have_value(
                str(value)
            )

    # ======================================
    # EVT-007: REQUIRED FIELD VALIDATION
    # ======================================

    def clear_first_position(self):

        first = self.position_fields()[0]

        self.focus_field(first)

        first.select_option(value="")

        expect(first).to_have_value("")

    def verify_required_position(self):

        first = self.position_fields()[0]

        expect(first).to_have_value("")

        assert first.evaluate(
            "el => el.validity.valueMissing"
        ), "Required position is not marked missing"

    def verify_submit_disabled(self):

        expect(
            self.submit_button
        ).to_be_disabled()

    def verify_validation_message(self, message):

        error = self.page.get_by_text(
            message,
            exact=True
        ).filter(visible=True)

        expect(error).to_be_visible(
            timeout=15000
        )

        return error.inner_text()

    # ======================================
    # EVT-008: PDPA CONSENT
    # ======================================

    def has_pdpa(self):

        return self.consent.is_visible()

    def accept_pdpa(self):

        self.focus_field(
            self.consent
        )

        if not self.consent.is_checked():

            self.consent.check()

        expect(
            self.consent
        ).to_be_checked()

    def verify_pdpa_accepted(self):

        expect(
            self.consent
        ).to_be_checked()

    # ======================================
    # EVT-008: QUESTIONNAIRE
    # ======================================

    def verify_questionnaire_visible(self):

        expect(
            self.questionnaire_radio
        ).to_be_visible(
            timeout=20000
        )

    def answer_questionnaire(self):

        self.verify_questionnaire_visible()

        self.focus_field(
            self.questionnaire_radio
        )

        self.questionnaire_radio.check()

        expect(
            self.questionnaire_radio
        ).to_be_checked()

    # ======================================
    # EVT-009: SUBMIT APPLICATION
    # ======================================

    def submit_application(self):

        self.require_write_permission()

        self.click_visible(
            self.submit_button
        )

    def wait_for_application_stage(self):

        expect(
            self.questionnaire_radio.or_(
                self.homepage_button
            ).first
        ).to_be_visible(
            timeout=20000
        )

        if self.questionnaire_radio.is_visible():

            return "QUESTIONNAIRE"

        if self.homepage_button.is_visible():

            return "COMPLETED"

        raise AssertionError(
            "Unknown application stage"
        )

    def submit_questionnaire(self):

        self.require_write_permission()

        expect(
            self.questionnaire_radio
        ).to_be_checked()

        self.click_visible(
            self.submit_button
        )

    def verify_application_success(self):

        expect(
            self.homepage_button
        ).to_be_visible(
            timeout=20000
        )

    def return_homepage(self):

        self.click_visible(
            self.homepage_button
        )

        self.verify_event_list()

    # ======================================
    # EVT-010: MY EVENT
    # ======================================

    def open_my_event(self):

        print(
            "\n--- OPEN MY EVENT ---",
            flush=True
        )

        self.open()

        self.click_visible(
            self.my_event_link
        )

        expect(self.page).to_have_url(
            re.compile(r"/my-event/?(?:\?.*)?$")
        )

        expect(
            self.my_event_heading
        ).to_be_visible(
            timeout=15000
        )

    def wait_for_my_event_content(self):

        cards = self.page.get_by_role(
            "article"
        ).filter(visible=True)

        empty = self.page.get_by_text(
            re.compile(
                r"^(?:No events(?: found)?|"
                r"No applications(?: found)?|"
                r"You have not applied for any events yet\.?|"
                r"ยังไม่มีรายการงานที่สมัคร|"
                r"ยังไม่มีงานที่สมัคร|"
                r"ไม่พบรายการงานที่สมัคร)$",
                re.I
            )
        ).filter(visible=True)

        expect(
            cards.first.or_(empty.first).first
        ).to_be_visible(
            timeout=20000
        )

    def has_application(self, event_name):

        self.wait_for_my_event_content()

        return (
            self.event_card(event_name).count() > 0
        )

    def verify_application_exists(
        self,
        event_name
    ):

        card = self.event_card(
            event_name
        )

        expect(card).to_have_count(
            1,
            timeout=15000
        )

        expect(card).to_be_visible()

        return card

    def verify_application_status(
        self,
        event_name,
        expected_status
    ):

        card = self.verify_application_exists(
            event_name
        )

        expect(
            card.get_by_text(
                expected_status,
                exact=True
            )
        ).to_be_visible()

    # ======================================
    # VIEW APPLICATION DETAILS
    # ======================================

    def open_application_details(
        self,
        event_name
    ):

        card = self.verify_application_exists(
            event_name
        )

        details = card.get_by_role(
            "button",
            name="ดูรายละเอียด",
            exact=True
        )

        self.click_visible(details)

        expect(
            self.close_button
        ).to_be_visible(
            timeout=15000
        )

    def close_application_details(self):

        self.click_visible(
            self.close_button
        )

        expect(
            self.close_button
        ).not_to_be_visible()

    # ======================================
    # EDIT APPLICATION
    # ======================================

    def open_edit_application(
        self,
        event_name
    ):

        card = self.verify_application_exists(
            event_name
        )

        edit = card.get_by_role(
            "link",
            name="แก้ไขใบสมัคร",
            exact=True
        )

        self.click_visible(edit)

        for field in self.position_fields():

            expect(field).to_be_visible(
                timeout=15000
            )

    def update_application(self):

        self.require_write_permission()

        self.click_visible(
            self.update_event_button
        )

        expect(
            self.my_event_link
        ).to_be_visible(
            timeout=20000
        )

    def verify_saved_positions(
        self,
        event_name,
        first,
        second,
        third
    ):

        self.open_my_event()

        self.open_edit_application(
            event_name
        )

        self.verify_positions(
            first,
            second,
            third
        )

    # ======================================
    # SCREENSHOT EVIDENCE
    # ======================================

    def capture(
        self,
        filename,
        full_page=False
    ):

        SCREENSHOT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        self.page.screenshot(
            path=str(
                SCREENSHOT_DIR / filename
            ),
            full_page=full_page
        )