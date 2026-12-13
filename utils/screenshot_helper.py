# ==========================================
# EXPOPASS STAFF PORTAL
# SCREENSHOT PRIVACY
# ==========================================

import functools
import os
import uuid

from playwright.sync_api import Page

_original = None

# Inspect current DOM values, not the HTML "value" attribute.
# Empty fields and placeholders are never masked.
# No data is changed or submitted to the website.
_MARK = r"""
({marker, known}) => {
    const visible = el => {
        const rect = el.getBoundingClientRect();
        const style = getComputedStyle(el);
        return rect.width > 0 && rect.height > 0 &&
            style.display !== 'none' && style.visibility !== 'hidden' &&
            style.opacity !== '0';
    };

    const normalize = text => String(text || '').trim();
    const phone = /(?:mobile|phone|telephone|tel(?:no|number)?\b|เบอร์โทร|หมายเลขโทรศัพท์|โทรศัพท์)/i;
    const citizen = /(?:citizen[\s_-]*(?:id|no|number)|national[\s_-]*id|identification[\s_-]*(?:no|number)|id[\s_-]*card|เลข(?:ที่)?บัตรประชาชน|เลขประจำตัวประชาชน)/i;
    const otp = /(?:\botp\b|one[\s_-]*time[\s_-]*code)/i;
    const format = value => String(value).replace(/[\s().-]/g, '');

    const knownMatch = value => {
        const text = normalize(value);
        if (!text) return false;
        return known.some(secret => {
            if (format(text) === secret) return true;
            // Match full values only (not a substring of another number).
            const pattern = secret.split('').join('[\\s().-]*');
            return new RegExp('(?:^|[^0-9])' + pattern + '(?:$|[^0-9])').test(text);
        });
    };

    const mark = el => {
        if (visible(el)) el.setAttribute(marker, '');
    };

    // Handle form controls, including disabled and readonly fields.
    for (const el of document.querySelectorAll('input, textarea')) {
        const value = normalize(el.value);
        if (!value || !visible(el)) continue;
        const type = (el.getAttribute('type') || '').toLowerCase();
        if (['hidden', 'checkbox', 'radio', 'file', 'button', 'submit', 'reset'].includes(type)) continue;

        const labels = Array.from(el.labels || []).map(x => x.textContent);
        const labelledBy = (el.getAttribute('aria-labelledby') || '')
            .split(/\s+/).filter(Boolean)
            .map(id => document.getElementById(id)?.textContent || '');
        const identity = [
            el.name, el.id, el.getAttribute('aria-label'),
            el.getAttribute('autocomplete'), el.getAttribute('placeholder'),
            ...labels, ...labelledBy
        ].filter(Boolean).join(' ');
        const dialog = el.closest('[role="dialog"], dialog');
        const otpDialog = dialog && (
            otp.test(dialog.getAttribute('aria-label') || '') ||
            /Mobile Phone Verification/i.test(dialog.textContent || '')
        );
        const otpDigit = el.maxLength === 1 && (otpDialog || otp.test(identity));

        if (type === 'tel' || phone.test(identity) || citizen.test(identity) ||
            otp.test(identity) || otpDigit) {
            mark(el);
        } else if (knownMatch(value)) {
            // A readonly profile field may lack a name or label.
            // Do not mask explicitly identified unrelated fields.
            if (!/(?:email|bank|account|nickname|lineid|ชื่อเล่น|บัญชีธนาคาร)/i.test(identity)) {
                mark(el);
            }
        }
    }

    // Mask QA numbers rendered as text (e.g. account/profile details),
    // without hiding their surrounding labels or entire panels.
    const walker = document.createTreeWalker(
        document.body || document.documentElement,
        NodeFilter.SHOW_TEXT
    );

    while (walker.nextNode()) {
        const node = walker.currentNode;
        const el = node.parentElement;
        if (!el || el.closest('script, style, noscript, textarea, select, option, svg')) continue;
        if (!knownMatch(node.nodeValue) || !visible(el)) continue;
        if (el.matches('body, html')) continue;
        // Avoid masking a large container when it has unrelated child elements.
        if (el.childElementCount === 0) mark(el);
    }
}
"""

_CLEAR = r"""
marker => {
    for (const el of document.querySelectorAll('[' + marker + ']')) {
        el.removeAttribute(marker);
    }
}
"""

def _known_values():
    values = set()
    for key in (
        "QA_MOBILE", "QA_REGISTER_MOBILE",
        "QA_OTP", "QA_REGISTER_OTP",
        "QA_CITIZEN_ID", "QA_REGISTER_CITIZEN_ID"
    ):
        value = os.getenv(key, "").strip()
        if value.isascii() and value.isdigit() and len(value) in (6, 10, 13):
            values.add(value)
    # Also cover +66 / 66 formatted versions of configured Thai mobiles.
    for value in tuple(values):
        if len(value) == 10 and value.startswith("0"):
            values.add("66" + value[1:])
    return sorted(values)


def _wrap(original):

    @functools.wraps(original)
    def screenshot(self, *args, **kwargs):
        # Override older blanket mask lists with current-value privacy masks.
        marker = "data-qa-private-" + uuid.uuid4().hex
        marked_frames = []
        masks = []

        try:
            for frame in list(self.frames):
                if frame.is_detached():
                    continue
                marked_frames.append(frame)
                frame.evaluate(_MARK, {
                    "marker": marker,
                    "known": _known_values()
                })
                masks.append(frame.locator(f"[{marker}]"))

            kwargs["mask"] = masks
            kwargs["mask_color"] = "#000000"
            # Capture the full document, including the footer if it exists.
            kwargs["full_page"] = True
            kwargs["scale"] = "css"

            return original(self, *args, **kwargs)

        finally:
            # On inspection failure, don't fall back to an unmasked image.
            # Remove temporary markers after screenshot or error.
            for frame in marked_frames:
                try:
                    if not frame.is_detached():
                        frame.evaluate(_CLEAR, marker)
                except Exception:
                    pass

    return screenshot


def pytest_configure(config):
    global _original

    if _original is not None:
        return

    _original = Page.screenshot
    Page.screenshot = _wrap(_original)

    print(
        "[SCREENSHOT PRIVACY] Mask filled phone, OTP and citizen ID only",
        flush=True
    )


def pytest_unconfigure(config):
    global _original

    if _original is not None:
        Page.screenshot = _original
        _original = None
