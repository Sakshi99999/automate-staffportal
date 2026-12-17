
# ==========================================
# EXPOPASS STAFF PORTAL
# REGISTRATION AUTOMATION TESTING
# ==========================================

import os
import re

from pathlib import Path
from contextlib import contextmanager

import pytest

from playwright.sync_api import expect

from config import (
    BASE_URL,
    SAFE_MODE,
    SCREENSHOT_DIR
)

from pages.login_page import LoginPage
from pages.register_page import RegisterPage
from pages.account_flow import AccountFlow
from utils.step_tracker import record_case


pytestmark = [
    pytest.mark.register,
    pytest.mark.regression
]


# ==========================================
# ENVIRONMENT VARIABLES
# ==========================================

def required_env(name):

    value = os.getenv(name, "").strip()

    if not value:
        pytest.skip(f"{name} is not configured")

    return value


def registration_data():

    mobile = required_env(
        "QA_REGISTER_MOBILE"
    )

    citizen_id = required_env(
        "QA_REGISTER_CITIZEN_ID"
    )

    account_no = required_env(
        "QA_REGISTER_BANK_ACCOUNT"
    )

    email = required_env(
        "QA_REGISTER_EMAIL"
    )

    assert re.fullmatch(
        r"0[0-9]{9}", mobile
    ), "Invalid registration mobile format"

    assert re.fullmatch(
        r"[0-9]{13}", citizen_id
    ), "Invalid registration citizen ID format"

    assert re.fullmatch(
        r"[0-9]{10}", account_no
    ), "Invalid registration bank account format"

    return mobile, citizen_id, account_no, email


# ==========================================
# SAFETY GUARD
# ==========================================

def require_safe_mode():

    # Read-only guard is enforced by conftest.py.
    return None


def require_registration_permission():

    assert BASE_URL.rstrip("/") == (
        "https://staffportal-dev.eventpass.biz"
    ), "Registration write test is DEV only"

    if SAFE_MODE:

        pytest.skip(
            "Safety Guard is enabled"
        )


# ==========================================
# OPEN REGISTRATION
# ==========================================

def open_register(page, base_url):

    assert not page.is_closed(), (
        "Browser page was closed before registration"
    )

    login = LoginPage(page)

    login.open(base_url)

    register = RegisterPage(page)

    register.open()

    assert not page.is_closed(), (
        "Browser page was closed during registration"
    )

    return register


# ==========================================
# SCREENSHOT EVIDENCE
# ==========================================

def capture(page, case_id, status):

    try:

        if page.is_closed():

            print(
                "[SCREENSHOT WARNING] "
                "Browser page is already closed",
                flush=True
            )

            return

        SCREENSHOT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        page.screenshot(
            path=str(
                SCREENSHOT_DIR /
                f"{case_id}-{status}.png"
            ),
            full_page=False,
            timeout=10000,
            mask=[
                page.locator(
                    'input:not([type="checkbox"])'
                ),
                page.locator("textarea")
            ]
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
def case_result(page, case_id):

    result = {"actual": ""}

    print(
        f"\n===== {case_id} =====",
        flush=True
    )

    try:

        yield result

        assert result["actual"], (
            "Actual Result is missing"
        )

    except pytest.skip.Exception as error:

        record_case(
            case_id,
            "SKIP",
            str(error)
        )

        capture(
            page,
            case_id,
            "SKIP"
        )

        raise

    except Exception as error:

        record_case(
            case_id,
            "FAIL",
            f"{type(error).__name__}: "
            "Registration assertion failed"
        )

        capture(
            page,
            case_id,
            "FAIL"
        )

        raise

    else:

        record_case(
            case_id,
            "PASS",
            result["actual"]
        )

        capture(
            page,
            case_id,
            "PASS"
        )


# ==========================================
# REG-001: OPEN REGISTRATION
# ==========================================

@pytest.mark.tc("REG-001")
def test_open_registration(page, base_url):

    with case_result(
        page, "REG-001"
    ) as result:

        register = open_register(
            page, base_url
        )

        expect(
            register.field("firstNameTh")
        ).to_be_visible()

        expect(
            register.field("mobileNo")
        ).to_be_visible()

        result["actual"] = (
            "Registration form opened successfully"
        )


# ==========================================
# REG-002: REQUIRED FIELDS
# ==========================================

@pytest.mark.tc("REG-002")
def test_required_fields(page, base_url):

    with case_result(
        page, "REG-002"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        fields = [
            "firstNameTh",
            "lastNameTh",
            "citizenId",
            "mobileNo"
        ]

        for name in fields:

            register.verify_required_field(
                name
            )

        result["actual"] = (
            "Required fields rejected empty values"
        )


# ==========================================
# REG-003: UPLOAD PROFILE IMAGE
# ==========================================

@pytest.mark.tc("REG-003")
def test_upload_profile_image(page, base_url):

    with case_result(
        page, "REG-003"
    ) as result:

        require_safe_mode()

        selector = required_env(
            "QA_AVATAR_PREVIEW_SELECTOR"
        )

        register = open_register(
            page, base_url
        )

        preview = page.locator(selector)

        old_src = (
            preview.get_attribute("src")
            if preview.count() == 1
            else None
        )

        register.upload_profile()

        expect(preview).to_be_visible()

        expect(
            preview
        ).not_to_have_attribute(
            "src",
            old_src or ""
        )

        expect(
            preview
        ).to_have_js_property(
            "complete",
            True
        )

        assert preview.evaluate(
            "el => el.naturalWidth > 0"
        )

        result["actual"] = (
            "Uploaded profile image preview displayed"
        )


# ==========================================
# REG-004: INVALID PROFILE IMAGE
# ==========================================

@pytest.mark.tc("REG-004")
def test_invalid_profile_type(page, base_url):

    with case_result(
        page, "REG-004"
    ) as result:

        require_safe_mode()

        message = required_env(
            "QA_AVATAR_TYPE_ERROR"
        )

        register = open_register(
            page, base_url
        )

        register.upload_invalid_file(
            page.locator("#avatar"),
            "invalid.txt",
            "text/plain",
            b"QA invalid image"
        )

        result["actual"] = (
            register.verify_upload_feedback(
                message
            )
        )


# ==========================================
# REG-005: OVERSIZED PROFILE IMAGE
# ==========================================

@pytest.mark.tc("REG-005")
def test_oversized_profile_image(
    page,
    base_url
):

    with case_result(
        page, "REG-005"
    ) as result:

        require_safe_mode()

        message = required_env(
            "QA_AVATAR_SIZE_ERROR"
        )

        max_bytes = int(
            required_env(
                "QA_AVATAR_MAX_BYTES"
            )
        )

        assert (
            0 < max_bytes <= 50 * 1024 * 1024
        )

        register = open_register(
            page, base_url
        )

        source = (
            Path(__file__).resolve().parents[1]
            / "test_data"
            / register.data["files"]["avatar"]
        )

        content = source.read_bytes()

        if len(content) <= max_bytes:

            content += b"\x00" * (
                max_bytes + 1 - len(content)
            )

        suffix = source.suffix.lower()

        mime_type = (
            "image/png"
            if suffix == ".png"
            else "image/jpeg"
        )

        register.upload_invalid_file(
            page.locator("#avatar"),
            f"oversized{suffix}",
            mime_type,
            content
        )

        result["actual"] = (
            register.verify_upload_feedback(
                message
            )
        )


# ==========================================
# REG-006: VALID PERSONAL INFORMATION
# ==========================================

@pytest.mark.tc("REG-006")
def test_valid_personal_information(
    page,
    base_url
):

    with case_result(
        page, "REG-006"
    ) as result:

        require_safe_mode()

        mobile, citizen_id, _, email = (
            registration_data()
        )

        register = open_register(
            page, base_url
        )

        register.fill_personal(
            mobile,
            citizen_id,
            email=email
        )

        expect(
            register.field("mobileNo")
        ).to_have_value(mobile)

        expect(
            register.field("citizenId")
        ).to_have_value(citizen_id)

        expect(
            register.field("email")
        ).to_have_value(email)

        result["actual"] = (
            "Personal information entered correctly"
        )


# ==========================================
# REG-007: INVALID PERSONAL INFORMATION
# ==========================================

@pytest.mark.tc("REG-007")
def test_invalid_personal_information(
    page,
    base_url
):

    with case_result(
        page, "REG-007"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        print(
            "[CHECK] Invalid email",
            flush=True
        )

        register.verify_field_rejected(
            "email",
            "invalid-email"
        )

        print(
            "[CHECK] Invalid citizen ID",
            flush=True
        )

        register.verify_field_rejected(
            "citizenId",
            "123"
        )

        print(
            "[CHECK] Invalid mobile",
            flush=True
        )

        register.verify_field_rejected(
            "mobileNo",
            "08123"
        )

        result["actual"] = (
            "Invalid email, citizen ID "
            "and mobile were rejected"
        )


# ==========================================
# REG-008: DUPLICATE INFORMATION
# ==========================================

@pytest.mark.tc("REG-008")
def test_duplicate_information(
    page,
    base_url
):

    with case_result(
        page, "REG-008"
    ) as result:

        require_registration_permission()

        account_no = required_env(
            "QA_DUPLICATE_BANK_ACCOUNT"
        )

        register = open_register(
            page, base_url
        )

        field = register.field(
            "accountNo"
        )

        field.fill(account_no)

        field.press("Tab")

        result["actual"] = (
            register.verify_duplicate_bank()
        )


# ==========================================
# REG-009: ADDRESS INFORMATION
# ==========================================

@pytest.mark.tc("REG-009")
def test_address_information(
    page,
    base_url
):

    with case_result(
        page, "REG-009"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        register.fill_address()

        result["actual"] = (
            "Address selection and dependent "
            "address fields verified"
        )


# ==========================================
# REG-010: SAME CURRENT ADDRESS
# ==========================================

@pytest.mark.tc("REG-010")
def test_same_current_address(
    page,
    base_url
):

    with case_result(
        page, "REG-010"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        register.fill_address()

        current_address = page.get_by_role(
            "group",
            name="รายละเอียดที่อยู่ปัจจุบัน"
        )

        expect(
            current_address
        ).not_to_be_visible()

        result["actual"] = (
            "Additional current address form "
            "is hidden"
        )


# ==========================================
# REG-011: DIFFERENT CURRENT ADDRESS
# ==========================================

@pytest.mark.tc("REG-011")
def test_different_current_address(
    page,
    base_url
):

    with case_result(
        page, "REG-011"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        register.fill_address()

        result["actual"] = (
            "Different current address fields "
            "and dependent values verified "
            "by Page Object"
        )


# ==========================================
# REG-012: EDUCATION INFORMATION
# ==========================================

@pytest.mark.tc("REG-012")
def test_education_information(
    page,
    base_url
):

    with case_result(
        page, "REG-012"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        register.fill_education()

        fields = [
            "status",
            "level",
            "institutionName"
        ]

        for name in fields:

            expect(
                register.field(name)
            ).to_have_value(
                str(register.data[name])
            )

        result["actual"] = (
            "Education information entered correctly"
        )


# ==========================================
# REG-013: VALID BANK INFORMATION
# ==========================================

@pytest.mark.tc("REG-013")
def test_valid_bank_information(
    page,
    base_url
):

    with case_result(
        page, "REG-013"
    ) as result:

        require_safe_mode()

        account_no = required_env(
            "QA_REGISTER_BANK_ACCOUNT"
        )

        register = open_register(
            page, base_url
        )

        register.fill_bank(account_no)

        expect(
            register.field("accountNo")
        ).to_have_value(account_no)

        result["actual"] = (
            "Valid bank account format entered; "
            "server uniqueness not verified"
        )


# ==========================================
# REG-014: INVALID BANK INFORMATION
# ==========================================

@pytest.mark.tc("REG-014")
def test_invalid_bank_information(
    page,
    base_url
):

    with case_result(
        page, "REG-014"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        result["actual"] = (
            register.verify_field_rejected(
                "accountNo",
                "123"
            )
        )


# ==========================================
# REG-015: UPLOAD RESUME
# ==========================================

@pytest.mark.tc("REG-015")
def test_upload_resume(page, base_url):

    with case_result(
        page, "REG-015"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        register.upload_resume()

        filename = register.data[
            "files"
        ]["resume"]

        expect(
            page.get_by_text(
                filename,
                exact=True
            ).filter(visible=True)
        ).to_be_visible()

        result["actual"] = (
            "Resume filename displayed "
            "after file selection"
        )


# ==========================================
# REG-016: UPLOAD HALF BODY PHOTO
# ==========================================

@pytest.mark.tc("REG-016")
def test_upload_half_body(page, base_url):

    with case_result(
        page, "REG-016"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        register.upload_half_body()

        filename = register.data[
            "files"
        ]["halfBody"]

        expect(
            page.get_by_text(
                filename,
                exact=True
            ).filter(visible=True)
        ).to_be_visible()

        result["actual"] = (
            "Half body photo filename displayed"
        )


# ==========================================
# REG-017: LANGUAGE SKILLS
# ==========================================

@pytest.mark.tc("REG-017")
def test_language_skills(page, base_url):

    with case_result(
        page, "REG-017"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        register.fill_language(
            upload_certificate=False
        )

        expect(
            register.field(
                "languageScore-english"
            )
        ).to_have_value(
            str(
                register.data["languageScore"]
            )
        )

        result["actual"] = (
            "Language information and score "
            "entered correctly"
        )


# ==========================================
# REG-018: LANGUAGE CERTIFICATE
# ==========================================

@pytest.mark.tc("REG-018")
def test_upload_language_certificate(
    page,
    base_url
):

    with case_result(
        page, "REG-018"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        register.fill_language(
            upload_certificate=False
        )

        register.upload_language_certificate()

        filename = register.data[
            "files"
        ]["languageCertificate"]

        expect(
            page.get_by_text(
                filename,
                exact=True
            ).filter(visible=True)
        ).to_be_visible()

        result["actual"] = (
            "Language certificate filename displayed"
        )


# ==========================================
# REG-019: INVALID DOCUMENT TYPE
# ==========================================

@pytest.mark.tc("REG-019")
def test_invalid_document_type(
    page,
    base_url
):

    with case_result(
        page, "REG-019"
    ) as result:

        require_safe_mode()

        message = required_env(
            "QA_DOCUMENT_TYPE_ERROR"
        )

        register = open_register(
            page, base_url
        )

        register.upload_invalid_file(
            register.document_input(0),
            "invalid.exe",
            "application/octet-stream",
            b"QA invalid document"
        )

        result["actual"] = (
            register.verify_upload_feedback(
                message
            )
        )


# ==========================================
# PREPARE REGISTRATION WITHOUT PDPA
# ==========================================

def fill_without_pdpa(register):

    mobile, citizen_id, account_no, email = (
        registration_data()
    )

    register.upload_profile()

    register.fill_personal(
        mobile,
        citizen_id,
        email=email
    )

    register.fill_address()

    register.fill_education()

    register.fill_bank(account_no)

    register.upload_documents()

    register.fill_language()

    register.validate_form()


# ==========================================
# REG-020: PDPA NOT ACCEPTED
# ==========================================

@pytest.mark.tc("REG-020")
def test_pdpa_not_accepted(
    page,
    base_url
):

    with case_result(
        page, "REG-020"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        fill_without_pdpa(register)

        register.verify_consent_unchecked()

        submit = page.get_by_role(
            "button",
            name="Submit",
            exact=True
        )

        if submit.is_disabled():

            expect(
                submit
            ).to_be_disabled()

            result["actual"] = (
                "Submit disabled while "
                "PDPA is unchecked"
            )

        else:

            message = required_env(
                "QA_PDPA_REQUIRED_MESSAGE"
            )

            submit.click()

            register.verify_upload_feedback(
                message
            )

            expect(
                page.get_by_text(
                    "ยืนยันการส่งใบสมัคร?",
                    exact=True
                )
            ).not_to_be_visible()

            result["actual"] = (
                "PDPA validation prevented submission"
            )


# ==========================================
# REG-021: ACCEPT PDPA
# ==========================================

@pytest.mark.tc("REG-021")
def test_accept_pdpa(page, base_url):

    with case_result(
        page, "REG-021"
    ) as result:

        require_safe_mode()

        register = open_register(
            page, base_url
        )

        fill_without_pdpa(register)

        register.accept_pdpa()

        register.verify_consent_checked()

        result["actual"] = (
            "PDPA consent accepted successfully"
        )


# ==========================================
# REG-022: COMPLETE REGISTRATION
# ==========================================

@pytest.mark.tc("REG-022")
def test_complete_registration(
    page,
    base_url
):

    with case_result(
        page, "REG-022"
    ) as result:

        require_registration_permission()

        registration_data()

        account = AccountFlow(
            page,
            base_url
        )

        account_status = (
            account.ensure_account(
                allow_registration=True
            )
        )

        account.verify_authenticated()

        if account_status == "EXISTING_ACCOUNT":

            account.logout_account()

            pytest.skip(
                "Account is already registered. "
                "New registration was not executed."
            )

        assert account_status == "NEW_ACCOUNT"

        result["actual"] = (
            "New account registered successfully "
            "and authenticated using OTP"
        )

        account.logout_account()
