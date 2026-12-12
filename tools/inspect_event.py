
import json
import re
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

from config import BASE_URL, QA_MOBILE, QA_OTP
from pages.login_page import LoginPage
from pages.otp_modal import OTPModal

ROOT_DIR = Path(__file__).resolve().parent
REPORT_DIR = ROOT_DIR / "reports"
SCREENSHOT_DIR = ROOT_DIR / "screenshots"

REPORT_DIR.mkdir(exist_ok=True)
SCREENSHOT_DIR.mkdir(exist_ok=True)

EVENT_NAME = "test event"

assert BASE_URL.rstrip("/") == (
    "https://staffportal-dev.eventpass.biz"
)

assert re.fullmatch(r"0[0-9]{9}", QA_MOBILE)
assert re.fullmatch(r"[0-9]{6}", QA_OTP)

with sync_playwright() as p:

    browser = p.chromium.launch(
        headless=False,
        slow_mo=1000
    )

    page = browser.new_page(
        viewport={
            "width": 1440,
            "height": 900
        }
    )

    page.set_default_timeout(15000)

    try:

        # 1. LOGIN
        login = LoginPage(page)
        otp = OTPModal(page)

        login.open(BASE_URL)
        login.fill_mobile(QA_MOBILE)
        login.click_login()

        otp.verify_modal_visible()
        otp.fill_otp(QA_OTP)
        otp.click_verify()

        # 2. EVENT LIST
        expect(
            page.get_by_role(
                "heading",
                name="Event List",
                exact=True
            )
        ).to_be_visible(timeout=30000)

        print("[OK] Login successful")

        page.screenshot(
            path=str(
                SCREENSHOT_DIR / "event-list.png"
            ),
            full_page=True
        )

        # 3. SEARCH EVENT
        search = page.get_by_placeholder(
            "Event search..."
        )

        search.fill(EVENT_NAME)

        event_title = page.get_by_text(
            EVENT_NAME,
            exact=True
        )

        expect(event_title).to_be_visible()

        print("[OK] Event found")

        # 4. FIND EVENT CARD
        event_card = event_title.locator(
            "xpath=ancestor::*["
            ".//button[normalize-space()='Apply Now']"
            " or .//a[normalize-space()='Apply Now']"
            "][1]"
        )

        apply_button = event_card.get_by_role(
            "button",
            name="Apply Now",
            exact=True
        ).or_(
            event_card.get_by_role(
                "link",
                name="Apply Now",
                exact=True
            )
        )

        expect(apply_button).to_be_visible()
        expect(apply_button).to_be_enabled()

        page.screenshot(
            path=str(
                SCREENSHOT_DIR / "event-search.png"
            ),
            full_page=True
        )

        # 5. OPEN APPLICATION FORM
        apply_button.click()

        expect(
            page.get_by_text(
                "Desired Position",
                exact=False
            ).first
        ).to_be_visible(timeout=30000)

        print("[OK] Application form opened")

        # 6. INSPECT FORM ELEMENTS
        elements = page.locator(
            "input, select, textarea, button, "
            "[role='combobox'], "
            "[role='radio'], "
            "[role='checkbox']"
        ).evaluate_all("""
            elements => elements.map((el, index) => ({
                index: index,
                tag: el.tagName.toLowerCase(),
                type: el.getAttribute('type'),
                id: el.id,
                name: el.getAttribute('name'),
                placeholder: el.getAttribute('placeholder'),
                aria_label: el.getAttribute('aria-label'),
                role: el.getAttribute('role'),
                required: el.required || false,
                disabled: el.disabled || false,
                text: el.innerText?.trim() || '',
                labels: Array.from(el.labels || [])
                    .map(label => label.innerText.trim()),
                options: el.tagName === 'SELECT'
                    ? Array.from(el.options).map(option => ({
                        value: option.value,
                        text: option.text
                    }))
                    : []
            }))
        """)

        # 7. SAVE ELEMENTS
        output = REPORT_DIR / "event_apply_elements.json"

        output.write_text(
            json.dumps(
                elements,
                ensure_ascii=False,
                indent=4
            ),
            encoding="utf-8"
        )

        # 8. SAVE PAGE TEXT
        text_output = REPORT_DIR / "event_apply_text.txt"

        text_output.write_text(
            page.locator("body").inner_text(),
            encoding="utf-8"
        )

        # 9. SCREENSHOT
        page.screenshot(
            path=str(
                SCREENSHOT_DIR / "event-apply-form.png"
            ),
            full_page=True
        )

        print("=" * 60)
        print("EVENT INSPECTION COMPLETED")
        print(f"URL: {page.url}")
        print(f"Elements found: {len(elements)}")
        print(f"Output: {output}")
        print("No application submitted")
        print("=" * 60)

    except Exception:

        if not page.is_closed():

            page.screenshot(
                path=str(
                    SCREENSHOT_DIR / "event-inspection-failed.png"
                ),
                full_page=True
            )

        raise

    finally:
        browser.close()
