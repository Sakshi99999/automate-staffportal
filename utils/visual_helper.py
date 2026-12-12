import functools
import os
import time

from playwright.sync_api import Locator


_originals = {}

_JS = r'''
(el, info) => {

    document.getElementById(
        '__qa_visual_overlay__'
    )?.remove();

    let target = el;

    // Find visible upload area.
    while (target) {

        const rect = target.getBoundingClientRect();
        const style = getComputedStyle(target);

        if (
            rect.width > 0 &&
            rect.height > 0 &&
            style.display !== 'none' &&
            style.visibility !== 'hidden' &&
            style.opacity !== '0'
        ) {
            break;
        }

        target = target.parentElement;
    }

    if (!target) return '';

    target.scrollIntoView({
        block: 'center',
        inline: 'nearest',
        behavior: 'instant'
    });

    const label = (
        el.labels?.[0]?.textContent ||
        el.getAttribute('aria-label') ||
        el.getAttribute('placeholder') ||
        (
            ['BUTTON', 'A'].includes(el.tagName) ||
            el.getAttribute('role') === 'menuitem'
                ? el.textContent
                : ''
        ) ||
        el.getAttribute('name') ||
        el.id ||
        el.tagName
    ).trim()
     .replace(/\s+/g, ' ')
     .replace(/\d{4,}/g, '****')
     .slice(0, 100);

    const root = document.createElement('div');

    root.id = '__qa_visual_overlay__';

    root.setAttribute('aria-hidden', 'true');

    root.style.cssText = `
        position: fixed;
        inset: 0;
        pointer-events: none;
        z-index: 2147483647;
        font-family: Arial, sans-serif;
    `;

    // ======================================
    // STATUS PANEL
    // ======================================

    const panel = document.createElement('div');

    panel.style.cssText = `
        position: absolute;
        right: 24px;
        bottom: 24px;
        width: 300px;
        padding: 20px;
        border-radius: 16px;
        background: #172554;
        color: white;
        box-shadow: 0 8px 30px #00000040;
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

    action.textContent = info.action;

    action.style.cssText = `
        font-size: 14px;
        color: #bfdbfe;
        margin-bottom: 8px;
    `;

    const name = document.createElement('div');

    name.textContent = label;

    name.style.cssText = `
        font-size: 20px;
        font-weight: bold;
        line-height: 1.5;
    `;

    panel.append(header, action, name);

    root.appendChild(panel);

    // ======================================
    // BLUE HIGHLIGHT BORDER
    // ======================================

    const border = document.createElement('div');

    border.style.cssText = `
        position: absolute;
        border: 4px solid #2563eb;
        border-radius: 10px;
        background: #2563eb12;
        box-shadow: 0 0 0 6px #2563eb25;
        box-sizing: border-box;
    `;

    root.appendChild(border);

    // ======================================
    // POINTER
    // ======================================

    const cursor = document.createElement('div');

    cursor.textContent = '➤';

    cursor.style.cssText = `
        position: absolute;
        color: #2563eb;
        font-size: 36px;
        transform: rotate(-135deg);
        filter: drop-shadow(1px 2px 2px white);
    `;

    root.appendChild(cursor);

    document.documentElement.appendChild(root);

    const started = performance.now();

    function update() {

        if (
            !root.isConnected ||
            !target.isConnected ||
            performance.now() - started > info.duration
        ) {
            root.remove();
            return;
        }

        const r = target.getBoundingClientRect();

        border.style.left = `${r.left - 5}px`;
        border.style.top = `${r.top - 5}px`;
        border.style.width = `${r.width + 10}px`;
        border.style.height = `${r.height + 10}px`;

        cursor.style.left = `${r.right - 5}px`;
        cursor.style.top = `${r.bottom - 5}px`;

        requestAnimationFrame(update);
    }

    update();

    return label;
}
'''


_ACTIONS = {

    "click": "CLICK / กำลังกดเมนู",

    "dblclick": "DOUBLE CLICK",

    "fill": "INPUT / กำลังกรอกข้อมูล",

    "check": "CHECK / กำลังเลือก",

    "uncheck": "UNCHECK / ยกเลิกการเลือก",

    "select_option": "SELECT / กำลังเลือกตัวเลือก",

    "set_input_files": "UPLOAD / กำลังเลือกไฟล์",

    "press": "KEYBOARD / กำลังกดแป้นพิมพ์",

    "type": "TYPE / กำลังพิมพ์",

    "press_sequentially": "TYPE / กำลังพิมพ์",

    "clear": "CLEAR / กำลังล้างข้อมูล",
}


def _wrap(original, action):

    @functools.wraps(original)
    def wrapped(self, *args, **kwargs):

        if kwargs.get("trial", False):

            return original(
                self, *args, **kwargs
            )

        label = ""

        try:

            label = self.evaluate(
                _JS,
                {
                    "action": action,
                    "duration": 6000
                },
                timeout=1500
            )

            if label:

                print(
                    f"[ACTION] {action}: {label}",
                    flush=True
                )

                time.sleep(0.8)

        except Exception:

            pass

        started = time.perf_counter()

        try:

            result = original(
                self,
                *args,
                **kwargs
            )

        except Exception:

            print(
                f"[ACTION ERROR] {action}: {label}",
                flush=True
            )

            raise

        elapsed = time.perf_counter() - started

        if label:

            print(
                f"[ACTION DONE] {label} "
                f"({elapsed:.2f} sec)",
                flush=True
            )

        return result

    return wrapped


def pytest_configure(config):

    if os.getenv("QA_VISUAL", "1") == "0":

        return

    for name, action in _ACTIONS.items():

        original = getattr(
            Locator,
            name,
            None
        )

        if (
            original is not None
            and name not in _originals
        ):

            _originals[name] = original

            setattr(
                Locator,
                name,
                _wrap(original, action)
            )

    print(
        "\n[VISUAL HIGHLIGHT] ENABLED",
        flush=True
    )


def pytest_unconfigure(config):

    for name, original in _originals.items():

        setattr(
            Locator,
            name,
            original
        )

    _originals.clear()