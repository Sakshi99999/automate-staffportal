# ==========================================
# EXPOPASS STAFF PORTAL
# PROFILE MANAGEMENT AUTOMATION TESTING
# ==========================================

import os

from contextlib import contextmanager

import pytest

from playwright.sync_api import expect

from config import BASE_URL, SAFE_MODE

from pages.account_flow import AccountFlow
from pages.profile_page import ProfilePage

from utils.step_tracker import record_case


pytestmark = [
    pytest.mark.profile,
    pytest.mark.regression
]


# ==========================================
# SCREENSHOT EVIDENCE
# ==========================================

def capture(profile, case_id, status):

    try:

        profile.capture(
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
def case_result(profile, case_id):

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
            profile,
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
            profile,
            case_id,
            "FAIL"
        )

        record_case(
            case_id,
            "FAIL",
            f"{type(error).__name__}: "
            "Profile assertion failed"
        )

        raise

    else:

        capture(
            profile,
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

def require_qa_account(case_ids):

    reason = None

    if BASE_URL.rstrip("/") != (
        "https://staffportal-dev.eventpass.biz"
    ):

        reason = "DEV environment only"

    elif SAFE_MODE:

        reason = "Safety Guard is enabled"

    if reason:

        for case_id in case_ids:

            record_case(
                case_id,
                "SKIP",
                reason
            )

        pytest.skip(reason)


# ==========================================
# LOGIN USING EXISTING ACCOUNT FLOW
# ==========================================

def login_qa_account(page, base_url):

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
    ), "Existing QA account is required"

    account.verify_authenticated()

    print(
        "[INFO] QA account authenticated",
        flush=True
    )

    return account


# ==========================================
# PROFILE MANAGEMENT FLOW
# PRF-001 / PRF-002 / PRF-003
# PRF-005 / PRF-006
# ==========================================

def test_profile_management(
    page,
    base_url
):

    case_ids = [
        "PRF-001",
        "PRF-002",
        "PRF-003",
        "PRF-005",
        "PRF-006"
    ]

    require_qa_account(case_ids)

    try:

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

    profile = ProfilePage(page)

    original_nickname = None

    restore_required = False

    try:

        # ==================================
        # PRF-001: OPEN MY PROFILE
        # ==================================

        with case_result(
            profile,
            "PRF-001"
        ) as result:

            profile.open()

            profile.verify_profile_page()

            original_nickname = (
                profile.get_nickname()
            )

            result["actual"] = (
                "My Profile opened successfully; "
                "personal information and "
                "Edit Profile button displayed"
            )

        # ==================================
        # PRF-002: EDIT PROFILE
        # ==================================

        with case_result(
            profile,
            "PRF-002"
        ) as result:

            profile.edit()

            profile.verify_edit_mode()

            result["actual"] = (
                "Edit Profile mode opened; "
                "nickname is editable and "
                "Save Changes button displayed"
            )

        # ==================================
        # PRF-003: VALID PROFILE INFORMATION
        # ==================================

        with case_result(
            profile,
            "PRF-003"
        ) as result:

            new_nickname = (
                profile.choose_test_nickname()
            )

            assert (
                new_nickname != original_nickname
            )

            profile.fill_nickname(
                new_nickname
            )

            profile.verify_nickname(
                new_nickname
            )

            result["actual"] = (
                "Nickname updated in the form "
                "and matches the test data"
            )

        # ==================================
        # PRF-005: SAVE PROFILE
        # ==================================

        with case_result(
            profile,
            "PRF-005"
        ) as result:

            restore_required = True

            profile.save()

            profile.verify_save_success()

            profile.verify_nickname(
                new_nickname
            )

            result["actual"] = (
                "Save Changes completed; "
                "updated nickname displayed "
                "in profile view mode"
            )

        # ==================================
        # PRF-006: VERIFY DATA PERSISTENCE
        # ==================================

        with case_result(
            profile,
            "PRF-006"
        ) as result:

            actual = (
                profile.verify_persistence(
                    new_nickname
                )
            )

            assert (
                actual == new_nickname
            ), "Saved nickname did not persist"

            result["actual"] = (
                "Updated nickname remained correct "
                "after page reload"
            )

    finally:

        # ==================================
        # RESTORE ORIGINAL PROFILE
        # ==================================

        if (
            restore_required
            and original_nickname is not None
        ):

            try:

                profile.restore_nickname(
                    original_nickname
                )

                print(
                    "[INFO] Original profile "
                    "restored successfully",
                    flush=True
                )

            except Exception:

                capture(
                    profile,
                    "PROFILE-RESTORE",
                    "FAIL"
                )

                record_case(
                    "PRF-005",
                    "FAIL",
                    "Profile restoration failed; "
                    "manual restoration required"
                )

                print(
                    "[WARNING] Original profile "
                    "could not be restored",
                    flush=True
                )

                raise

    account.logout_account()


# ==========================================
# PRF-004: INVALID PROFILE INFORMATION
# ==========================================

@pytest.mark.tc("PRF-004")
def test_invalid_profile_information(
    page,
    base_url
):

    case_id = "PRF-004"

    require_qa_account([
        case_id
    ])

    profile = ProfilePage(page)

    with case_result(
        profile,
        case_id
    ) as result:

        account = login_qa_account(
            page,
            base_url
        )

        profile.open()

        original_nickname = (
            profile.get_nickname()
        )

        profile.edit()

        try:

            # Clear required nickname field.

            profile.clear_nickname()

            nickname = (
                profile.nickname_field()
            )

            expect(
                nickname
            ).to_have_value("")

            message = os.getenv(
                "QA_PROFILE_REQUIRED_MESSAGE",
                ""
            ).strip()

            # ==============================
            # CHECK VALIDATION
            # ==============================

            if profile.save_button.is_disabled():

                profile.verify_save_disabled()

                actual = (
                    "Save Changes is disabled "
                    "when nickname is empty"
                )

            elif (
                nickname.get_attribute(
                    "aria-invalid"
                ) == "true"
            ):

                profile.verify_nickname_invalid()

                actual = (
                    "Empty nickname is marked invalid"
                )

            elif nickname.evaluate(
                "el => el.validity.valueMissing"
            ):

                actual = (
                    "Empty nickname violates "
                    "required-field validation"
                )

            elif message:

                actual = (
                    profile.verify_validation_message(
                        message
                    )
                )

            else:

                pytest.skip(
                    "Required-field validation "
                    "could not be confirmed "
                    "without submitting invalid data"
                )

            capture(
                profile,
                "PRF-004-validation",
                "CHECK"
            )

        finally:

            # Discard invalid information.

            profile.discard_changes()

            profile.verify_nickname(
                original_nickname
            )

        result["actual"] = (
            f"{actual}; "
            "invalid information was not submitted; "
            "original nickname remains unchanged"
        )

    account.logout_account()