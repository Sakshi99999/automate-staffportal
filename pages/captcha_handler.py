
from playwright.sync_api import Page


class CaptchaHandler:

    def __init__(self, page: Page):
        self.page = page

    def is_required(self):

        frames = self.page.locator(
            'iframe[src*="hcaptcha.com"]'
        )

        return any(
            frames.nth(i).is_visible()
            for i in range(frames.count())
        )

    def verify(self):

        if not self.is_required():
            return

        print("hCaptcha detected")

        # Allow only the officially configured
        # DEV hCaptcha test integration.
        # Do not bypass or inject CAPTCHA tokens.

        raise AssertionError(
            "hCaptcha requires the approved DEV "
            "test-key integration before continuing."
        )
