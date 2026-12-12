
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from config import BASE_URL, QA_MOBILE

ROOT_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT_DIR / "reports"
OUTPUT_DIR.mkdir(exist_ok=True)

assert BASE_URL.rstrip("/") == (
    "https://staffportal-dev.eventpass.biz"
)

with sync_playwright() as p:

    browser = p.chromium.launch(
        headless=False,
        slow_mo=300
    )

    page = browser.new_page(
        viewport={"width": 1440, "height": 900}
    )

    try:
        # Block write requests during inspection
        page.route(
            "**/*",
            lambda route: (
                route.continue_()
                if route.request.method in (
                    "GET", "HEAD", "OPTIONS"
                )
                else route.abort()
            )
        )

        # Open Login page
        page.goto(
            f"{BASE_URL}/login",
            wait_until="domcontentloaded"
        )

        # Open Registration page automatically
        page.get_by_text(
            "New Register",
            exact=True
        ).click()

        page.locator("input").first.wait_for(
            state="attached",
            timeout=15000
        )

        # Inspect form elements
        elements = page.locator(
            "input, select, textarea, button, "
            "[role='combobox'], [role='checkbox']"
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
                accept: el.getAttribute('accept'),
                maxlength: el.getAttribute('maxlength'),
                labels: Array.from(el.labels || [])
                    .map(label => label.innerText.trim()),
                text: el.innerText?.trim() || '',
                options: el.tagName === 'SELECT'
                    ? Array.from(el.options).map(option => ({
                        value: option.value,
                        text: option.text
                    }))
                    : []
            }))
        """)

        output = OUTPUT_DIR / "register_elements.json"

        output.write_text(
            json.dumps(
                elements,
                ensure_ascii=False,
                indent=4
            ),
            encoding="utf-8"
        )

        page.screenshot(
            path=str(
                OUTPUT_DIR / "register_inspection.png"
            ),
            full_page=True
        )

        print("=" * 60)
        print("REGISTRATION INSPECTION COMPLETED")
        print(f"URL: {page.url}")
        print(f"Elements found: {len(elements)}")
        print(f"Output: {output}")
        print("=" * 60)

        for element in elements:
            print(
                element["index"],
                element["tag"],
                element["type"],
                element["name"],
                element["placeholder"],
                element["labels"]
            )

    finally:
        browser.close()
