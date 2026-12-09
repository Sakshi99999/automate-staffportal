import pytest
from pages.login_page import LoginPage


@pytest.mark.login
@pytest.mark.regression
def test_open_login_page(page, base_url):
    login_page = LoginPage(page)
    login_page.open(base_url)
    login_page.verify_login_page()


@pytest.mark.login
@pytest.mark.regression
@pytest.mark.tc("LOG-004")
@pytest.mark.parametrize(
    "mobile",
    [
        pytest.param("081234567", id="9-digits"),
        pytest.param("1812345678", id="invalid-prefix"),
    ]
)
def test_invalid_mobile(page, base_url, mobile):
    login_page = LoginPage(page)

    login_page.open(base_url)
    login_page.fill_mobile(mobile)
    login_page.click_login()

    login_page.verify_error_message(
        "กรุณากรอกเบอร์โทรศัพท์ให้ครบ 10 หลัก"
    )


@pytest.mark.login
@pytest.mark.regression
@pytest.mark.tc("LOG-038")
def test_repeated_mobile_digits(page, base_url):
    login_page = LoginPage(page)

    login_page.open(base_url)
    login_page.fill_mobile("0000000000")
    login_page.click_login()

    login_page.verify_error_message(
        "กรุณากรอกเลขเบอร์โทรศัพท์"
    )