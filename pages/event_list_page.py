# ==========================================
# EXPOPASS STAFF PORTAL
# EVENT LIST & APPLY EVENT PAGE
# ==========================================

import os
import re
import time
from collections import Counter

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

    def visible_event_cards(self, card_selector=""):
        # Event List is not made of <article> elements on DEV.
        # Every card has one of these observed status controls.
        status = re.compile(r"^(Apply Now|Coming Soon|Closed)$")
        return self.page.get_by_role("button", name=status).or_(
            self.page.get_by_role("link", name=status)
        ).filter(visible=True)

    def wait_for_card_count(self, expected, card_selector="", timeout=15000):
        cards = self.visible_event_cards(card_selector)
        deadline = time.monotonic() + timeout / 1000
        stable_since = None
        started = time.monotonic()
        while time.monotonic() < deadline:
            count = cards.count()
            busy = self.page.locator('[aria-busy="true"]:visible').count() > 0
            if count == expected and not busy:
                if stable_since is None:
                    stable_since = time.monotonic()
                if time.monotonic() - stable_since >= 1.0 and time.monotonic() - started >= 3.0:
                    return count
            else:
                stable_since = None
            self.page.wait_for_timeout(200)
        raise AssertionError(f"Expected {expected} visible event cards, observed {cards.count()}")

    def event_card_snapshot(self, card_selector="", status_selector=""):
        # Identify each card from the closest ancestor containing
        # the observed Date / Venue / Position information.
        rows = self.visible_event_cards().evaluate_all("""
            controls => controls.map(control => {
                const norm = s => (s || '').replace(/\\s+/g, ' ').trim();
                const status = norm(control.innerText || control.getAttribute('aria-label'));
                let el = control.parentElement;
                while (el && el !== document.body) {
                    const text = norm(el.innerText);
                    if (/\\bDate\\s*:/i.test(text) &&
                        /\\bVenue\\s*:/i.test(text) &&
                        /\\bPosition\\s*:/i.test(text)) {
                        return [status, text];
                    }
                    el = el.parentElement;
                }
                return [status, ''];
            })
        """)
        assert all(status in ("Apply Now", "Coming Soon", "Closed")
                   and text for status, text in rows), (
            "Cannot identify Event Card from status control and Date/Venue/Position"
        )
        return [tuple(row) for row in rows]

    def wait_for_snapshot(self, expected=None, timeout=30000, fast_mismatch=False):
        # Keep exact card identity/status comparison, including duplicates.
        started = time.monotonic()
        deadline = started + timeout / 1000
        stable_since = None
        previous = None
        last = []
        target = Counter(expected) if expected is not None else None
        while time.monotonic() < deadline:
            busy = self.page.locator('[aria-busy="true"]:visible').count() > 0
            try:
                last = self.event_card_snapshot()
                actual = Counter(last)
            except AssertionError:
                actual = None
            now = time.monotonic()
            if actual is not None and not busy:
                if actual != previous or stable_since is None:
                    stable_since = now
                stable = now - stable_since
                matches = bool(last) if target is None else actual == target
                if matches and stable >= 1.0 and now - started >= 2.0:
                    return last
                # Only filters opt in. Never treat a mismatch as PASS.
                # Allow extra settling time before rejecting a nonempty list.
                if (fast_mismatch and target is not None and last
                        and not matches and stable >= 3.0
                        and now - started >= 8.0):
                    break
            else:
                stable_since = None
            previous = actual
            self.page.wait_for_timeout(200)
        raise AssertionError(
            f"Event list did not settle or match expected cards; "
            f"expected={len(expected) if expected is not None else 'nonempty'}, "
            f"actual={len(last)}; "
            f"expected statuses={dict(Counter(row[0] for row in (expected or [])))}; "
            f"observed statuses={dict(Counter(row[0] for row in last))}; "
            f"elapsed={time.monotonic() - started:.1f}s"
        )


    def verify_no_results(self, expected_message=""):
        self.wait_for_snapshot(expected=[])
        if expected_message:
            expect(self.page.get_by_text(
                expected_message, exact=True
            ).filter(visible=True)).to_be_visible(timeout=15000)
        self.verify_event_list()
        return "ระบบไม่แสดงรายการงานที่ตรงกับคำค้นหา (0 รายการ)"

    def search_nonexistent_event(self, keyword, expected_message=""):
        self.select_filter("All Events")
        self.clear_search()
        baseline = self.wait_for_snapshot()
        assert baseline, "Search requires a nonempty baseline"
        assert all(keyword.casefold() not in text.casefold()
                   for _, text in baseline), "Negative keyword exists in baseline"
        self.search(keyword)
        actual = self.verify_no_results(expected_message)
        expect(self.search_input).to_have_value(keyword)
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

    def verify_filtered_results(self, option, card_selector="", status_selector="", empty_message="", baseline=None):
        self.verify_filter_selection(option)
        assert baseline, "A nonempty All Events baseline is required"
        expected = baseline if option == "All Events" else [item for item in baseline if item[0] == option]
        print(f"[FILTER CHECK] {option}: expected {len(expected)} cards", flush=True)
        actual = self.wait_for_snapshot(expected=expected, fast_mismatch=True)
        if not actual and empty_message:
            self.verify_validation_message(empty_message)
        self.verify_filter_selection(option)
        print(f"[FILTER] {option}: {len(actual)} matching cards", flush=True)
        return len(actual)


    def reset_filter(self):

        self.select_filter("All Events")

        self.verify_filter_selection(
            "All Events"
        )

    # ======================================
    # EVT-005: OPEN EVENT DETAIL
    # ======================================

    def get_target_event_status(self, event_name):
        self.search_existing_event(event_name)
        title = self.event_title(event_name)
        expect(title).to_have_count(1)
        status = title.evaluate(r"""el => {
            const labels = ['Apply Now', 'Coming Soon', 'Closed'];
            for (let node = el.parentElement; node && node !== document.body; node = node.parentElement) {
                const text = node.innerText || '';
                if (!/Date\s*:/i.test(text) || !/Venue\s*:/i.test(text) || !/Position\s*:/i.test(text)) continue;
                const controls = [...node.querySelectorAll('button, a, [role=button]')]
                    .filter(x => x.getClientRects().length && labels.includes(x.innerText.trim()));
                if (controls.length === 1) return controls[0].innerText.trim();
                break;
            }
            return '';
        }""")
        assert status in self.FILTER_OPTIONS[1:], "Cannot determine target event status"
        return status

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

        assert values[0], "First desired position is required"
        selected = [value for value in values if value]
        assert len(set(selected)) == len(selected), (
            "Selected positions must be different"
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

    def clear_all_positions(self):
        # Clear optional choices before the required first choice.
        for field in reversed(self.position_fields()):
            self.focus_field(field)
            field.select_option(value="")
        self.verify_positions("", "", "")

    def position_form_visible(self):
        return all(field.is_visible() for field in self.position_fields())

    def verify_position_selection_ready(self, first, second="", third=""):
        # UI readiness only; the actual submission is verified by EVT-009.
        assert first, "First desired position is required"
        self.select_positions(first, second, third)
        self.verify_positions(first, second, third)
        for field in self.position_fields():
            assert field.evaluate("el => el.validity.valid"), (
                "Position selection is not valid according to native validation"
            )
        expect(self.submit_button).to_be_enabled(timeout=5000)

    def verify_empty_positions_rejected(self):
        self.verify_positions("", "", "")
        return self.verify_missing_first_rejected()

    def verify_missing_first_rejected(self):
        first = self.position_fields()[0]
        expect(first).to_have_value("")
        expect(self.submit_button).to_be_visible()
        assert self.position_form_visible(), "Position form is not visible"
        assert not self.questionnaire_radio.is_visible(), "Questionnaire already visible"
        assert not self.homepage_button.is_visible(), "Completion already visible"
        self.require_write_permission()
        if self.submit_button.is_disabled():
            return "ระบบปิดปุ่ม Submit เมื่อยังไม่ได้เลือกตำแหน่งอันดับที่ 1"
        configured = os.getenv("QA_EVENT_REQUIRED_MESSAGE", "").strip()
        pattern = re.compile(
            r"(?:กรุณา|โปรด|ต้อง|จำเป็น).{0,80}(?:เลือก|ระบุ).{0,80}ตำแหน่ง"
            r"|(?:กรุณา|โปรด)เลือกตำแหน่ง"
            r"|เลือกตำแหน่ง.{0,50}อย่างน้อย.{0,20}(?:1|หนึ่ง)"
            r"|(?:please|must|required).{0,80}(?:select|choose).{0,80}position"
            r"|select at least one position"
            r"|(?:ตำแหน่ง|อันดับ).{0,40}(?:อันดับที่\s*1|แรก|ที่\s*1).{0,30}(?:จำเป็น|ต้อง|กรุณา)"
            r"|(?:first|1st).{0,40}position.{0,30}(?:required|missing)",
            re.IGNORECASE
        )

        def messages():
            loc = (self.page.get_by_text(configured, exact=True)
                   if configured else self.page.get_by_text(pattern))
            return Counter(loc.filter(visible=True).all_inner_texts())

        before = messages()
        dialogs = []
        original_url = self.page.url

        def on_dialog(dialog):
            dialogs.append((dialog.type, dialog.message))
            # Do not approve a confirmation for invalid data.
            dialog.dismiss()

        first.evaluate("""el => {
            const handler = () => { el.__qaInvalidObserved = true; };
            el.__qaInvalidObserved = false;
            el.__qaInvalidHandler = handler;
            el.addEventListener("invalid", handler);
        }""")
        self.page.on("dialog", on_dialog)
        try:
            # One real validation attempt, DEV QA only. No mocked
            # success, no forced clicks, no additional confirmation.
            self.submit_button.click(timeout=5000)
            deadline = time.monotonic() + 8
            while time.monotonic() < deadline:
                if (not self.position_form_visible()
                        or self.page.url != original_url
                        or self.homepage_button.is_visible()
                        or self.questionnaire_radio.is_visible()):
                    raise AssertionError(
                        "Missing first position advanced the application flow; "
                        "final submission not attempted for safety"
                    )
                if first.evaluate("el => el.__qaInvalidObserved === true && el.validity.valueMissing"):
                    return "ระบบตรวจสอบว่าตำแหน่งอันดับที่ 1 ยังไม่ได้เลือก และไม่อนุญาตให้ดำเนินการต่อ"
                if dialogs:
                    kind, message = dialogs[-1]
                    if kind == "alert" and (
                        message.strip() == configured if configured
                        else pattern.search(message)
                    ):
                        return f"ระบบแจ้งเตือน: {message.strip()}"
                    raise AssertionError(
                        "Unexpected dialog after missing-first-position submit"
                    )
                new_messages = messages() - before
                if new_messages:
                    return "ระบบแจ้งเตือน: " + next(iter(new_messages)).strip()
                if self.submit_button.is_disabled():
                    # A temporarily disabled button during an API call
                    # is not evidence of rejection.
                    pass
                self.page.wait_for_timeout(200)
            raise AssertionError(
                "No new position validation message was observed after Submit; "
                "submission outcome is uncertain"
            )
        finally:
            self.page.remove_listener("dialog", on_dialog)
            try:
                if first.is_visible():
                    first.evaluate("""el => {
                        if (el.__qaInvalidHandler) {
                            el.removeEventListener("invalid", el.__qaInvalidHandler);
                        }
                        delete el.__qaInvalidHandler;
                        delete el.__qaInvalidObserved;
                    }""", timeout=1000)
            except Exception:
                pass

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

        expect(error).to_have_text(message)
        return error.inner_text().strip()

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