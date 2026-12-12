# ==========================================
# EXPOPASS STAFF PORTAL
# ACCESS CONTROL AUTOMATION TESTING
# ==========================================

import os
import re

import pytest
from playwright.sync_api import expect

from config import (
    SAFE_MODE,
    SCREENSHOT_DIR
)

from pages.login_page import LoginPage
from utils.step_tracker import record_case


pytestmark = [
    pytest.mark.login,
    pytest.mark.security,
    pytest.mark.regression
]


# ==========================================
# SCREENSHOT EVIDENCE
# ==========================================

def capture(page, filename):

    SCREENSHOT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    try:

        page.screenshot(
            path=str(
                SCREENSHOT_DIR / filename
            ),
            full_page=False
        )

    except Exception as error:

        print(
            "[WARNING] Screenshot failed: "
            f"{type(error).__name__}",
            flush=True
        )


# ==========================================
# PROTECTED STAFF PAGES
# ==========================================

def get_protected_paths():

    paths = [
        "/my-event"
    ]

    # Additional verified Staff routes

    extra_paths = os.getenv(
        "QA_PROTECTED_PATHS",
        ""
    )

    for path in extra_paths.split(","):

        path = path.strip()

        if not path:

            continue

        assert path.startswith("/")

        assert not path.startswith("//")

        assert "\\" not in path

        assert ".." not in path

        assert not path.startswith("/admin")

        if path not in paths:

            paths.append(path)

    return paths


# ==========================================
# LOG-011
# UNAUTHENTICATED ACCESS CONTROL
# ==========================================

@pytest.mark.tc("LOG-011")
def test_unauthenticated_access(
    browser,
    base_url
):

    case_id = "LOG-011"

    assert base_url.rstrip("/") == (
        "https://staffportal-dev.eventpass.biz"
    )


    # Create a new isolated browser context.
    # No cookies or authenticated session.

    context = browser.new_context(
        no_viewport=True,
        locale="th-TH",
        timezone_id="Asia/Bangkok",
        service_workers="block"
    )

    # Allow read-only requests.

    def read_only_guard(route):

        if route.request.method.upper() in (
            "GET",
            "HEAD",
            "OPTIONS"
        ):

            route.continue_()

        else:

            route.abort()

    context.route(
        "**/*",
        read_only_guard
    )

    page = context.new_page()

    page.set_default_timeout(15000)

    login = LoginPage(page)

    results = []

    try:

        assert not context.cookies(), (
            "Browser context must start "
            "without session cookies"
        )

        for index, path in enumerate(
            get_protected_paths(),
            start=1
        ):

            print(
                f"\n--- ACCESS CONTROL: {path} ---",
                flush=True
            )

            target_url = (
                f"{base_url.rstrip('/')}{path}"
            )

            response = page.goto(
                target_url,
                wait_until="domcontentloaded"
            )

            status = (
                response.status
                if response
                else None
            )

            # Server explicitly denies access.

            if status in (401, 403):

                expect(
                    login.user_menu
                ).not_to_be_visible()

                actual = (
                    f"{path}: "
                    f"access denied with HTTP {status}"
                )

            else:

                # Verify actual Login redirect.

                expect(page).to_have_url(
                    re.compile(
                        rf"^{re.escape(base_url.rstrip('/'))}"
                        r"/login(?:[/?#]|$)"
                    ),
                    timeout=15000
                )

                login.verify_login_page()

                expect(
                    login.user_menu
                ).not_to_be_visible()

                actual = (
                    f"{path}: "
                    "redirected to Login; "
                    "no authenticated user menu"
                )

            capture(
                page,
                f"{case_id}-{index:02d}-PASS.png"
            )

            results.append(actual)

            print(
                f"[INFO] {actual}",
                flush=True
            )

        assert results, (
            "No protected pages were tested"
        )

        record_case(
            case_id,
            "PASS",
            "; ".join(results)
        )

    except Exception as error:

        capture(
            page,
            f"{case_id}-FAIL.png"
        )

        record_case(
            case_id,
            "FAIL",
            f"{type(error).__name__}: "
            "Unauthenticated access "
            "was not rejected as expected"
        )

        raise

    finally:

        context.close()