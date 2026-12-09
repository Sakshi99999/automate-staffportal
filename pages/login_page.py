from playwright.sync_api import Page, expect


class LoginPage:

    def __init__(self, page: Page):
        self.page = page

        self.mobile_input = page.locator(
            'input[type="tel"]'
        )

        self.login_button = page.get_by_role(
            "button", name="LOGIN", exact=True
        )

        self.register_link = page.get_by_text(
            "New Register", exact=True
        )

    def open(self, base_url):
        self.page.goto(
            f"{base_url}/login",
            wait_until="domcontentloaded"
        )

    def fill_mobile(self, mobile):
        self.mobile_input.fill(mobile)

    def click_login(self):
        self.login_button.click()

    def verify_login_page(self):
        expect(self.mobile_input).to_be_visible()
        expect(self.login_button).to_be_visible()
        expect(self.register_link).to_be_visible()

    def verify_error_message(self, message):
        expect(
            self.page.get_by_text(message, exact=True)
        ).to_be_visible(timeout=10000)