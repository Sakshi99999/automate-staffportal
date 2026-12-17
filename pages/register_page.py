import os
import time
import json
import re

from io import BytesIO
from pathlib import Path
from contextlib import contextmanager
from urllib.parse import urlsplit

from playwright.sync_api import (
    Page,
    expect,
    TimeoutError as PlaywrightTimeoutError
)

from utils.step_tracker import record_case


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "test_data"
SCREENSHOT_DIR = ROOT_DIR / "screenshots"

SCREENSHOT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


class RegisterPage:

    # ==========================================
    # INITIALIZATION
    # ==========================================

    def __init__(self, page: Page):

        self.page = page

        self.data = json.loads(
            (DATA_DIR / "register_data.json").read_text(
                encoding="utf-8-sig"
            )
        )

        self.data.update({
            "firstNameTh": "พิมพ์ฟ้า",
            "lastNameTh": "สายดาว",
            "firstNameEn": "PIMFA",
            "lastNameEn": "SAIDAO",
            "nickname": "มาการอง",
            "addressNo": "99/99 ถนนสายรุ้ง",
            "workExperience": (
                "ดูแลผู้เข้าร่วมงานและประสานงานกิจกรรม"
            ),
        })

        self.upload_results = {}

        self.consent = page.locator("#consent")

        self.submit_button = page.get_by_role(
            "button",
            name="Submit",
            exact=True
        )

        self.confirm_popup = page.get_by_text(
            "ยืนยันการส่งใบสมัคร?",
            exact=True
        )

        self.confirm_button = page.get_by_role(
            "button",
            name="ยืนยันการส่ง",
            exact=True
        )

    # ==========================================
    # TEST CASE CHECKPOINT
    # ==========================================

    @contextmanager
    def checkpoint(self, case_id, description):

        try:

            yield

        except Exception as error:

            self.safe_screenshot(
                f"{case_id}-failed.png"
            )

            record_case(
                case_id,
                "FAIL",
                f"{description} ไม่สำเร็จ "
                f"({type(error).__name__})"
            )

            raise

        else:

            self.safe_screenshot(
                f"{case_id}-passed.png"
            )

            record_case(
                case_id,
                "PASS",
                description
            )

    def run_negative(
        self,
        case_id,
        action,
        description
    ):

        try:

            action()

        except (
            AssertionError,
            PlaywrightTimeoutError
        ) as error:

            self.safe_screenshot(
                f"{case_id}-failed.png"
            )

            record_case(
                case_id,
                "FAIL",
                "ไม่พบหลักฐานการปฏิเสธข้อมูล "
                "ตามผลลัพธ์ที่คาดหวัง "
                f"({type(error).__name__})"
            )

            return False

        else:

            self.safe_screenshot(
                f"{case_id}-passed.png"
            )

            record_case(
                case_id,
                "PASS",
                description
            )

            return True

    # ==========================================
    # COMMON FUNCTIONS
    # ==========================================

    def field(self, name):

        return self.page.locator(
            f'[name="{name}"]'
        )

    def focus_field(self, locator):

        locator.wait_for(
            state="visible",
            timeout=15000
        )

        locator.scroll_into_view_if_needed()

    def click_visible(self, locator):

        self.focus_field(locator)

        locator.click()

        self.page.wait_for_timeout(300)

    def check_visible(self, locator):

        self.focus_field(locator)

        if not locator.is_checked():

            locator.check()

        expect(locator).to_be_checked()

        self.page.wait_for_timeout(300)

    def fill(self, name, value=None):

        if value is None:

            value = self.data[name]

        value = str(value)

        field = self.field(name)

        expect(field).to_be_visible(
            timeout=15000
        )

        expect(field).to_be_editable()

        self.focus_field(field)

        field.fill(value)

        expected_value = (
            value.upper()
            if name in [
                "firstNameEn",
                "lastNameEn"
            ]
            else value
        )

        expect(field).to_have_value(
            expected_value
        )

        self.page.wait_for_timeout(300)

        print(
            f"[OK] Field: {name}",
            flush=True
        )

    def select(self, name, value=None):

        if value is None:

            value = self.data[name]

        value = str(value)

        field = self.field(name)

        expect(field).to_be_visible(
            timeout=15000
        )

        expect(field).to_be_enabled()

        self.focus_field(field)

        field.select_option(
            value=value
        )

        expect(field).to_have_value(
            value
        )

        self.page.wait_for_timeout(300)

        print(
            f"[OK] Select: {name}",
            flush=True
        )

    # ==========================================
    # SCREENSHOT EVIDENCE
    # ==========================================

    def screenshot(
        self,
        filename,
        full_page=False
    ):

        self.page.screenshot(
            path=str(
                SCREENSHOT_DIR / filename
            ),
            full_page=full_page,
            mask=[
                self.page.locator(
                    'input:not([type="checkbox"])'
                ),
                self.page.locator(
                    "textarea"
                )
            ]
        )

    def safe_screenshot(
        self,
        filename,
        full_page=False
    ):

        try:

            self.screenshot(
                filename,
                full_page
            )

        except Exception as error:

            print(
                "[SCREENSHOT WARNING] "
                f"{type(error).__name__}",
                flush=True
            )

    # ==========================================
    # FIELD VALIDATION
    # ==========================================

    def get_field_validation(self, name):

        field = self.field(name)

        return field.evaluate(r"""
            el => {

                const errors = [];

                const visible = node => {

                    if (!node) return false;

                    const style =
                        getComputedStyle(node);

                    return (
                        node.getClientRects().length > 0 &&
                        style.visibility !== "hidden" &&
                        style.display !== "none"
                    );
                };

                const pattern =
                    /ไม่ถูกต้อง|ผิดพลาด|ถูกใช้|ซ้ำ|กรุณากรอก|กรุณาระบุ|ไม่ครบ|ไม่สามารถ|invalid|duplicate|already used|already registered|required/i;

                if (
                    el.validity &&
                    !el.validity.valid
                ) {

                    errors.push(
                        el.validationMessage ||
                        "Native validation error"
                    );
                }

                if (
                    el.getAttribute(
                        "aria-invalid"
                    ) === "true"
                ) {

                    errors.push(
                        "aria-invalid=true"
                    );
                }

                const ids = [
                    el.getAttribute(
                        "aria-describedby"
                    ),
                    el.getAttribute(
                        "aria-errormessage"
                    )
                ]
                .filter(Boolean)
                .join(" ")
                .split(/\s+/);

                for (const id of ids) {

                    if (!id) continue;

                    const node =
                        document.getElementById(id);

                    if (
                        visible(node) &&
                        pattern.test(
                            node.textContent || ""
                        )
                    ) {

                        errors.push(
                            node.textContent.trim()
                        );
                    }
                }

                return {
                    valid: errors.length === 0,
                    errors: errors,
                    valueMissing:
                        el.validity
                            ? el.validity.valueMissing
                            : false
                };
            }
        """)

    def verify_field_validation(self, name):

        field = self.field(name)

        expect(field).to_be_visible(
            timeout=15000
        )

        deadline = time.monotonic() + 10

        result = self.get_field_validation(name)

        while not result["valid"]:

            if time.monotonic() >= deadline:
                break

            self.page.wait_for_timeout(250)

            result = self.get_field_validation(name)

        if not result["valid"]:

            errors = " | ".join(result["errors"])

            print(
                f"[VALIDATION ERROR] {name}: {errors}",
                flush=True
            )

            self.focus_field(field)

            safe_name = re.sub(
                r"[^a-zA-Z0-9_-]",
                "_",
                name
            )

            self.safe_screenshot(
                f"REG-validation-{safe_name}-failed.png"
            )

            raise AssertionError(
                f"Validation failed: {name}: {errors}"
            )

        print(
            f"[VALIDATION OK] {name}",
            flush=True
        )


    def verify_fields_validation(
        self,
        names
    ):

        for name in names:

            self.verify_field_validation(
                name
            )

    def check_invalid_field(
        self,
        name,
        value
    ):

        field = self.field(name)

        self.focus_field(field)

        field.fill(str(value))

        field.press("Tab")

        deadline = time.monotonic() + 5

        while time.monotonic() < deadline:

            result = self.get_field_validation(
                name
            )

            if not result["valid"]:

                return result

            self.page.wait_for_timeout(250)

        raise AssertionError(
            f"No validation evidence: {name}"
        )

    def verify_field_rejected(
        self,
        name,
        value,
        message=None
    ):

        if message:

            field = self.field(name)

            self.focus_field(field)

            field.fill(str(value))

            field.press("Tab")

            return self.verify_upload_feedback(
                message
            )

        return self.check_invalid_field(
            name,
            value
        )

    def verify_required_field(self, name):

        field = self.field(name)

        self.focus_field(field)

        field.fill("")

        field.press("Tab")

        result = self.get_field_validation(
            name
        )

        assert (
            result["valueMissing"]
            or not result["valid"]
        ), "Required field validation not detected"

        return result

    # ==========================================
    # FILE UPLOAD
    # ==========================================

    def upload(self, locator, filename):

        path = DATA_DIR / filename

        assert path.is_file(), (
            f"Missing file: {filename}"
        )

        assert path.stat().st_size > 0, (
            f"Empty file: {filename}"
        )

        locator.wait_for(
            state="attached",
            timeout=15000
        )

        locator.evaluate("""
            element => {

                let target = element;

                while (
                    target &&
                    target.getBoundingClientRect().height === 0
                ) {

                    target = target.parentElement;
                }

                if (target) {

                    target.scrollIntoView({
                        behavior: "instant",
                        block: "center",
                        inline: "nearest"
                    });
                }
            }
        """)

        self.page.wait_for_timeout(600)

        print(
            f"[UPLOAD] Selecting {filename}",
            flush=True
        )

        upload_endpoint = os.getenv(
            "QA_UPLOAD_API_PATH",
            "/fileupload/uploadFile"
        ).strip()

        responses = []

        def observe_upload(response):

            response_path = urlsplit(
                response.url
            ).path

            if (
                response.request.method == "POST"
                and response_path == upload_endpoint
            ):

                responses.append(response)

        self.page.on(
            "response",
            observe_upload
        )

        started = time.perf_counter()

        try:

            locator.set_input_files(
                str(path)
            )

            elapsed = (
                time.perf_counter() - started
            )

            print(
                f"[UPLOAD ACTION DONE] {filename} "
                f"({elapsed:.2f} sec)",
                flush=True
            )

            self.page.wait_for_timeout(800)

            deadline = (
                time.monotonic() + 5
            )

            while (
                not responses
                and time.monotonic() < deadline
            ):

                self.page.wait_for_timeout(250)

        finally:

            self.page.remove_listener(
                "response",
                observe_upload
            )

        selected_files = locator.evaluate("""
            el => Array.from(
                el.files || []
            ).map(file => ({
                name: file.name,
                size: file.size,
                type: file.type
            }))
        """)

        filename_visible = self.page.get_by_text(
            filename,
            exact=True
        ).filter(
            visible=True
        ).count() > 0

        statuses = [
            response.status
            for response in responses
        ]

        http_success = (
            bool(statuses)
            and all(
                200 <= status < 300
                for status in statuses
            )
        )

        api_rejected = False

        for response in responses:

            try:

                body = response.json()

                if isinstance(body, dict):

                    if body.get("success") is False:

                        api_rejected = True

                    if (
                        str(
                            body.get("status", "")
                        ).lower()
                        in ["error", "failed", "failure"]
                    ):

                        api_rejected = True

            except Exception:

                pass

        result = {
            "filename": filename,
            "selected": any(
                item["name"] == filename
                and item["size"] > 0
                for item in selected_files
            ),
            "filename_visible": filename_visible,
            "http_success": http_success,
            "http_statuses": statuses,
            "api_rejected": api_rejected
        }

        self.upload_results[filename] = result

        if (
            api_rejected
            or any(status >= 400 for status in statuses)
        ):

            raise AssertionError(
                "Upload request rejected"
            )

        print(
            f"[UPLOAD RESULT] {filename} | "
            f"Selected={result['selected']} | "
            f"Filename visible={filename_visible} | "
            f"HTTP success={http_success}",
            flush=True
        )

        return result

    def record_upload_result(
        self,
        case_id,
        result,
        description
    ):

        if (
            result["api_rejected"]
            or any(
                status >= 400
                for status in result["http_statuses"]
            )
        ):

            record_case(
                case_id,
                "FAIL",
                "ระบบปฏิเสธการอัปโหลดไฟล์"
            )

            self.safe_screenshot(
                f"{case_id}-failed.png"
            )

            return

        if (
            result["http_success"]
            and result["filename_visible"]
        ):

            record_case(
                case_id,
                "PASS",
                description
                + " ระบบแสดงชื่อไฟล์ "
                "และคำขออัปโหลดตอบกลับสำเร็จ"
            )

            self.safe_screenshot(
                f"{case_id}-passed.png"
            )

            return

        record_case(
            case_id,
            "FAIL",
            "ดำเนินการเลือกไฟล์แล้ว "
            "แต่ยังไม่พบหลักฐานยืนยัน"
            "การอัปโหลดสำเร็จครบถ้วน"
        )

        self.safe_screenshot(
            f"{case_id}-failed.png"
        )

    def upload_invalid_file(
        self,
        locator,
        filename,
        mime_type,
        content
    ):

        locator.wait_for(
            state="attached",
            timeout=15000
        )

        locator.set_input_files({
            "name": filename,
            "mimeType": mime_type,
            "buffer": content
        })

    def verify_upload_feedback(
        self,
        message
    ):

        feedback = self.page.get_by_text(
            message,
            exact=True
        ).filter(
            visible=True
        )

        expect(feedback).to_be_visible(
            timeout=15000
        )

        expect(feedback).to_have_text(message)

        return feedback.inner_text().strip()

    def check_rejected_upload(self, case_id, locator, message, filename, mime, content):
        # Compare only newly displayed feedback; static upload hints are not errors.
        if case_id == "REG-005":
            subject = r"ขนาด|ใหญ่|เกิน|size|large|limit|\bkb\b|\bmb\b"
        else:
            subject = r"ประเภท|นามสกุล|ชนิด|รูปแบบ|ไฟล์|file|type|format|extension|image|รูปภาพ"
        rejection = r"ไม่รองรับ|ไม่อนุญาต|ไม่ถูกต้อง|ไม่ได้|ต้องเป็น|กรุณา|เกิน|ใหญ่|ไม่เกิน|invalid|unsupported|not allowed|only|exceed|too large|must|failed|reject|error"
        def matches(value):
            value = " ".join(value.split())
            if message:
                return " ".join(message.split()) == value
            return bool(re.search(subject, value, re.I) and re.search(rejection, value, re.I))

        def visible_feedback():
            # Leaf text plus accessible alerts; avoid counting whole page text.
            return set(self.page.evaluate("""() => Array.from(document.querySelectorAll(
                'body *, [role="alert"], [aria-live]'
            )).filter(el => {
                if (!el.getClientRects().length || getComputedStyle(el).visibility === 'hidden') return false;
                return !el.children.length || el.matches('[role="alert"], [aria-live]');
            }).map(el => (el.innerText || el.textContent || '').trim())
              .filter(s => s && s.length <= 500)"""))

        before = visible_feedback()
        avatar_before = set(self.avatar_preview_state()) if case_id in ("REG-004", "REG-005") else None
        dialogs = []
        responses = []
        endpoint = os.getenv("QA_UPLOAD_API_PATH", "/fileupload/uploadFile").strip()
        def on_dialog(dialog):
            dialogs.append(dialog.message)
            dialog.dismiss()
        def on_response(response):
            if response.request.method == "POST" and urlsplit(response.url).path == endpoint:
                responses.append(response)
        self.page.on("dialog", on_dialog)
        self.page.on("response", on_response)
        try:
            self.upload_invalid_file(locator, filename, mime, content)
            deadline = time.monotonic() + 8
            feedback = []
            while time.monotonic() < deadline:
                feedback = [s for s in (visible_feedback() - before) if matches(s)]
                feedback += [s for s in dialogs if matches(s)]
                if feedback:
                    break
                self.page.wait_for_timeout(150)
            # Capture before clearing the invalid input. An uploaded/visible file
            # cannot be treated as rejected merely because an error was displayed.
            self.page.wait_for_timeout(300)
            visible_filename = self.page.get_by_text(filename, exact=True).filter(visible=True).count()
            accepted = False
            for response in responses:
                if 200 <= response.status < 300:
                    try:
                        body = response.json()
                    except Exception:
                        body = None
                    rejected = isinstance(body, dict) and (
                        body.get("success") is False
                        or str(body.get("status", "")).lower() in ("error", "failed", "failure")
                    )
                    if not rejected:
                        accepted = True
            preview_changed = avatar_before is not None and bool(
                set(self.avatar_preview_state()) - avatar_before
            )
            passed = bool(feedback) and not visible_filename and not accepted and not preview_changed
            self.safe_screenshot(f"{case_id}-{'passed' if passed else 'failed'}.png")
            if passed:
                record_case(case_id, "PASS", "พบข้อความปฏิเสธไฟล์: " + feedback[0][:250])
            else:
                record_case(case_id, "FAIL",
                            "ไม่พบหลักฐานการปฏิเสธไฟล์ครบตามเงื่อนไข "
                            f"(feedback={bool(feedback)}, visible_filename={bool(visible_filename)}, upload_accepted={accepted}, preview_changed={preview_changed})")
            return passed
        except (AssertionError, PlaywrightTimeoutError) as error:
            self.safe_screenshot(f"{case_id}-failed.png")
            record_case(case_id, "FAIL", f"ตรวจสอบการปฏิเสธไฟล์ไม่สำเร็จ ({type(error).__name__})")
            return False
        finally:
            self.page.remove_listener("dialog", on_dialog)
            self.page.remove_listener("response", on_response)
            # Clear only the file input; the subsequent positive upload replaces it.
            if locator.count() == 1:
                locator.set_input_files([], timeout=5000)

    # ==========================================
    # OPEN REGISTRATION
    # REG-001
    # ==========================================

    def open(self):

        print(
            "\n--- OPEN REGISTRATION ---"
        )

        register_button = self.page.get_by_role(
            "button",
            name="New Register",
            exact=True
        )

        self.click_visible(
            register_button
        )

        expect(
            self.field("firstNameTh")
        ).to_be_visible(
            timeout=15000
        )

        self.page.evaluate("""
            window.scrollTo({
                top: 0,
                behavior: "instant"
            })
        """)

        self.page.wait_for_timeout(600)

        print(
            "[OK] Registration page opened"
        )

    # ==========================================
    # REQUIRED FIELD
    # REG-002
    # ==========================================

    def verify_empty_required_fields(self):

        fields = [
            "firstNameTh",
            "lastNameTh",
            "firstNameEn",
            "lastNameEn",
            "citizenId",
            "email",
            "mobileNo"
        ]

        missing = []

        for name in fields:

            field = self.field(name)

            if not field.is_visible():

                continue

            result = self.get_field_validation(
                name
            )

            if result["valueMissing"]:

                missing.append(name)

        assert missing, (
            "No missing required fields detected"
        )

        print(
            "[VALIDATION] Required fields missing: "
            + ", ".join(missing),
            flush=True
        )

        return missing

    # ==========================================
    # PROFILE IMAGE
    # REG-003 / REG-004 / REG-005
    # ==========================================

    def avatar_preview_state(self):

        return self.page.locator(
            "#avatar"
        ).evaluate("""
            el => {

                const container =
                    el.parentElement?.parentElement;

                if (!container) return [];

                return Array.from(
                    container.querySelectorAll("img")
                )
                .filter(img =>
                    img.getClientRects().length > 0 &&
                    img.complete &&
                    img.naturalWidth > 0
                )
                .map(img =>
                    img.currentSrc || img.src
                );
            }
        """)

    def upload_profile(self):

        print(
            "\n--- STEP 01: PROFILE IMAGE ---"
        )

        self.page.evaluate("""
            window.scrollTo({
                top: 0,
                behavior: "instant"
            })
        """)

        self.page.wait_for_timeout(600)

        avatar = self.page.locator(
            "#avatar"
        )

        avatar.wait_for(
            state="attached",
            timeout=15000
        )

        previous_images = set(
            self.avatar_preview_state()
        )

        result = self.upload(
            avatar,
            self.data["files"]["avatar"]
        )

        selector = os.getenv(
            "QA_AVATAR_PREVIEW_SELECTOR",
            ""
        ).strip()

        preview_verified = False

        if selector:

            preview = self.page.locator(
                selector
            )

            expect(preview).to_be_visible(
                timeout=15000
            )

            expect(
                preview
            ).to_have_js_property(
                "complete",
                True
            )

            assert preview.evaluate("""
                el => el.naturalWidth > 0
            """)

            current_source = preview.evaluate("""
                el => el.currentSrc || el.src
            """)

            preview_verified = (
                bool(current_source)
                and current_source not in previous_images
            )

        else:

            deadline = (
                time.monotonic() + 5
            )

            while time.monotonic() < deadline:

                current_images = set(
                    self.avatar_preview_state()
                )

                changed = (
                    current_images - previous_images
                )

                if len(changed) == 1:

                    preview_verified = True

                    break

                self.page.wait_for_timeout(250)

        self.safe_screenshot(
            "REG-01-profile-image.png"
        )

        result["preview_verified"] = (
            preview_verified
        )

        return result

    def test_profile_image(self):

        avatar = self.page.locator(
            "#avatar"
        )

        # REG-004: Invalid image type

        self.check_rejected_upload(
            "REG-004",
            avatar,
            os.getenv(
                "QA_AVATAR_TYPE_ERROR",
                ""
            ).strip(),
            "qa-invalid.txt",
            "text/plain",
            b"QA test only"
        )

        # REG-005: Oversized image

        max_bytes = os.getenv(
            "QA_AVATAR_MAX_BYTES",
            ""
        ).strip()

        size_message = os.getenv(
            "QA_AVATAR_SIZE_ERROR",
            ""
        ).strip()

        if (
            max_bytes.isdigit()
            and 0 < int(max_bytes) <= 20_000_000
        ):

            from PIL import Image
            from PIL.PngImagePlugin import PngInfo

            image = BytesIO()

            metadata = PngInfo()

            metadata.add_text(
                "QA_TEST_PADDING",
                "X" * (int(max_bytes) + 1),
                zip=False
            )

            Image.new(
                "RGB",
                (64, 64),
                "white"
            ).save(
                image,
                format="PNG",
                pnginfo=metadata
            )

            content = image.getvalue()

            assert len(content) > int(
                max_bytes
            )

            self.check_rejected_upload(
                "REG-005",
                avatar,
                size_message,
                "qa-oversize.png",
                "image/png",
                content
            )

        else:

            record_case(
                "REG-005",
                "SKIP",
                "ยังไม่ได้กำหนดขนาดไฟล์สูงสุดที่ยืนยันแล้ว"
            )

        # REG-003: Valid profile image

        try:

            result = self.upload_profile()

        except Exception as error:

            record_case(
                "REG-003",
                "FAIL",
                "ไม่สามารถอัปโหลดรูปโปรไฟล์ "
                f"({type(error).__name__})"
            )

            self.safe_screenshot(
                "REG-003-failed.png"
            )

            raise

        if result["preview_verified"]:

            record_case(
                "REG-003",
                "PASS",
                "ระบบแสดงภาพตัวอย่างรูปโปรไฟล์"
                "ที่อัปโหลดใหม่ได้ถูกต้อง"
            )

            self.safe_screenshot(
                "REG-003-passed.png"
            )

        else:

            record_case(
                "REG-003",
                "FAIL",
                "เลือกไฟล์รูปโปรไฟล์แล้ว "
                "แต่ยังไม่สามารถยืนยัน"
                "องค์ประกอบแสดงภาพตัวอย่างได้"
            )

    # ==========================================
    # PERSONAL INFORMATION
    # REG-006 / REG-007
    # ==========================================

    def fill_personal(
        self,
        mobile,
        citizen_id,
        email=None
    ):

        print(
            "\n--- STEP 02: PERSONAL INFORMATION ---"
        )

        self.select("title")

        for name in [
            "firstNameTh",
            "lastNameTh",
            "firstNameEn",
            "lastNameEn",
            "nickname"
        ]:

            self.fill(name)

        self.fill(
            "citizenId",
            citizen_id
        )

        self.select("gender")

        self.fill("birthDate")

        email = (
            email
            or os.getenv(
                "QA_REGISTER_EMAIL",
                ""
            ).strip()
            or os.getenv(
                "QA_EMAIL",
                ""
            ).strip()
            or self.data["email"]
        )

        self.fill(
            "email",
            email
        )

        self.fill(
            "mobileNo",
            mobile
        )

        line_id = os.getenv(
            "QA_REGISTER_LINE_ID",
            ""
        ).strip()

        if not line_id:

            line_id = (
                f"qa.staff.{mobile[-4:]}"
            )

        self.fill(
            "lineId",
            line_id
        )

        self.field(
            "lineId"
        ).press("Tab")

        self.safe_screenshot(
            "REG-02-personal-information.png"
        )

        print(
            "[OK] Personal information completed"
        )

    # ==========================================
    # ADDRESS INFORMATION
    # REG-009
    # ==========================================

    def fill_address(self):

        print(
            "\n--- STEP 03: ADDRESS INFORMATION ---"
        )

        self.fill("addressNo")

        self.fill("subdistrict")

        district = re.sub(
            r"^(?:เขต|อำเภอ)\s*",
            "",
            str(
                self.data["district"]
            ).strip()
        )

        subdistrict = re.sub(
            r"^(?:แขวง|ตำบล)\s*",
            "",
            str(
                self.data["subdistrict"]
            ).strip()
        )

        suggestion = self.page.get_by_text(
            re.compile(
                re.escape(subdistrict)
                + r".*"
                + re.escape(district)
            )
        ).filter(
            visible=True
        )

        expect(
            suggestion.last
        ).to_be_visible(
            timeout=15000
        )

        self.click_visible(
            suggestion.last
        )

        expect(
            self.field("subdistrict")
        ).to_have_value(
            re.compile(
                r"^(?:แขวง|ตำบล)?\s*"
                + re.escape(subdistrict)
                + r"$"
            )
        )

        expect(
            self.field("district")
        ).to_have_value(
            re.compile(
                r"^(?:เขต|อำเภอ)?\s*"
                + re.escape(district)
                + r"$"
            )
        )

        expect(
            self.field("zipCode")
        ).to_have_value(
            str(
                self.data["zipCode"]
            )
        )

        expect(
            self.field(
                "province"
            ).locator(
                "option:checked"
            )
        ).to_contain_text(
            str(
                self.data["province"]
            )
        )

        self.test_current_address()

        self.safe_screenshot(
            "REG-03-address-information.png"
        )

        print(
            "[OK] Address completed"
        )

    # ==========================================
    # CURRENT ADDRESS
    # REG-010 / REG-011
    # ==========================================

    def test_current_address(self):

        print(
            "\n--- TEST CURRENT ADDRESS ---"
        )

        same = self.page.get_by_role(
            "checkbox",
            name="ที่อยู่เดียวกับบัตรประชาชน",
            exact=True
        )

        different = self.page.get_by_role(
            "checkbox",
            name="ที่อยู่คนละที่กับบัตรประชาชน",
            exact=True
        )

        current = self.page.get_by_role(
            "group",
            name="รายละเอียดที่อยู่ปัจจุบัน",
            exact=True
        )

        with self.checkpoint(
            "REG-010",
            'ระบบแสดงสถานะการเลือกที่อยู่เดียวกับบัตรประชาชน และซ่อนส่วนกรอกรายละเอียดที่อยู่ปัจจุบันเพิ่มเติม'
        ):

            self.check_visible(same)

            expect(
                different
            ).not_to_be_checked()

            expect(
                current
            ).to_be_hidden()

            self.safe_screenshot(
                "REG-address-same.png"
            )

        with self.checkpoint(
            "REG-011",
            'ระบบแสดงส่วนกรอกข้อมูลที่อยู่ปัจจุบัน และสามารถระบุรายละเอียดที่อยู่ ตำบลหรือแขวง อำเภอหรือเขต จังหวัด และรหัสไปรษณีย์ได้ตรงตามข้อมูลทดสอบ'
        ):

            self.check_visible(different)

            expect(
                same
            ).not_to_be_checked()

            expect(
                current
            ).to_be_visible(
                timeout=15000
            )

            address = current.get_by_role(
                "textbox"
            ).nth(0)

            subdistrict = current.get_by_placeholder(
                "พิมพ์ชื่อตำบลอย่างน้อย 2 ตัวอักษร",
                exact=True
            )

            district = current.get_by_role(
                "textbox"
            ).nth(2)

            province = current.get_by_role(
                "combobox",
                name="Province / จังหวัด (ปัจจุบัน)",
                exact=True
            )

            zipcode = current.get_by_role(
                "textbox"
            ).nth(3)

            self.focus_field(address)

            address.fill(
                "88/88 ถนนสายดาว"
            )

            expect(
                address
            ).to_have_value(
                "88/88 ถนนสายดาว"
            )

            self.focus_field(subdistrict)

            subdistrict.fill(
                "ลาดยาว"
            )

            suggestion = self.page.get_by_text(
                re.compile(
                    r"ลาดยาว.*จตุจักร"
                )
            ).filter(
                visible=True
            )

            expect(
                suggestion.last
            ).to_be_visible(
                timeout=15000
            )

            self.click_visible(
                suggestion.last
            )

            expect(
                subdistrict
            ).to_have_value(
                re.compile(
                    r"^(?:แขวง)?\s*ลาดยาว$"
                )
            )

            expect(
                district
            ).to_have_value(
                re.compile(
                    r"^(?:เขต)?\s*จตุจักร$"
                )
            )

            expect(
                province.locator(
                    "option:checked"
                )
            ).to_contain_text(
                "กรุงเทพมหานคร"
            )

            expect(
                zipcode
            ).to_have_value(
                "10900"
            )

            self.safe_screenshot(
                "REG-address-different.png"
            )

        # Restore original address selection

        self.check_visible(same)

        expect(
            different
        ).not_to_be_checked()

        expect(
            current
        ).to_be_hidden()

        self.safe_screenshot(
            "REG-address-switch-back.png"
        )

    # ==========================================
    # EDUCATION INFORMATION
    # REG-012
    # ==========================================

    def fill_education(self):

        print(
            "\n--- STEP 04: EDUCATION INFORMATION ---"
        )

        self.select("status")

        self.select("level")

        self.fill(
            "institutionName"
        )

        self.field(
            "institutionName"
        ).press("Tab")

        self.safe_screenshot(
            "REG-04-education-information.png"
        )

        print(
            "[OK] Education completed"
        )

    # ==========================================
    # BANK INFORMATION
    # REG-008 / REG-013 / REG-014
    # ==========================================

    def fill_bank(
        self,
        account_no
    ):

        print(
            "\n--- STEP 05: BANK INFORMATION ---"
        )

        account_no = (
            str(
                account_no or ""
            ).strip()
            or os.getenv(
                "QA_REGISTER_BANK_ACCOUNT",
                ""
            ).strip()
        )

        assert re.fullmatch(
            r"[0-9]{10}",
            account_no
        ), "QA bank account must contain 10 digits"

        assert account_no != "1234567890", (
            "Configure an unused approved QA bank account"
        )

        bank_name = self.field(
            "bankName"
        )

        expect(
            bank_name
        ).to_be_visible(
            timeout=15000
        )

        self.focus_field(
            bank_name
        )

        account = self.field(
            "accountNo"
        )

        expect(
            account
        ).to_be_editable()

        self.focus_field(
            account
        )

        account.fill(
            account_no
        )

        account.press("Tab")

        expect(
            account
        ).to_have_value(
            account_no
        )

        self.page.wait_for_timeout(2000)

        self.validate_bank()

        self.safe_screenshot(
            "REG-05-bank-information.png"
        )

        print(
            "[OK] Bank account entered"
        )

    def validate_bank(self):

        duplicate = self.page.get_by_text(
            "เลขที่บัญชีนี้ถูกใช้ลงทะเบียนแล้ว",
            exact=True
        )

        try:

            expect(
                duplicate
            ).not_to_be_visible(
                timeout=10000
            )

            self.verify_field_validation(
                "accountNo"
            )

        except Exception:

            self.focus_field(
                self.field("accountNo")
            )

            self.safe_screenshot(
                "registration-bank-invalid.png"
            )

            raise

    def verify_duplicate_bank(self):

        return self.verify_upload_feedback(
            "เลขที่บัญชีนี้ถูกใช้ลงทะเบียนแล้ว"
        )

    def test_duplicate_bank(
        self,
        account_no
    ):

        duplicate_bank = os.getenv(
            "QA_DUPLICATE_BANK_ACCOUNT",
            ""
        ).strip()

        if (
            not re.fullmatch(
                r"[0-9]{10}",
                duplicate_bank
            )
            or duplicate_bank == str(account_no)
        ):

            record_case(
                "REG-008",
                "SKIP",
                "ยังไม่มีเลขบัญชี QA ที่ยืนยันว่า"
                "เคยลงทะเบียนในระบบแล้ว"
            )

            return

        def action():

            field = self.field(
                "accountNo"
            )

            self.focus_field(field)

            expect(self.page.get_by_text("เลขที่บัญชีนี้ถูกใช้ลงทะเบียนแล้ว", exact=True)).not_to_be_visible()

            field.fill(
                duplicate_bank
            )
            expect(field).to_have_value(duplicate_bank)

            field.press("Tab")

            self.verify_duplicate_bank()

        self.run_negative(
            "REG-008",
            action,
            'ระบบสามารถตรวจพบข้อมูลซ้ำ เช่น หมายเลขบัญชีธนาคารที่เคยใช้ลงทะเบียนในระบบ และแสดงข้อความแจ้งเตือนเพื่อป้องกันการใช้ข้อมูลซ้ำ'
        )

    # ==========================================
    # DOCUMENT UPLOAD
    # REG-015 / REG-016 / REG-018 / REG-019
    # ==========================================

    def document_input(self, index):

        return self.page.locator(
            'input[type="file"]:not(#avatar)'
        ).nth(index)

    def upload_resume(self):

        return self.upload(
            self.document_input(0),
            self.data["files"]["resume"]
        )

    def upload_half_body(self):

        return self.upload(
            self.document_input(1),
            self.data["files"]["halfBody"]
        )

    def upload_language_certificate(self):

        return self.upload(
            self.document_input(2),
            self.data["files"]["languageCertificate"]
        )

    def upload_documents(self):

        print(
            "\n--- STEP 06: DOCUMENT UPLOAD ---"
        )

        try:

            resume = self.upload_resume()

        except Exception:

            record_case(
                "REG-015",
                "FAIL",
                "ไม่สามารถอัปโหลดเอกสาร Resume"
            )

            self.safe_screenshot(
                "REG-015-failed.png"
            )

            raise

        self.record_upload_result(
            "REG-015",
            resume,
            "เลือกเอกสาร Resume ได้ถูกต้อง"
        )

        try:

            half_body = self.upload_half_body()

        except Exception:

            record_case(
                "REG-016",
                "FAIL",
                "ไม่สามารถอัปโหลดรูปถ่ายครึ่งตัว"
            )

            self.safe_screenshot(
                "REG-016-failed.png"
            )

            raise

        self.record_upload_result(
            "REG-016",
            half_body,
            "เลือกไฟล์รูปถ่ายครึ่งตัวได้ถูกต้อง"
        )

        self.safe_screenshot(
            "REG-06-document-upload.png"
        )

        print(
            "[OK] Document upload actions completed"
        )

    # ==========================================
    # LANGUAGE AND WORK EXPERIENCE
    # REG-017 / REG-018
    # ==========================================

    def fill_language(
        self,
        upload_certificate=True
    ):

        print(
            "\n--- STEP 07: LANGUAGE AND EXPERIENCE ---"
        )

        self.select(
            "englishLevel"
        )

        self.select(
            "mbtiType"
        )

        self.fill(
            "workExperience"
        )

        language_checkbox = self.page.get_by_role(
            "checkbox",
            name=(
                "มีผลการทดสอบหรือใบรับรอง"
                "ความสามารถทางภาษา"
            ),
            exact=True
        )

        expect(
            language_checkbox
        ).to_be_visible(
            timeout=15000
        )

        self.check_visible(
            language_checkbox
        )

        self.fill(
            "languageTestName-english",
            self.data["languageTestName"]
        )

        self.select(
            "languageName-english",
            self.data["languageName"]
        )

        self.fill(
            "languageScore-english",
            self.data["languageScore"]
        )

        self.field(
            "languageScore-english"
        ).press("Tab")

        if upload_certificate:

            try:

                result = (
                    self.upload_language_certificate()
                )

            except Exception:

                record_case(
                    "REG-018",
                    "FAIL",
                    "ไม่สามารถอัปโหลดเอกสาร"
                    "รับรองความสามารถทางภาษา"
                )

                self.safe_screenshot(
                    "REG-018-failed.png"
                )

                raise

            self.record_upload_result(
                "REG-018",
                result,
                "เลือกเอกสารรับรอง"
                "ความสามารถทางภาษาได้ถูกต้อง"
            )

        self.safe_screenshot(
            "REG-07-language-information.png"
        )

        print(
            "[OK] Language information completed"
        )

    # ==========================================
    # FORM VALIDATION
    # ==========================================

    def validate_form(self):

        print(
            "\n--- STEP 08: FORM VALIDATION ---"
        )

        self.validate_bank()

        invalid_fields = self.page.locator(
            '[aria-invalid="true"]:visible'
        )

        invalid_count = invalid_fields.count()

        if invalid_count > 0:

            fields = invalid_fields.evaluate_all("""
                elements => elements.map(
                    el => ({
                        name:
                            el.name ||
                            el.id ||
                            el.tagName
                    })
                )
            """)

            for index in range(
                invalid_count
            ):

                invalid_field = (
                    invalid_fields.nth(index)
                )

                field_name = fields[index]["name"]

                self.focus_field(
                    invalid_field
                )

                safe_name = re.sub(
                    r"[^a-zA-Z0-9_-]",
                    "_",
                    field_name
                )

                self.safe_screenshot(
                    f"registration-invalid-{safe_name}.png"
                )

                print(
                    f"[VALIDATION ERROR] {field_name}",
                    flush=True
                )

            raise AssertionError(
                f"Invalid fields detected: {fields}"
            )

        print(
            "[OK] No visible aria-invalid fields"
        )

    # ==========================================
    # PDPA VALIDATION
    # REG-020
    # ==========================================

    def verify_consent_unchecked(self):

        expect(
            self.consent
        ).not_to_be_checked()

    def verify_consent_checked(self):

        expect(
            self.consent
        ).to_be_checked()

    def verify_submit_disabled(self):

        expect(
            self.submit_button
        ).to_be_disabled()

    def close_confirmation_without_submit(self):

        if not self.confirm_popup.is_visible():

            return

        dialog = self.page.get_by_role(
            "dialog"
        ).filter(
            has_text="ยืนยันการส่งใบสมัคร?"
        )

        cancel_pattern = re.compile(
            r"^(ยกเลิก|Cancel|ปิด|Close)$",
            re.IGNORECASE
        )

        if dialog.count() == 1:

            cancel = dialog.get_by_role(
                "button",
                name=cancel_pattern
            ).filter(
                visible=True
            )

        else:

            cancel = self.page.get_by_role(
                "button",
                name=cancel_pattern
            ).filter(
                visible=True
            )

        if cancel.count() == 1:

            cancel.click()

        else:

            raise RuntimeError(
                "Cannot safely close registration "
                "confirmation dialog"
            )

        expect(
            self.confirm_popup
        ).not_to_be_visible(
            timeout=10000
        )

    def verify_submit_blocked_by_pdpa(self):

        self.verify_consent_unchecked()

        expect(
            self.submit_button
        ).to_be_visible()

        if self.submit_button.is_disabled():

            return (
                "ระบบปิดปุ่ม Submit "
                "ขณะที่ยังไม่ยอมรับ PDPA"
            )

        expected_message = os.getenv(
            "QA_PDPA_REQUIRED_MESSAGE",
            ""
        ).strip()

        def visible_pdpa_warnings():
            return set(self.page.evaluate(r"""() => Array.from(document.querySelectorAll('body *'))
                .filter(el => !el.children.length && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden')
                .map(el => (el.innerText || el.textContent || '').trim())
                .filter(s => s.length <= 300 && /(?:กรุณา|โปรด|ต้อง|please|required|must)/i.test(s) && /(?:ยอมรับ|ยินยอม|PDPA|consent|accept)/i.test(s))"""))

        before = visible_pdpa_warnings()
        # Only click initial Submit.
        # Never click Confirm registration here.

        self.click_visible(
            self.submit_button
        )

        deadline = time.monotonic() + 5
        warnings = set()
        while time.monotonic() < deadline:
            warnings.update(visible_pdpa_warnings() - before)
            if self.confirm_popup.is_visible():
                break
            self.page.wait_for_timeout(150)

        if expected_message:

            message = self.page.get_by_text(
                expected_message,
                exact=True
            ).filter(
                visible=True
            )

            expect(
                message.or_(
                    self.confirm_popup
                ).first
            ).to_be_visible(
                timeout=10000
            )

        if self.confirm_popup.is_visible():

            self.safe_screenshot(
                "REG-020-confirmation-opened.png"
            )

            self.close_confirmation_without_submit()

            raise AssertionError(
                "Confirmation opened without PDPA consent"
            )

        if expected_message:

            actual_message = self.verify_upload_feedback(
                expected_message
            )

            self.verify_consent_unchecked()
            expect(self.confirm_popup).not_to_be_visible()
            expect(self.page.get_by_role("heading", name="Mobile Phone Verification", exact=True)).not_to_be_visible()

            return (
                f"ระบบแสดงข้อความแจ้งเตือน: {actual_message} "
                "และไม่แสดงหน้าต่างยืนยันการส่งใบสมัคร"
            )

        native_missing = self.consent.evaluate("""
            el => Boolean(
                el.validity &&
                el.validity.valueMissing
            )
        """)

        aria_invalid = (
            self.consent.get_attribute(
                "aria-invalid"
            ) == "true"
        )

        assert (
            native_missing
            or aria_invalid
            or bool(warnings)
        ), "PDPA rejection evidence not detected"

        expect(
            self.confirm_popup
        ).not_to_be_visible()

        self.verify_consent_unchecked()
        expect(self.page.get_by_role("heading", name="Mobile Phone Verification", exact=True)).not_to_be_visible()

        if warnings:
            return "ระบบแสดงข้อความแจ้งเตือน: " + sorted(warnings)[0] + " และไม่แสดงหน้าต่างยืนยันการส่งใบสมัคร"

        return (
            "ระบบตรวจพบว่ายังไม่ยอมรับ PDPA "
            "และไม่แสดงหน้าต่างยืนยันการส่ง"
        )

    # ==========================================
    # PDPA CONSENT
    # REG-021
    # ==========================================

    def accept_pdpa(self):

        print(
            "\n--- STEP 09: PDPA CONSENT ---"
        )

        self.validate_form()

        consent = self.consent

        pdpa_popup = self.page.get_by_text(
            "ข้อความยินยอมการใช้ข้อมูลส่วนบุคคล (PDPA)",
            exact=True
        )

        accept_button = self.page.get_by_role(
            "button",
            name="ยอมรับ",
            exact=True
        )

        try:

            expect(
                consent
            ).to_be_visible(
                timeout=15000
            )

            expect(
                consent
            ).to_be_enabled()

            if not pdpa_popup.is_visible():

                if not consent.is_checked():

                    self.click_visible(
                        consent
                    )

                    expect(
                        pdpa_popup
                    ).to_be_visible(
                        timeout=15000
                    )

            if pdpa_popup.is_visible():

                self.safe_screenshot(
                    "PDPA-popup.png"
                )

                expect(
                    accept_button
                ).to_be_visible(
                    timeout=15000
                )

                expect(
                    accept_button
                ).to_be_enabled()

                self.click_visible(
                    accept_button
                )

                expect(
                    pdpa_popup
                ).not_to_be_visible(
                    timeout=15000
                )

            self.focus_field(
                consent
            )

            self.verify_consent_checked()

            self.safe_screenshot(
                "PDPA-accepted.png"
            )

            print(
                "[OK] PDPA accepted successfully"
            )

        except Exception:

            self.safe_screenshot(
                "PDPA-failed.png"
            )

            raise

    # ==========================================
    # COMPLETE REGISTRATION FORM
    # ==========================================

    def fill_all(
        self,
        mobile,
        citizen_id,
        account_no,
        email=None
    ):

        print("\n" + "=" * 60)

        print(
            "START REGISTRATION AUTOMATION"
        )

        print("=" * 60)

        # ======================================
        # REG-001: OPEN REGISTRATION
        # ======================================

        with self.checkpoint(
            "REG-001",
            "ระบบแสดงหน้าลงทะเบียน"
            "และช่องกรอกข้อมูลได้ถูกต้อง"
        ):

            expect(
                self.field("firstNameTh")
            ).to_be_visible(
                timeout=15000
            )

        # ======================================
        # REG-002: REQUIRED FIELDS
        # ======================================

        self.run_negative(
            "REG-002",
            self.verify_empty_required_fields,
            'ระบบสามารถตรวจพบช่องข้อมูลจำเป็น ที่ยังไม่ได้ระบุค่า และแสดงสถานะการตรวจสอบข้อมูลตามเงื่อนไข'
        )

        # ======================================
        # REG-003 / REG-004 / REG-005
        # PROFILE IMAGE
        # ======================================

        self.test_profile_image()

        # ======================================
        # REG-007: INVALID PERSONAL INFORMATION
        # ======================================

        self.run_negative(
            "REG-007",
            lambda: self.check_invalid_field(
                "email",
                "invalid-email"
            ),
            'ระบบตรวจพบข้อมูลที่ไม่ตรงตามรูปแบบ เช่น อีเมลที่ไม่ถูกต้อง และแสดงสถานะหรือข้อความแจ้งเตือนข้อผิดพลาดของช่องข้อมูล'
        )

        # ======================================
        # REG-006: VALID PERSONAL INFORMATION
        # ======================================

        with self.checkpoint(
            "REG-006",
            'ระบบสามารถรับข้อมูลส่วนบุคคลตามรูปแบบที่กำหนด ค่าที่แสดงตรงกับข้อมูลทดสอบ และไม่พบข้อผิดพลาดในช่องข้อมูลที่ดำเนินการตรวจสอบ'
        ):

            self.fill_personal(
                mobile,
                citizen_id,
                email=email
            )

            self.verify_fields_validation([
                "title",
                "firstNameTh",
                "lastNameTh",
                "firstNameEn",
                "lastNameEn",
                "nickname",
                "citizenId",
                "gender",
                "birthDate",
                "email",
                "mobileNo",
                "lineId"
            ])

        # ======================================
        # REG-009 / REG-010 / REG-011
        # ADDRESS INFORMATION
        # ======================================

        with self.checkpoint(
            "REG-009",
            "ระบบแสดงตำบล อำเภอ จังหวัด "
            "และรหัสไปรษณีย์ตรงกับข้อมูลที่เลือก"
        ):

            self.fill_address()

            self.verify_fields_validation([
                "addressNo",
                "subdistrict",
                "district",
                "province",
                "zipCode"
            ])

        # ======================================
        # REG-012: EDUCATION INFORMATION
        # ======================================

        with self.checkpoint(
            "REG-012",
            'ระบบสามารถรับข้อมูลสถานะการศึกษา ระดับการศึกษา และชื่อสถานศึกษา ได้ตรงตามข้อมูลทดสอบ โดยไม่พบข้อผิดพลาดของช่องข้อมูลที่ตรวจสอบ'
        ):

            self.fill_education()

            self.verify_fields_validation([
                "status",
                "level",
                "institutionName"
            ])

        # ======================================
        # REG-008: DUPLICATE INFORMATION
        # ======================================

        self.test_duplicate_bank(
            account_no
        )

        # ======================================
        # REG-014: INVALID BANK ACCOUNT
        # ======================================

        self.run_negative(
            "REG-014",
            lambda: self.check_invalid_field(
                "accountNo",
                "123"
            ),
            'ระบบตรวจพบหมายเลขบัญชีธนาคารที่ไม่ครบตามจำนวนหลักที่กำหนด และแสดงสถานะหรือข้อความแจ้งเตือนข้อผิดพลาดของช่องข้อมูล'
        )

        # ======================================
        # REG-013: VALID BANK INFORMATION
        # ======================================

        with self.checkpoint(
            "REG-013",
            'ระบบสามารถรับหมายเลขบัญชีธนาคาร จำนวน 10 หลัก ค่าที่แสดงตรงกับข้อมูลทดสอบ และไม่พบข้อความแจ้งเตือนหมายเลขบัญชีซ้ำหรือผิดรูปแบบขณะดำเนินการตรวจสอบ'
        ):

            self.fill_bank(
                account_no
            )

            self.verify_field_validation(
                "accountNo"
            )

        # ======================================
        # REG-019: INVALID DOCUMENT TYPE
        # ======================================

        self.check_rejected_upload(
            "REG-019",
            self.document_input(0),
            os.getenv(
                "QA_DOCUMENT_TYPE_ERROR",
                ""
            ).strip(),
            "qa-invalid.exe",
            "application/octet-stream",
            b"QA test only; not executable"
        )

        # ======================================
        # REG-015 / REG-016: DOCUMENTS
        # ======================================

        self.upload_documents()

        # ======================================
        # REG-017 / REG-018: LANGUAGE
        # ======================================

        with self.checkpoint(
            "REG-017",
            'ระบบสามารถรับข้อมูลระดับภาษาอังกฤษ ประเภทบุคลิกภาพ MBTI ประสบการณ์ทำงาน ชื่อการทดสอบภาษา ประเภทภาษา และคะแนน ได้ตรงตามข้อมูลทดสอบ โดยไม่พบข้อผิดพลาดของช่องข้อมูลที่ตรวจสอบ'
        ):

            self.fill_language()

            self.verify_fields_validation([
                "englishLevel",
                "mbtiType",
                "workExperience",
                "languageTestName-english",
                "languageName-english",
                "languageScore-english"
            ])

        # ======================================
        # FORM VALIDATION
        # ======================================

        self.validate_form()

        # ======================================
        # REG-020: WITHOUT PDPA CONSENT
        # ======================================

        self.verify_consent_unchecked()

        try:

            actual = (
                self.verify_submit_blocked_by_pdpa()
            )

        except (
            AssertionError,
            PlaywrightTimeoutError
        ):

            self.safe_screenshot(
                "REG-020-failed.png"
            )

            record_case(
                "REG-020",
                "FAIL",
                "ไม่พบหลักฐานเพียงพอว่าระบบ"
                "ป้องกันการส่งใบสมัคร"
                "ก่อนยอมรับ PDPA"
            )

        else:

            self.safe_screenshot(
                "REG-020-passed.png"
            )

            record_case(
                "REG-020",
                "PASS",
                actual
            )

        # ======================================
        # REG-021: ACCEPT PDPA
        # ======================================

        with self.checkpoint(
            "REG-021",
            'ระบบแสดงรายละเอียดข้อความยินยอม PDPA ผู้ใช้งานสามารถกดปุ่มยอมรับได้ ระบบแสดงสถานะการยอมรับอย่างถูกต้อง และสามารถดำเนินการส่งใบสมัครได้เมื่อข้อมูลครบถ้วน'
        ):

            self.verify_consent_unchecked()
            self.accept_pdpa()

            self.verify_consent_checked()

            expect(
                self.submit_button
            ).to_be_enabled()

        # ======================================
        # REGISTRATION FORM COMPLETED
        # ======================================

        self.safe_screenshot(
            "registration-completed.png",
            full_page=True
        )

        print("\n" + "=" * 60)

        print(
            "ALL REGISTRATION FIELDS COMPLETED"
        )

        print("=" * 60)

    # ==========================================
    # SUBMIT REGISTRATION
    # ==========================================

    def submit(self):

        print(
            "\n--- STEP 10: SUBMIT REGISTRATION ---"
        )

        self.validate_form()

        self.verify_consent_checked()

        expect(
            self.submit_button
        ).to_be_visible(
            timeout=15000
        )

        expect(
            self.submit_button
        ).to_be_enabled()

        self.click_visible(
            self.submit_button
        )

        print(
            "[OK] Submit clicked"
        )

        # ======================================
        # CONFIRM REGISTRATION
        # ======================================

        print(
            "\n--- STEP 11: CONFIRM REGISTRATION ---"
        )

        expect(
            self.confirm_popup
        ).to_be_visible(
            timeout=15000
        )

        self.safe_screenshot(
            "registration-confirm-popup.png"
        )

        expect(
            self.confirm_button
        ).to_be_visible(
            timeout=15000
        )

        expect(
            self.confirm_button
        ).to_be_enabled()

        self.click_visible(
            self.confirm_button
        )

        expect(
            self.confirm_popup
        ).not_to_be_visible(
            timeout=15000
        )

        print(
            "[OK] Confirm registration clicked"
        )

        print(
            "[INFO] Continue to account verification"
        )