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

    assert BASE_URL == DEV_URL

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

        path = urlparse(req.url).path

        if method in {
            "GET",
            "HEAD",
            "OPTIONS"
        }:

            return route.continue_()

        if (
            method == "POST"
            and path in {
                "/master/th_province",
                "/master/th_address"
            }
        ):

            return route.continue_()

        blocked_requests.append({
            "method": method,
            "path": path
        })

        print(
            f"[SAFETY GUARD] Blocked: "
            f"{method} {path}",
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