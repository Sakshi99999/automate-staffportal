import functools
import os
import time

import pytest

from playwright.sync_api import Locator


_original = None


_JS = r'''
(el, target) => {

    // Remove old simulated dropdown.

    document.getElementById(
        '__qa_dropdown__'
    )?.remove();

    if (el.tagName !== 'SELECT') {
        return null;
    }

    const options = Array.from(el.options);

    const selected = options.find(option =>
        target.label !== null
            ? option.label === target.label
            : target.value !== null
                ? option.value === target.value
                : option.index === target.index
    );

    if (!selected) {
        return null;
    }

    const clean = value => String(value || '')
        .trim()
        .replace(/\s+/g, ' ')
        .replace(/\d{4,}/g, '****')
        .slice(0, 100);

    return {
        field: clean(
            el.labels?.[0]?.textContent ||
            el.getAttribute('aria-label') ||
            el.getAttribute('name') ||
            el.id ||
            'Dropdown'
        ),

        option: clean(selected.label)
    };
}
'''


# ==========================================
# DROPDOWN STATUS
# ==========================================

_STATUS_JS = r'''
(info) => {

    document.getElementById(
        '__qa_dropdown_status__'
    )?.remove();

    const panel = document.createElement('div');

    panel.id = '__qa_dropdown_status__';

    panel.setAttribute('aria-hidden', 'true');

    panel.style.cssText = `
        position: fixed;
        right: 24px;
        bottom: 24px;
        width: 300px;
        max-width: calc(100vw - 48px);
        padding: 20px;
        box-sizing: border-box;
        background: #172554;
        color: white;
        border-radius: 16px;
        font-family: Arial, sans-serif;
        box-shadow: 0 8px 30px #00000040;
        pointer-events: none;
        z-index: 2147483647;
    `;

    const header = document.createElement('div');

    header.textContent = '● QA AUTOMATION';

    header.style.cssText = `
        color: #93c5fd;
        font-size: 12px;
        font-weight: bold;
        letter-spacing: 2px;
        margin-bottom: 12px;
    `;

    const action = document.createElement('div');

    action.textContent = 'SELECT / กำลังเลือกตัวเลือก';

    action.style.cssText = `
        font-size: 13px;
        color: #bfdbfe;
        margin-bottom: 12px;
    `;

    const field = document.createElement('div');

    field.textContent = info.field;

    field.style.cssText = `
        font-size: 15px;
        margin-bottom: 8px;
    `;

    const option = document.createElement('div');

    option.textContent = info.option;

    option.style.cssText = `
        font-size: 22px;
        font-weight: bold;
    `;

    panel.append(
        header,
        action,
        field,
        option
    );

    document.documentElement.appendChild(panel);

    setTimeout(
        () => panel.remove(),
        4000
    );
}
'''


# ==========================================
# ENABLE DROPDOWN VISUAL
# ==========================================

@pytest.hookimpl(trylast=True)
def pytest_configure(config):

    global _original

    if os.getenv("QA_VISUAL", "1") == "0":

        return

    if _original is not None:

        return

    _original = Locator.select_option

    @functools.wraps(_original)
    def select_option(self, *args, **kwargs):

        displayed = None

        try:

            target = {
                "label": kwargs.get("label"),

                "value": kwargs.get(
                    "value",
                    args[0] if args else None
                ),

                "index": kwargs.get("index"),
            }

            supported = all(
                value is None
                or isinstance(value, (str, int))
                for value in target.values()
            )

            if supported and self.is_visible():

                displayed = self.evaluate(
                    _JS,
                    target,
                    timeout=1500
                )

                if displayed:

                    print(
                        f"[DROPDOWN] {displayed['field']}",
                        flush=True
                    )

                    print(
                        f"[SELECTING] {displayed['option']}",
                        flush=True
                    )

        except Exception:

            pass

        started = time.perf_counter()

        try:

            result = _original(
                self,
                *args,
                **kwargs
            )

            elapsed = (
                time.perf_counter() - started
            )

            if displayed:

                print(
                    "[SELECT ACTION DONE] "
                    f"{displayed['option']} "
                    f"({elapsed:.2f} sec)",
                    flush=True
                )

                try:

                    self.page.evaluate(
                        _STATUS_JS,
                        displayed
                    )

                    self.page.wait_for_timeout(500)

                except Exception:

                    pass

            return result

        except Exception:

            print(
                "[SELECT ACTION ERROR]",
                flush=True
            )

            raise

    Locator.select_option = select_option

    print(
        "[DROPDOWN VISUAL] ENABLED",
        flush=True
    )


# ==========================================
# RESTORE ORIGINAL ACTION
# ==========================================

@pytest.hookimpl(tryfirst=True)
def pytest_unconfigure(config):

    global _original

    if _original is not None:

        Locator.select_option = _original

        _original = None