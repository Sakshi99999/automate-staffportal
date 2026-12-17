
import os
import pytest

from urllib.parse import urlparse

from config import (
    BASE_URL,
    DEV_URL,
    SAFE_MODE,
    DEFAULT_TIMEOUT
)


pytest_plugins = [
    "utils.report_helper",
    "utils.visual_helper",
    "utils.dropdown_helper",
    "utils.screenshot_helper"
]


# ==========================================
# ALLOWED DEV API HOSTS
# ==========================================

ALLOWED_API_HOSTS = {
    urlparse(DEV_URL).hostname,
    "api-registration-dev.eventpass.biz"
}


# ==========================================
# READ-ONLY POST API
# ==========================================

READ_ONLY_POST_PATHS = {
    "/master/th_province",
    "/master/th_address"
}

duplicate_check_path = os.getenv(
    "QA_DUPLICATE_CHECK_API_PATH",
    ""
).strip()

if duplicate_check_path == (
    "/staff-portal/register/check-duplicate"
):
    READ_ONLY_POST_PATHS.add(
        duplicate_check_path
    )


# ==========================================
# CONTROLLED DEV FILE UPLOAD
# ==========================================

ALLOW_DEV_UPLOAD = (
    os.getenv("QA_ALLOW_DEV_UPLOAD", "0") == "1"
)

UPLOAD_API_HOST = os.getenv(
    "QA_UPLOAD_API_HOST",
    ""
).strip().lower()

UPLOAD_API_PATH = "/fileupload/uploadFile"

UPLOAD_TESTS = {
    "test_upload_profile_image",
    "test_upload_resume",
    "test_upload_half_body",
    "test_upload_language_certificate",
    "test_pdpa_not_accepted",
    "test_accept_pdpa"
}


# ==========================================
# BROWSER SETTINGS
# ==========================================

@pytest.fixture(scope="session")
def browser_type_launch_args(
    browser_type_launch_args,
    browser_name
):

    launch_args = {
        **browser_type_launch_args
    }

    if browser_name == "chromium":

        launch_args["args"] = [
            *launch_args.get("args", []),
            "--start-maximized"
        ]

    return launch_args


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):

    context_args = {
        **browser_context_args
    }

    context_args.pop("viewport", None)
    context_args.pop("device_scale_factor", None)
    context_args.pop("is_mobile", None)

    context_args.update({
        "no_viewport": True,
        "locale": "th-TH",
        "timezone_id": "Asia/Bangkok",
        "service_workers": "block",
        "accept_downloads": True
    })

    return context_args


# ==========================================
# SAFETY GUARD
# ==========================================

@pytest.fixture
def blocked_requests():

    return []


@pytest.fixture
def context(context, blocked_requests, request):

    assert BASE_URL.rstrip("/") == DEV_URL.rstrip("/"), (
        "Automated testing is restricted to DEV"
    )

    filename = request.node.path.name

    test_name = request.node.originalname

    read_only = (
        SAFE_MODE
        or filename == "test_login.py"
        or filename == "test_access_control.py"
        or (
            filename == "test_register.py"
            and test_name not in {
                "test_complete_registration",
                "test_duplicate_information"
            }
        )
    )

    def safety_guard(route):

        req = route.request

        method = req.method.upper()

        parsed_url = urlparse(req.url)

        path = parsed_url.path

        host = parsed_url.hostname

        # ==================================
        # ALLOW READ REQUESTS
        # ==================================

        if method in {
            "GET",
            "HEAD",
            "OPTIONS"
        }:

            return route.continue_()

        # ==================================
        # ALLOW READ-ONLY POST REQUESTS
        # ==================================

        if (
            method == "POST"
            and path in READ_ONLY_POST_PATHS
            and host in ALLOWED_API_HOSTS
            and parsed_url.scheme == "https"
        ):

            print(
                f"[SAFETY GUARD] Allowed: "
                f"{method} {path}",
                flush=True
            )

            return route.continue_()

        # ==================================
        # ALLOW CONTROLLED DEV FILE UPLOAD
        # ==================================

        if (
            ALLOW_DEV_UPLOAD
            and BASE_URL.rstrip("/") == DEV_URL.rstrip("/")
            and filename == "test_register.py"
            and test_name in UPLOAD_TESTS
            and method == "POST"
            and path == UPLOAD_API_PATH
            and UPLOAD_API_HOST
            and host == UPLOAD_API_HOST
            and parsed_url.scheme == "https"
        ):

            print(
                f"[SAFETY GUARD] DEV Upload Allowed: "
                f"{method} {path}",
                flush=True
            )

            print(
                f"[UPLOAD API HOST] {host}",
                flush=True
            )

            return route.continue_()

        # ==================================
        # BLOCK UNAUTHORIZED REQUESTS
        # ==================================

        blocked_requests.append({
            "method": method,
            "path": path
        })

        print(
            f"[SAFETY GUARD] Blocked: "
            f"{method} {path}",
            flush=True
        )

        print(
            f"[API HOST] {host}",
            flush=True
        )

        return route.abort()

    if read_only:

        context.route(
            "**/*",
            safety_guard
        )

        print(
            "[SAFETY GUARD] ENABLED",
            flush=True
        )

    else:

        print(
            "[SAFETY GUARD] DEV QA write test",
            flush=True
        )

    yield context


# ==========================================
# PAGE SETTINGS
# ==========================================

@pytest.fixture
def page(page):

    page.set_default_timeout(
        DEFAULT_TIMEOUT
    )

    yield page


@pytest.fixture(scope="session")
def base_url():

    return BASE_URL
