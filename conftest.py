import pytest
from urllib.parse import urlparse

from config import (
    BASE_URL,
    SAFE_MODE,
    DEFAULT_TIMEOUT,
)


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "viewport": {
            "width": 1440,
            "height": 900,
        },
        "locale": "th-TH",
        "timezone_id": "Asia/Bangkok",
        "service_workers": "block",
    }


@pytest.fixture
def blocked_requests():
    return []


@pytest.fixture
def context(context, blocked_requests):

    def safety_guard(route):
        request = route.request
        method = request.method.upper()
        path = urlparse(request.url).path

        read_only_paths = {
            "/master/th_province",
            "/master/th_address",
        }

        if method in ("GET", "HEAD", "OPTIONS"):
            return route.continue_()

        if method == "POST" and path in read_only_paths:
            return route.continue_()

        blocked_requests.append({
            "method": method,
            "path": path,
        })

        return route.abort()

    if SAFE_MODE:
        context.route("**/*", safety_guard)

    yield context


@pytest.fixture
def page(page):
    page.set_default_timeout(DEFAULT_TIMEOUT)
    yield page


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL