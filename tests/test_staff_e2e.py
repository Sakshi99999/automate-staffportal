import os
import re
import time
from contextlib import contextmanager

import pytest

from playwright.sync_api import expect, TimeoutError as PlaywrightTimeoutError

from config import (
    SAFE_MODE,
    SCREENSHOT_DIR
)

from pages.account_flow import AccountFlow
from pages.profile_page import ProfilePage
from pages.event_list_page import EventListPage

from utils.step_tracker import record_case


pytestmark = [
    pytest.mark.regression
]


# ==========================================
# TEST DATA
# ==========================================

EVENT_NAME = os.getenv(
    "QA_EVENT_NAME",
    "test event"
)

POSITIONS = (
    os.getenv(
        "QA_EVENT_POSITION_1",
        "DqbjwnSorod"
    ),
    os.getenv(
        "QA_EVENT_POSITION_2",
        "I6RmyeR8Y6H"
    ),
    os.getenv(
        "QA_EVENT_POSITION_3",
        "2o22r3a4lVS"
    )
)


# ==========================================
# TERMINAL LOG
# ==========================================

def section(title):

    print(
        "\n" + "=" * 60,
        flush=True
    )

    print(title, flush=True)

    print(
        "=" * 60,
        flush=True
    )


def completed(message):

    print(
        f"[E2E COMPLETED] {message}",
        flush=True
    )


def skipped(message):

    print(
        f"[E2E SKIPPED] {message}",
        flush=True
    )


# ==========================================
# BROWSER STATUS MESSAGE
# ==========================================

def announce(page, message):

    print(
        f"[STEP] {message}",
        flush=True
    )

    if os.getenv("QA_VISUAL", "1") == "0":

        return

    try:

        page.evaluate(
            """
            message => {

                document.getElementById(
                    '__qa_step_banner__'
                )?.remove();

                const banner =
                    document.createElement('div');

                banner.id = '__qa_step_banner__';

                banner.setAttribute(
                    'aria-hidden',
                    'true'
                );

                banner.style.cssText = `
                    position: fixed;
                    top: 16px;
                    left: 50%;
                    transform: translateX(-50%);
                    max-width: 80vw;
                    padding: 16px 28px;
                    border-radius: 12px;
                    background: #172554;
                    color: white;
                    border: 2px solid #60a5fa;
                    font-family: Arial, sans-serif;
                    font-size: 17px;
                    font-weight: bold;
                    text-align: center;
                    box-shadow: 0 8px 30px #00000040;
                    pointer-events: none;
                    z-index: 2147483647;
                `;

                banner.textContent =
                    'QA AUTOMATION | ' + message;

                document.documentElement
                    .appendChild(banner);

                setTimeout(
                    () => banner.remove(),
                    3000
                );
            }
            """,
            message
        )

        page.wait_for_timeout(1000)

    except Exception:

        pass


# ==========================================
# SCREENSHOT EVIDENCE
# ==========================================

def capture(page, name):

    SCREENSHOT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    try:

        path = (
            SCREENSHOT_DIR /
            f"E2E-{name}.png"
        )

        page.screenshot(
            path=str(path),
            full_page=True,
            mask=[
                page.locator(
                    'input[type="tel"]'
                ),
                page.locator(
                    'input[maxlength="1"]'
                ),
                page.locator(
                    '[name="citizenId"]'
                ),
                page.locator(
                    '[name="accountNo"]'
                ),
                page.locator(
                    '[name="mobileNo"]'
                ),
                page.locator(
                    '[name="email"]'
                ),
                page.locator(
                    'input[type="email"]'
                )
            ]
        )

        print(
            f"[SCREENSHOT] {path.name}",
            flush=True
        )

    except Exception as error:

        print(
            "[SCREENSHOT WARNING] "
            f"{type(error).__name__}",
            flush=True
        )


# ==========================================
# OPEN USER MENU
# ==========================================

def open_menu(page, event, name):

    event.open()

    announce(
        page,
        "กำลังเปิดเมนูผู้ใช้งาน"
    )

    menu_button = page.get_by_role(
        "button",
        name="เปิดเมนูผู้ใช้",
        exact=True
    )

    expect(
        menu_button
    ).to_be_visible(
        timeout=15000
    )

    menu_button.click()

    menu_item = page.get_by_role(
        "menuitem",
        name=name,
        exact=True
    )

    expect(
        menu_item
    ).to_be_visible()

    announce(
        page,
        f"กำลังเลือกเมนู {name}"
    )

    menu_item.click()


# ==========================================
# PROFILE MANAGEMENT
# ==========================================


@contextmanager
def negative_checkpoint(page, case_id, description):
    try:
        yield
    except AssertionError:
        capture(page, f"{case_id}-failed")
        record_case(case_id, "FAIL", "ไม่พบผลการปฏิเสธตามที่คาดหวัง")
    else:
        capture(page, f"{case_id}-passed")
        record_case(case_id, "PASS", description)


def run_login_validation(page, account):
    account.open_login()
    for case_id, action, env_name in (
        ("LOG-002", account.login.verify_empty_mobile, "QA_LOGIN_EMPTY_MESSAGE"),
        ("LOG-003", account.login.verify_incomplete_mobile, "QA_LOGIN_INCOMPLETE_MESSAGE"),
        ("LOG-004", account.login.verify_invalid_mobile_format, "QA_LOGIN_INVALID_FORMAT_MESSAGE"),
    ):
        account.login.open(account.base_url)
        with negative_checkpoint(page, case_id, "ระบบปฏิเสธหมายเลขโทรศัพท์ที่ไม่ถูกต้อง"):
            action(os.getenv(env_name, "").strip())
        assert not account.login.user_menu.is_visible(), "Unexpected authenticated session"


def run_profile_flow(
    page,
    event,
    profile
):

    section("PROFILE MANAGEMENT")

    event.open()

    announce(
        page,
        "กำลังเข้าสู่เมนู My Profile"
    )

    profile.open()

    profile.verify_profile_page()

    capture(
        page,
        "01-my-profile"
    )

    record_case(
        "PRF-001",
        "PASS",
        "My Profile opened successfully"
    )

    original_nickname = (
        profile.get_nickname()
    )

    new_nickname = (
        "โมจิ"
        if original_nickname != "โมจิ"
        else "มาการอง"
    )

    # ======================================
    # EDIT PROFILE
    # ======================================

    announce(
        page,
        "กำลังเข้าสู่ Edit Profile"
    )

    profile.edit()

    profile.verify_edit_mode()

    capture(
        page,
        "02-edit-profile"
    )

    record_case(
        "PRF-002",
        "PASS",
        "Profile edit mode is available"
    )

    # ======================================
    # CHANGE NICKNAME
    # ======================================

    try:
        profile.clear_nickname()
        actual = profile.verify_required_nickname()
        capture(page, "PRF-004-passed")
        record_case("PRF-004", "PASS", actual)
    except (AssertionError, PlaywrightTimeoutError) as error:
        capture(page, "PRF-004-failed")
        record_case("PRF-004", "FAIL", str(error)[:240])

    announce(
        page,
        f"กำลังเปลี่ยนชื่อเล่นเป็น {new_nickname}"
    )

    started = time.perf_counter()

    profile.fill_nickname(
        new_nickname
    )

    profile.verify_nickname(
        new_nickname
    )

    elapsed = (
        time.perf_counter() - started
    )

    print(
        f"[PROFILE] Nickname: {new_nickname}",
        flush=True
    )

    print(
        f"[PROFILE] Duration: {elapsed:.2f} sec",
        flush=True
    )

    capture(
        page,
        "03-profile-edited"
    )

    record_case(
        "PRF-003",
        "PASS",
        "Nickname matches test data"
    )

    # ======================================
    # SAVE CHANGES
    # ======================================

    announce(
        page,
        "กำลังบันทึกข้อมูล Save Changes"
    )

    profile.save()

    profile.verify_save_success()

    profile.verify_nickname(
        new_nickname
    )

    capture(
        page,
        "04-profile-saved"
    )

    record_case(
        "PRF-005",
        "PASS",
        "Updated profile saved successfully"
    )

    # ======================================
    # VERIFY AFTER RELOAD
    # ======================================

    announce(
        page,
        "ตรวจสอบชื่อเล่นหลัง Refresh"
    )

    profile.verify_persistence(
        new_nickname
    )

    profile.verify_nickname(
        new_nickname
    )

    announce(
        page,
        f"บันทึกชื่อเล่น {new_nickname} สำเร็จ"
    )

    capture(
        page,
        "05-profile-save-verified"
    )

    record_case(
        "PRF-006",
        "PASS",
        "Updated nickname persists after reload"
    )

    completed(
        "Profile updated successfully"
    )

    # Keep the new nickname.
    # Do not restore the old nickname.


# ==========================================
# EVENT LIST AND FILTER
# ==========================================

def run_event_list_flow(page, event):
    section("EVENT LIST")
    event.open()
    event.verify_event_list()
    announce(page, "กำลังตรวจสอบหน้า Event List")
    capture(page, "06-event-list")
    record_case("EVT-001", "PASS", "Event List opened successfully")

    section("EVENT FILTER")
    card_selector = os.getenv("QA_EVENT_CARD_SELECTOR", "").strip()
    status_selector = os.getenv("QA_EVENT_STATUS_SELECTOR", "").strip()
    empty_message = os.getenv("QA_EVENT_EMPTY_MESSAGE", "").strip()
    try:
        event.clear_search()
        event.select_filter("All Events")
        baseline = event.wait_for_snapshot()
        assert baseline, "No All Events baseline"
        for index, option in enumerate(event.FILTER_OPTIONS, start=1):
            announce(page, f"กำลังเลือก Filter: {option}")
            event.select_filter(option)
            count = event.verify_filtered_results(option, card_selector, status_selector, empty_message, baseline)
            capture(page, f"07-filter-{index:02d}-{option.lower().replace(' ', '-')}")
            completed(f"Filter {option}: {count} matching event(s)")
        record_case("EVT-004", "PASS", "All four filters display only matching observed statuses; nonempty baseline categories remain nonempty")
    except (AssertionError, PlaywrightTimeoutError) as error:
        capture(page, "EVT-004-failed")
        record_case("EVT-004", "FAIL", f"ไม่สามารถยืนยันรายการตามตัวกรอง ({type(error).__name__}): {str(error)[:200]}")
    finally:
        event.reset_filter()
        capture(page, "08-filter-reset")


# ==========================================
# SEARCH EVENT
# ==========================================

def run_search_flow(page, event, event_name):
    section("SEARCH EVENT")
    event.open()
    announce(page, f"กำลังค้นหา Event: {event_name}")
    event.search_existing_event(event_name)
    expect(event.event_title(event_name)).to_be_visible()
    capture(page, "09-search-event")
    record_case("EVT-002", "PASS", f"Search result contains {event_name}")
    event.clear_search()
    try:
        event.search_nonexistent_event("qa-no-event-8f36a91", os.getenv("QA_EVENT_EMPTY_MESSAGE", "").strip())
        capture(page, "EVT-003-passed")
        # Restore the known search to confirm the list is still functional.
        event.clear_search()
        event.search_existing_event(event_name)
        record_case("EVT-003", "PASS", "ไม่พบ Event Card สำหรับคำค้นที่ไม่มีอยู่ และค้นหา Event ที่มีอยู่ได้อีกครั้ง")
    except (AssertionError, PlaywrightTimeoutError) as error:
        capture(page, "EVT-003-failed")
        record_case("EVT-003", "FAIL", f"ไม่สามารถยืนยันผลการค้นหาที่ไม่มีรายการ ({type(error).__name__}): {str(error)[:200]}")
    finally:
        event.clear_search()


# ==========================================
# OPEN EVENT APPLICATION FORM
# ==========================================

def open_application_form(
    page,
    event,
    event_name
):

    event.open()

    announce(
        page,
        f"กำลังเปิด Event: {event_name}"
    )

    event.open_event(
        event_name
    )

    capture(
        page,
        "10-event-detail"
    )

    record_case(
        "EVT-005",
        "PASS",
        "Target event detail opened"
    )

    first_position = (
        event.position_fields()[0]
    )

    if not first_position.is_visible():

        announce(
            page,
            "กำลังเปิด Update your Profile"
        )

        event.open_profile_from_event()

        announce(
            page,
            "กลับสู่หน้าสมัคร Event"
        )

        event.back_from_profile()

    expect(
        first_position
    ).to_be_visible(
        timeout=15000
    )


# ==========================================
# APPLY EVENT
# ==========================================

def run_new_application(
    page,
    event,
    event_name,
    positions
):

    section("NEW EVENT APPLICATION")

    open_application_form(
        page,
        event,
        event_name
    )

    # ======================================
    # SELECT DESIRED POSITIONS
    # ======================================

    announce(
        page,
        "กำลังเลือกตำแหน่งงานทั้ง 3 ลำดับ"
    )

    event.select_positions(
        *positions
    )

    event.verify_positions(
        *positions
    )

    capture(
        page,
        "11-desired-positions"
    )

    record_case(
        "EVT-006",
        "PASS",
        "All three desired positions selected"
    )

    # ======================================
    # REQUIRED POSITION
    # ======================================

    # PDPA
    # ======================================

    pdpa_completed = False

    questionnaire_completed = False

    if event.has_pdpa():

        announce(
            page,
            "กำลังยอมรับเงื่อนไข PDPA"
        )

        event.accept_pdpa()

        event.verify_pdpa_accepted()

        pdpa_completed = True

        capture(
            page,
            "12-pdpa-consent"
        )

        completed(
            "PDPA consent accepted"
        )

    else:

        skipped(
            "PDPA is not displayed for this event"
        )

    # ======================================
    # SUBMIT APPLICATION
    # ======================================

    # Position rules: rank 1 is mandatory; ranks 2 and 3 are optional.
    # Positive checks are UI-only. EVT-009 is the single real submission.
    def positive_position_case(case_id, values):
        try:
            event.verify_position_selection_ready(*values)
            capture(page, f"{case_id}-passed")
            record_case(
                case_id, "PASS",
                "ตำแหน่งที่เลือกตรงตามข้อมูล ฟอร์มผ่าน native validation "
                "และปุ่ม Submit พร้อมใช้งาน (ยังไม่ได้ส่งใบสมัคร)"
            )
        except (AssertionError, PlaywrightTimeoutError) as error:
            capture(page, f"{case_id}-failed")
            record_case(case_id, "FAIL", f"ไม่ผ่านการตรวจสอบความพร้อมของฟอร์ม: {str(error)[:200]}")

    positive_position_case("EVT-012", (positions[0], "", ""))
    positive_position_case("EVT-013", (positions[0], positions[1], ""))

    # Verify the full positive configuration before testing missing fields.
    event.verify_position_selection_ready(*positions)

    def recover_after_negative_attempt():
        # The invalid attempt is already FAIL. Do not finish its questionnaire.
        # Only consider a new attempt when the intermediate questionnaire is
        # visible, the success screen is absent, My Event shows no application,
        # and reopening Apply Now yields a fresh empty form.
        nonlocal pdpa_completed

        if (event.homepage_button.is_visible()
                or not event.questionnaire_radio.is_visible()):
            return False

        try:
            event.open_my_event()
            if event.has_application(event_name):
                return False

            open_application_form(page, event, event_name)
            event.verify_positions("", "", "")

            if event.has_pdpa():
                event.accept_pdpa()
                event.verify_pdpa_accepted()
                pdpa_completed = True

            capture(page, "negative-position-recovered")
            print(
                "[RECOVERY] Unfinished questionnaire abandoned; "
                "no target application observed in My Event; "
                "fresh empty application form verified.",
                flush=True
            )
            return True

        except (AssertionError, PlaywrightTimeoutError) as error:
            print(
                f"[RECOVERY WARNING] {type(error).__name__}: "
                f"{str(error)[:200]}",
                flush=True
            )
            return False

    def negative_position_case(case_id, prepare, verify):
        original_url = page.url
        try:
            prepare()
            actual = verify()
            if (not event.position_form_visible()
                    or event.homepage_button.is_visible()
                    or event.questionnaire_radio.is_visible()
                    or page.url != original_url):
                raise AssertionError(
                    "Unexpected navigation during negative position test"
                )
        except (AssertionError, PlaywrightTimeoutError) as error:
            capture(page, f"{case_id}-failed")
            record_case(
                case_id, "FAIL",
                f"ไม่สามารถยืนยันการปฏิเสธ: {str(error)[:240]}"
            )
            # Never convert a failed validation to PASS after recovering.
            if recover_after_negative_attempt():
                return True

            print(
                "[SAFETY GUARD] Application outcome uncertain. "
                "No further application submission in this run.",
                flush=True
            )
            return False

        capture(page, f"{case_id}-passed")
        record_case(case_id, "PASS", actual)
        return True

    def prepare_missing_first():
        event.select_positions(positions[0], positions[1], "")
        event.clear_first_position()
        event.verify_positions("", positions[1], "")

    # Test empty positions first so a missing-first failure does not
    # prevent this independent negative case from being attempted.
    event.select_positions(*positions)
    if not negative_position_case(
        "EVT-011", event.clear_all_positions,
        event.verify_empty_positions_rejected
    ):
        return "BLOCKED_UNCERTAIN_APPLICATION"

    if not negative_position_case(
        "EVT-007", prepare_missing_first,
        event.verify_missing_first_rejected
    ):
        return "BLOCKED_UNCERTAIN_APPLICATION"

    # Restore the known valid data and submit once.
    event.verify_position_selection_ready(*positions)

    announce(
        page,
        "กำลังส่งใบสมัคร Submit"
    )

    event.submit_application()

    stage = (
        event.wait_for_application_stage()
    )

    # ======================================
    # QUESTIONNAIRE
    # ======================================

    if stage == "QUESTIONNAIRE":

        announce(
            page,
            "กำลังตอบแบบสอบถาม Questionnaire"
        )

        event.answer_questionnaire()

        expect(
            event.questionnaire_radio
        ).to_be_checked()

        capture(
            page,
            "13-questionnaire"
        )

        announce(
            page,
            "กำลังส่งคำตอบแบบสอบถาม"
        )

        event.submit_questionnaire()

        questionnaire_completed = True

    else:

        skipped(
            "Questionnaire is not displayed"
        )

    # ======================================
    # VERIFY APPLICATION SUCCESS
    # ======================================

    event.verify_application_success()

    capture(
        page,
        "14-application-success"
    )

    event.return_homepage()

    event.open_my_event()

    event.verify_application_exists(
        event_name
    )

    if pdpa_completed or questionnaire_completed:

        record_case(
            "EVT-008",
            "PASS",
            "ขั้นตอนที่ Event กำหนดสำเร็จ: " + ", ".join(
                name for name, done in (("PDPA", pdpa_completed), ("Questionnaire", questionnaire_completed)) if done
            )
        )

    else:

        record_case(
            "EVT-008",
            "SKIP",
            "Event นี้ไม่มีทั้ง PDPA และ Questionnaire"
        )

    announce(
        page,
        "สมัคร Event สำเร็จ"
    )

    record_case(
        "EVT-009",
        "PASS",
        "New application appears in My Event"
    )

    return "COMPLETED"


# ==========================================
# MY EVENT
# ==========================================

def run_my_event_flow(
    page,
    event,
    event_name
):

    section("MY EVENT")

    announce(
        page,
        "กำลังเปิดเมนู My Event"
    )

    event.open_my_event()

    if not event.has_application(
        event_name
    ):

        skipped(
            "Target application does not exist"
        )

        return False

    event.verify_application_exists(
        event_name
    )

    capture(
        page,
        "15-my-event"
    )

    completed(
        "Target application is visible"
    )

    expected_status = os.getenv(
        "QA_EVENT_APPLICATION_STATUS",
        ""
    ).strip()

    if expected_status:

        event.verify_application_status(
            event_name,
            expected_status
        )

        completed(
            "Application status verified"
        )

    else:

        skipped(
            "Expected application status "
            "is not configured"
        )

    announce(
        page,
        "กำลังเปิดดูรายละเอียดใบสมัคร"
    )

    event.open_application_details(
        event_name
    )

    capture(
        page,
        "16-application-detail"
    )

    announce(
        page,
        "กำลังปิดรายละเอียดใบสมัคร"
    )

    event.close_application_details()

    completed(
        "Application details opened and closed"
    )

    return True


# ==========================================
# UPDATE EVENT - ONE TIME ONLY
# ==========================================

def run_update_event_flow(
    page,
    event,
    event_name
):

    section("UPDATE EVENT")

    event.open_my_event()

    announce(
        page,
        "กำลังเปิดเมนูแก้ไขใบสมัคร"
    )

    event.open_edit_application(
        event_name
    )

    original_positions = (
        event.get_positions()
    )

    if (
        not all(original_positions)
        or len(set(original_positions)) != 3
    ):

        skipped(
            "Three distinct saved positions "
            "are required"
        )

        return False

    # Swap position 1 and position 2.
    # Keep position 3 unchanged.

    new_positions = (
        original_positions[1],
        original_positions[0],
        original_positions[2]
    )

    announce(
        page,
        "กำลังเปลี่ยนตำแหน่งงานลำดับ 1 และ 2"
    )

    event.select_positions(
        *new_positions
    )

    event.verify_positions(
        *new_positions
    )

    capture(
        page,
        "17-update-event"
    )

    announce(
        page,
        "กำลังบันทึก Update Event"
    )

    started = time.perf_counter()

    # Submit only once.

    event.update_application()

    # Reopen only to verify saved data.
    # Do not submit again.

    event.verify_saved_positions(
        event_name,
        *new_positions
    )

    elapsed = (
        time.perf_counter() - started
    )

    announce(
        page,
        "แก้ไขใบสมัครสำเร็จ"
    )

    capture(
        page,
        "18-update-verified"
    )

    completed(
        "Updated positions saved and verified "
        f"({elapsed:.2f} sec)"
    )

    event.open_my_event()

    event.verify_application_exists(
        event_name
    )

    expected_status = os.getenv(
        "QA_EVENT_APPLICATION_STATUS",
        ""
    ).strip()

    if expected_status:

        event.verify_application_status(
            event_name,
            expected_status
        )

        record_case(
            "EVT-010",
            "PASS",
            "Event, saved positions and "
            "application status verified"
        )

    else:

        record_case(
            "EVT-010",
            "PASS",
            "Event and updated saved positions verified after reopening; "
            "application status not asserted (not configured)"
        )

    # Keep the updated positions.
    # Do not restore the original positions.

    return True


# ==========================================
# MY QR
# ==========================================

def run_my_qr_flow(page, event):

    section("MY QR")

    open_menu(
        page,
        event,
        "My QR"
    )

    download_button = page.get_by_role(
        "button",
        name="Download QR",
        exact=True
    )

    expect(
        download_button
    ).to_be_visible(
        timeout=15000
    )

    completed(
        "My QR opened"
    )

    # ======================================
    # DOWNLOAD QR
    # ======================================

    announce(
        page,
        "กำลังดาวน์โหลด QR Code"
    )

    started = time.perf_counter()

    with page.expect_download(
        timeout=20000
    ) as download_info:

        download_button.click()

    download = download_info.value

    assert download.failure() is None

    downloaded_path = download.path()

    assert downloaded_path.is_file()

    assert downloaded_path.stat().st_size > 0

    elapsed = (
        time.perf_counter() - started
    )

    completed(
        f"QR downloaded ({elapsed:.2f} sec)"
    )

    # Do not copy QR credentials into reports.

    download.delete()


# ==========================================
# WORK HISTORY
# ==========================================

def run_work_history_flow(page, event):

    section("WORK HISTORY")

    open_menu(
        page,
        event,
        "Work History"
    )

    expect(
        page.get_by_text(
            "Work History",
            exact=True
        ).filter(visible=True)
    ).to_be_visible(
        timeout=15000
    )

    announce(
        page,
        "ตรวจสอบหน้า Work History"
    )

    capture(
        page,
        "19-work-history"
    )

    completed(
        "Work History opened"
    )


# ==========================================
# LOGOUT
# ==========================================

def run_logout_flow(
    page,
    base_url,
    event,
    account
):

    section("LOGOUT")

    event.open()

    announce(
        page,
        "กำลังออกจากระบบ Logout"
    )

    account.logout_account()

    account.login.verify_logout_success()

    capture(
        page,
        "20-logout"
    )

    # ======================================
    # ACCESS CONTROL
    # ======================================

    section("ACCESS CONTROL")

    announce(
        page,
        "ตรวจสอบสิทธิ์เข้าถึง My Event หลัง Logout"
    )

    page.goto(
        f"{base_url.rstrip('/')}/my-event",
        wait_until="domcontentloaded"
    )

    expect(page).to_have_url(
        re.compile(
            rf"^{re.escape(base_url.rstrip('/'))}"
            r"/login(?:[/?#]|$)"
        ),
        timeout=15000
    )

    account.login.verify_login_page()

    expect(
        account.login.user_menu
    ).not_to_be_visible()

    capture(
        page,
        "21-access-control"
    )

    record_case(
        "LOG-011",
        "PASS",
        "Protected page redirects "
        "unauthenticated user to Login"
    )

    record_case(
        "LOG-012",
        "PASS",
        "Logout completed and session "
        "access is rejected"
    )


# ==========================================
# MAIN END-TO-END TEST
# ==========================================

def test_staff_complete_flow(
    page,
    base_url,
    monkeypatch
):

    assert base_url.rstrip("/") == (
        "https://staffportal-dev.eventpass.biz"
    ), "DEV environment only"

    if SAFE_MODE:

        pytest.skip(
            "Safety Guard is enabled"
        )

    # Compatibility with existing Page Objects.
    # DEV QA account only.

    monkeypatch.setenv(
        "QA_ALLOW_OTP",
        "1"
    )

    monkeypatch.setenv(
        "QA_ALLOW_REGISTER",
        "1"
    )

    monkeypatch.setenv(
        "QA_ALLOW_EVENT_APPLY",
        "1"
    )

    account = AccountFlow(
        page,
        base_url
    )

    profile = ProfilePage(page)

    event = EventListPage(
        page,
        base_url
    )

    account_status = "NOT EXECUTED"

    new_application = "NOT EXECUTED"

    started = time.perf_counter()

    try:

        section(
            "START STAFF END-TO-END TEST"
        )

        # ==================================
        # CHECK ACCOUNT / REGISTER / LOGIN
        # ==================================

        # Registration account: one registration and one application.
        account.set_account("register")
        run_login_validation(page, account)
        account_status = account.ensure_account(
            allow_registration=True,
            track_otp=True
        )
        account.verify_authenticated()

        event.open_my_event()
        if event.has_application(EVENT_NAME):
            record_case("EVT-009", "SKIP", "บัญชีสำหรับสมัครใหม่มีใบสมัครอยู่แล้ว")
        else:
            new_application = run_new_application(page, event, EVENT_NAME, POSITIONS)

        # Do not edit an application created by a failed/uncertain negative test.
        if new_application == "BLOCKED_UNCERTAIN_APPLICATION":
            print(
                "[SAFETY GUARD] Application writes stopped. "
                "Continue with independent profile, search and logout tests.",
                flush=True
            )
            # Navigate away without answering or submitting a questionnaire.
            event.open()
        else:
            # Update the application on the account which actually owns it.
            try:
                if run_my_event_flow(page, event, EVENT_NAME):
                    updated = run_update_event_flow(page, event, EVENT_NAME)
                    if not updated:
                        record_case("EVT-010", "SKIP", "ใบสมัครไม่มีตำแหน่งครบ 3 ลำดับที่แตกต่างกัน")
                else:
                    record_case("EVT-010", "SKIP", "บัญชี QA ไม่มีใบสมัครสำหรับแก้ไข")
            except (AssertionError, PlaywrightTimeoutError) as error:
                capture(page, "EVT-010-failed")
                record_case("EVT-010", "FAIL", f"ไม่สามารถยืนยันการแก้ไขใบสมัคร ({type(error).__name__}): {str(error)[:200]}")

        account.logout_account()

        # Existing account: profile and read-only event management.
        account.set_account("existing")
        account.ensure_account(allow_registration=False, track_otp=False)
        account.verify_authenticated()

        run_profile_flow(page, event, profile)
        run_event_list_flow(page, event)
        run_search_flow(page, event, EVENT_NAME)

        # ==================================
        # MY QR
        # ==================================

        run_my_qr_flow(
            page,
            event
        )

        # ==================================
        # WORK HISTORY
        # ==================================

        run_work_history_flow(
            page,
            event
        )

        # ==================================
        # LOGOUT
        # ==================================

        run_logout_flow(
            page,
            base_url,
            event,
            account
        )

        # ==================================
        # FINAL SUMMARY
        # ==================================

        elapsed = (
            time.perf_counter() - started
        )

        section(
            "STAFF END-TO-END FLOW COMPLETED"
        )

        print(
            f"Account status: {account_status}",
            flush=True
        )

        print(
            f"New application: {new_application}",
            flush=True
        )

        print(
            f"Total duration: {elapsed:.2f} sec",
            flush=True
        )

        announce(
            page,
            "เสร็จสิ้นการทดสอบ Staff Portal"
        )

        capture(
            page,
            "22-final-result"
        )

        if new_application == "BLOCKED_UNCERTAIN_APPLICATION":
            # Independent modules have finished, but the full E2E
            # application flow did not complete safely.
            raise AssertionError(
                "Application flow stopped safely; independent checks completed"
            )

    except pytest.skip.Exception:

        if not page.is_closed():

            capture(
                page,
                "SKIPPED"
            )

        raise

    except Exception as error:

        section(
            "STAFF END-TO-END FLOW FAILED"
        )

        print(
            f"Error: {type(error).__name__}",
            flush=True
        )

        if not page.is_closed():

            announce(
                page,
                "พบข้อผิดพลาดระหว่างการทดสอบ"
            )

            capture(
                page,
                "FAILED"
            )

        raise