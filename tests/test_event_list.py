# ==========================================
# EXPOPASS STAFF PORTAL
# EVENT LIST & APPLY EVENT AUTOMATION
# ==========================================

import os

from uuid import uuid4
from contextlib import contextmanager

import pytest

from playwright.sync_api import expect

from config import BASE_URL, SAFE_MODE

from pages.account_flow import AccountFlow
from pages.event_list_page import EventListPage

from utils.step_tracker import record_case


pytestmark = [
    pytest.mark.event,
    pytest.mark.regression
]


# ==========================================
# EVENT TEST DATA
# ==========================================

def required_env(name):

    value = os.getenv(name, "").strip()

    if not value:
        pytest.skip(f"{name} is not configured")

    return value


def get_event_name():

    return os.getenv(
        "QA_EVENT_NAME",
        "test event"
    ).strip() or "test event"


def get_test_positions():

    return (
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
# SCREENSHOT EVIDENCE
# ==========================================

def capture(event, case_id, status):

    try:

        event.capture(
            f"{case_id}-{status}.png"
        )

    except Exception as error:

        print(
            "[SCREENSHOT WARNING] "
            f"{type(error).__name__}",
            flush=True
        )


# ==========================================
# TEST CASE RESULT
# ==========================================

@contextmanager
def case_result(event, case_id):

    result = {}

    print(
        f"\n===== {case_id} =====",
        flush=True
    )

    try:

        yield result

        assert result.get("actual"), (
            "Actual Result is missing"
        )

    except pytest.skip.Exception as error:

        capture(
            event,
            case_id,
            "SKIP"
        )

        record_case(
            case_id,
            "SKIP",
            str(error)
        )

        raise

    except Exception as error:

        capture(
            event,
            case_id,
            "FAIL"
        )

        record_case(
            case_id,
            "FAIL",
            f"{type(error).__name__}: "
            "Event assertion failed"
        )

        raise

    else:

        capture(
            event,
            case_id,
            "PASS"
        )

        record_case(
            case_id,
            "PASS",
            result["actual"]
        )


# ==========================================
# SAFETY GUARD
# ==========================================

def require_qa_account():

    assert BASE_URL.rstrip("/") == (
        "https://staffportal-dev.eventpass.biz"
    ), "DEV environment only"

    if SAFE_MODE:

        pytest.skip(
            "Safety Guard is enabled"
        )


# ==========================================
# LOGIN USING ACCOUNT FLOW
# ==========================================

def login_qa_account(page, base_url):

    require_qa_account()

    account = AccountFlow(
        page,
        base_url
    )

    account_status = (
        account.ensure_account(
            allow_registration=False
        )
    )

    assert (
        account_status == "EXISTING_ACCOUNT"
    )

    account.verify_authenticated()

    return account


# ==========================================
# OPEN EVENT APPLICATION FORM
# ==========================================

def open_application_form(event, event_name):

    event.open()

    event.open_event(event_name)

    event.verify_event_detail(event_name)

    first_position = (
        event.position_fields()[0]
    )

    # Follow original E2E navigation
    # if position fields are not displayed.

    if not first_position.is_visible():

        event.open_profile_from_event()

        event.back_from_profile()

    expect(
        first_position
    ).to_be_visible(
        timeout=15000
    )


# ==========================================
# EVT-001: OPEN EVENT LIST
# ==========================================

@pytest.mark.tc("EVT-001")
def test_open_event_list(page, base_url):

    event = EventListPage(
        page,
        base_url
    )

    with case_result(
        event,
        "EVT-001"
    ) as result:

        event.open()

        event.verify_event_list()

        result["actual"] = (
            "Event List, search input "
            "and event filter are visible"
        )


# ==========================================
# EVT-002: SEARCH EXISTING EVENT
# ==========================================

@pytest.mark.tc("EVT-002")
def test_search_existing_event(
    page,
    base_url
):

    event = EventListPage(
        page,
        base_url
    )

    with case_result(
        event,
        "EVT-002"
    ) as result:

        event_name = get_event_name()

        event.open()

        event.search_existing_event(
            event_name
        )

        expect(
            event.event_title(event_name)
        ).to_be_visible()

        result["actual"] = (
            "Search results contain "
            f"the expected event: {event_name}"
        )


# ==========================================
# EVT-003: SEARCH NONEXISTENT EVENT
# ==========================================

@pytest.mark.tc("EVT-003")
def test_search_nonexistent_event(
    page,
    base_url
):

    event = EventListPage(
        page,
        base_url
    )

    with case_result(
        event,
        "EVT-003"
    ) as result:

        empty_message = required_env(
            "QA_EVENT_EMPTY_MESSAGE"
        )

        keyword = (
            f"QA-NOT-FOUND-{uuid4().hex[:12]}"
        )

        event.open()

        actual = (
            event.search_nonexistent_event(
                keyword,
                empty_message
            )
        )

        result["actual"] = (
            "No matching event was found; "
            f"message: {actual}"
        )


# ==========================================
# EVT-004: EVENT FILTER
# ==========================================

@pytest.mark.tc("EVT-004")
def test_event_filters(page, base_url):

    event = EventListPage(
        page,
        base_url
    )

    with case_result(
        event,
        "EVT-004"
    ) as result:

        card_selector = required_env(
            "QA_EVENT_CARD_SELECTOR"
        )

        status_selector = required_env(
            "QA_EVENT_STATUS_SELECTOR"
        )

        empty_message = required_env(
            "QA_EVENT_EMPTY_MESSAGE"
        )

        event.open()

        event.clear_search()

        results = []

        for index, option in enumerate(
            event.FILTER_OPTIONS,
            start=1
        ):

            event.select_filter(option)

            event.verify_filter_selection(
                option
            )

            count = (
                event.verify_filtered_results(
                    option,
                    card_selector,
                    status_selector,
                    empty_message
                )
            )

            filename = (
                option.lower().replace(" ", "-")
            )

            capture(
                event,
                f"EVT-004-{index:02d}-{filename}",
                "CHECK"
            )

            results.append(
                f"{option}: {count} event(s)"
            )

        event.reset_filter()

        event.verify_filtered_results(
            "All Events",
            card_selector,
            status_selector,
            empty_message
        )

        result["actual"] = (
            "All four filters verified; "
            + "; ".join(results)
            + "; reset to All Events"
        )


# ==========================================
# EVT-005 / EVT-006 / EVT-007
# EVENT DETAIL AND DESIRED POSITIONS
# ==========================================

def test_event_detail_and_positions(
    page,
    base_url
):

    event = EventListPage(
        page,
        base_url
    )

    case_ids = [
        "EVT-005",
        "EVT-006",
        "EVT-007"
    ]

    try:

        event_name = get_event_name()

        positions = get_test_positions()

        account = login_qa_account(
            page,
            base_url
        )

        event.open_my_event()

        if event.has_application(event_name):

            pytest.skip(
                "Target event has already been "
                "applied for; an unapplied "
                "event is required"
            )

    except pytest.skip.Exception as error:

        for case_id in case_ids:

            record_case(
                case_id,
                "SKIP",
                str(error)
            )

        raise

    # ======================================
    # EVT-005: EVENT DETAIL
    # ======================================

    with case_result(
        event,
        "EVT-005"
    ) as result:

        open_application_form(
            event,
            event_name
        )

        result["actual"] = (
            f"Event detail opened: {event_name}; "
            "application form is visible"
        )

    # ======================================
    # EVT-006: SELECT POSITIONS
    # ======================================

    with case_result(
        event,
        "EVT-006"
    ) as result:

        event.select_positions(
            *positions
        )

        event.verify_positions(
            *positions
        )

        result["actual"] = (
            "First, second and third "
            "desired positions match test data"
        )

    # ======================================
    # EVT-007: REQUIRED POSITION
    # ======================================

    with case_result(
        event,
        "EVT-007"
    ) as result:

        event.clear_first_position()

        first = (
            event.position_fields()[0]
        )

        expect(
            first
        ).to_have_value("")

        if event.submit_button.is_disabled():

            event.verify_submit_disabled()

            actual = (
                "Submit is disabled when "
                "first position is empty"
            )

        elif first.evaluate(
            "el => el.validity.valueMissing"
        ):

            event.verify_required_position()

            actual = (
                "First desired position "
                "reports a missing required value"
            )

        else:

            message = os.getenv(
                "QA_EVENT_REQUIRED_MESSAGE",
                ""
            ).strip()

            if not message:

                pytest.skip(
                    "Required-position validation "
                    "could not be confirmed safely"
                )

            actual = (
                event.verify_validation_message(
                    message
                )
            )

        result["actual"] = (
            f"{actual}; "
            "no application was submitted"
        )

    event.open()

    account.logout_account()


# ==========================================
# EVT-008 / EVT-009 / EVT-010
# APPLY EVENT AND VERIFY MY EVENT
# ==========================================

def test_apply_event_and_verify(
    page,
    base_url,
    monkeypatch
):

    event = EventListPage(
        page,
        base_url
    )

    case_ids = [
        "EVT-008",
        "EVT-009",
        "EVT-010"
    ]

    try:

        event_name = get_event_name()

        positions = get_test_positions()

        account = login_qa_account(
            page,
            base_url
        )

    except pytest.skip.Exception as error:

        for case_id in case_ids:

            record_case(
                case_id,
                "SKIP",
                str(error)
            )

        raise

    # ======================================
    # CHECK EXISTING APPLICATION
    # ======================================

    event.open_my_event()

    already_applied = (
        event.has_application(event_name)
    )

    if already_applied:

        record_case(
            "EVT-008",
            "SKIP",
            "Target event already applied for"
        )

        record_case(
            "EVT-009",
            "SKIP",
            "No new application was submitted"
        )

        with case_result(
            event,
            "EVT-010"
        ) as result:

            expected_status = required_env(
                "QA_EVENT_APPLICATION_STATUS"
            )

            event.verify_application_exists(
                event_name
            )

            event.verify_application_status(
                event_name,
                expected_status
            )

            event.open_application_details(
                event_name
            )

            capture(
                event,
                "EVT-010-existing-detail",
                "CHECK"
            )

            event.close_application_details()

            event.open_edit_application(
                event_name
            )

            event.verify_positions(
                *positions
            )

            result["actual"] = (
                "Existing application matches "
                "expected event, status and "
                "desired positions"
            )

        event.open()

        account.logout_account()

        return

    # ======================================
    # PREPARE NEW APPLICATION
    # ======================================

    require_qa_account()

    # Compatibility with the current
    # EventListPage permission check.
    # Applied only during this test.

    monkeypatch.setenv(
        "QA_ALLOW_EVENT_APPLY",
        "1"
    )

    pdpa_verified = False

    questionnaire_verified = False

    # ======================================
    # EVT-009: NEW APPLICATION
    # ======================================

    with case_result(
        event,
        "EVT-009"
    ) as result:

        open_application_form(
            event,
            event_name
        )

        event.select_positions(
            *positions
        )

        event.verify_positions(
            *positions
        )

        # ==================================
        # EVT-008: PDPA
        # ==================================

        if event.has_pdpa():

            try:

                event.accept_pdpa()

                event.verify_pdpa_accepted()

                pdpa_verified = True

                capture(
                    event,
                    "EVT-008-PDPA",
                    "CHECK"
                )

            except Exception:

                record_case(
                    "EVT-008",
                    "FAIL",
                    "PDPA assertion failed"
                )

                raise

        # ==================================
        # SUBMIT APPLICATION
        # ==================================

        event.submit_application()

        stage = (
            event.wait_for_application_stage()
        )

        # ==================================
        # EVT-008: QUESTIONNAIRE
        # ==================================

        if stage == "QUESTIONNAIRE":

            try:

                event.answer_questionnaire()

                questionnaire_verified = True

                capture(
                    event,
                    "EVT-008-questionnaire",
                    "CHECK"
                )

            except Exception:

                record_case(
                    "EVT-008",
                    "FAIL",
                    "Questionnaire assertion failed"
                )

                raise

            event.submit_questionnaire()

        if (
            pdpa_verified
            and questionnaire_verified
        ):

            record_case(
                "EVT-008",
                "PASS",
                "PDPA accepted and "
                "questionnaire answered"
            )

        else:

            record_case(
                "EVT-008",
                "SKIP",
                "Target event does not expose "
                "both PDPA and supported "
                "questionnaire"
            )

        # ==================================
        # VERIFY APPLICATION SUCCESS
        # ==================================

        event.verify_application_success()

        capture(
            event,
            "EVT-009-success",
            "CHECK"
        )

        event.return_homepage()

        event.open_my_event()

        event.verify_application_exists(
            event_name
        )

        result["actual"] = (
            "New application completed; "
            f"{event_name} appears in My Event"
        )

    # ======================================
    # EVT-010: VERIFY MY EVENT
    # ======================================

    with case_result(
        event,
        "EVT-010"
    ) as result:

        expected_status = required_env(
            "QA_EVENT_APPLICATION_STATUS"
        )

        event.verify_application_exists(
            event_name
        )

        event.verify_application_status(
            event_name,
            expected_status
        )

        capture(
            event,
            "EVT-010-status",
            "CHECK"
        )

        event.open_application_details(
            event_name
        )

        capture(
            event,
            "EVT-010-detail",
            "CHECK"
        )

        event.close_application_details()

        event.open_edit_application(
            event_name
        )

        event.verify_positions(
            *positions
        )

        result["actual"] = (
            "My Event contains the correct "
            "event, application status and "
            "all three saved desired positions"
        )

    event.open()

    account.logout_account()