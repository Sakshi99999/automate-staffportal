import os
import time
import json
import re
from pathlib import Path
from contextlib import contextmanager

from playwright.sync_api import Page, expect
from utils.step_tracker import record_case


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "test_data"
SCREENSHOT_DIR = ROOT_DIR / "screenshots"

SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


class RegisterPage:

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
            "lineId": "mochi.qa03",
            "email": "mochi.qa03@example.com",
            "addressNo": "99/99 ถนนสายรุ้ง",
            "workExperience": "ดูแลผู้เข้าร่วมงานและประสานงานกิจกรรม",
        })

    # ==========================================
    # TEST CASE CHECKPOINT
    # ==========================================

    @contextmanager
    def checkpoint(self, case_id, description):

        try:
            yield

        except Exception as error:

            record_case(
                case_id,
                "FAIL",
                f"{description}: {type(error).__name__}"
            )

            raise

        else:

            record_case(
                case_id,
                "PASS",
                description
            )

    # ==========================================
    # VALIDATION CHECK
    # ==========================================

    def verify_field_validation(self, name):

        field = self.field(name)

        expect(field).to_be_visible(timeout=15000)

        result = field.evaluate(r"""
            el => {

                const errors = [];

                const visible = node => {

                    if (!node) return false;

                    const style = getComputedStyle(node);

                    return (
                        node.getClientRects().length > 0 &&
                        style.visibility !== "hidden" &&
                        style.display !== "none"
                    );
                };

                const errorPattern =
                    /ไม่ถูกต้อง|ผิดพลาด|ถูกใช้|ซ้ำ|กรุณากรอก|ไม่สามารถ|invalid|duplicate|already used|already registered|required/i;

                if (el.validity && !el.validity.valid) {
                    errors.push("Native validation error");
                }

                if (
                    el.getAttribute("aria-invalid") === "true"
                ) {
                    errors.push("aria-invalid=true");
                }

                const ids = [
                    el.getAttribute("aria-describedby"),
                    el.getAttribute("aria-errormessage")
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
                        errorPattern.test(node.textContent)
                    ) {
                        errors.push(
                            "Linked validation message"
                        );
                    }
                }

                return {
                    valid: errors.length === 0,
                    errors: errors
                };
            }
        """)

        if not result["valid"]:

            self.focus_field(field)

            safe_name = re.sub(
                r"[^a-zA-Z0-9_-]",
                "_",
                name
            )

            self.screenshot(
                f"REG-validation-failed-{safe_name}.png"
            )

            raise AssertionError(
                f"Validation failed: {name}"
            )

        print(
            f"[VALIDATION OK] {name}",
            flush=True
        )

    def verify_fields_validation(self, names):

        for name in names:
            self.verify_field_validation(name)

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

        expect(field).to_be_visible(timeout=15000)
        expect(field).to_be_editable()

        self.focus_field(field)

        field.fill(value)

        if name in ["firstNameEn", "lastNameEn"]:
            expected_value = value.upper()
        else:
            expected_value = value

        expect(field).to_have_value(expected_value)

        self.page.wait_for_timeout(300)

        print(f"[OK] Field: {name}")

    def select(self, name, value=None):

        if value is None:
            value = self.data[name]

        value = str(value)

        field = self.field(name)

        expect(field).to_be_visible(timeout=15000)
        expect(field).to_be_enabled()

        self.focus_field(field)

        field.select_option(value=value)

        expect(field).to_have_value(value)

        self.page.wait_for_timeout(300)

        print(f"[OK] Select: {name}")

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
                        behavior: 'instant',
                        block: 'center',
                        inline: 'nearest'
                    });
                }
            }
        """)

        self.page.wait_for_timeout(600)

        print(
            f"[UPLOAD] Selecting {filename}",
            flush=True
        )

        started = time.perf_counter()

        locator.set_input_files(str(path))

        elapsed = time.perf_counter() - started

        print(
            f"[UPLOAD ACTION DONE] {filename} "
            f"({elapsed:.2f} sec) — file selection only",
            flush=True
        )

        self.page.wait_for_timeout(800)

        print(
            f"[OK] File selected: {filename} "
            f"({path.stat().st_size / 1024:.2f} KB)"
        )

    def screenshot(self, filename, full_page=False):

        self.page.screenshot(
            path=str(SCREENSHOT_DIR / filename),
            full_page=full_page,
            mask=[
                self.page.locator(
                    'input:not([type="checkbox"])'
                ),
                self.page.locator("textarea")
            ]
        )

    # ==========================================
    # 01 OPEN REGISTRATION
    # ==========================================

    def open(self):

        print("\n--- OPEN REGISTRATION ---")

        register_button = self.page.get_by_role(
            "button",
            name="New Register",
            exact=True
        )

        self.click_visible(register_button)

        expect(
            self.field("firstNameTh")
        ).to_be_visible(timeout=15000)

        self.page.evaluate("""
            window.scrollTo({
                top: 0,
                behavior: 'instant'
            })
        """)

        self.page.wait_for_timeout(600)

        print("[OK] Registration page opened")

    # ==========================================
    # 02 UPLOAD PROFILE IMAGE
    # ==========================================

    def upload_profile(self):

        print("\n--- STEP 01: PROFILE IMAGE ---")

        self.page.evaluate("""
            window.scrollTo({
                top: 0,
                behavior: 'instant'
            })
        """)

        self.page.wait_for_timeout(600)

        avatar = self.page.locator("#avatar")

        avatar.wait_for(
            state="attached",
            timeout=15000
        )

        self.upload(
            avatar,
            self.data["files"]["avatar"]
        )

        self.page.wait_for_timeout(1500)

        self.screenshot(
            "REG-01-profile-image.png",
            full_page=False
        )

        selector = os.getenv(
            "QA_AVATAR_PREVIEW_SELECTOR",
            ""
        ).strip()

        if selector:

            preview = self.page.locator(selector)

            expect(preview).to_be_visible(
                timeout=15000
            )

            expect(preview).to_have_js_property(
                "complete",
                True
            )

            assert preview.evaluate(
                "el => el.naturalWidth > 0"
            )

            print(
                "[CHECK] Profile image preview visible and loaded",
                flush=True
            )

        else:

            print(
                "[INFO] Profile file selected; "
                "preview not automatically verified",
                flush=True
            )

        print("[INFO] Continue to personal information")

    # ==========================================
    # 03 PERSONAL INFORMATION
    # ==========================================

    def fill_personal(
        self,
        mobile,
        citizen_id,
        email=None
    ):

        print("\n--- STEP 02: PERSONAL INFORMATION ---")

        self.select("title")

        for name in [
            "firstNameTh",
            "lastNameTh",
            "firstNameEn",
            "lastNameEn",
            "nickname"
        ]:

            self.fill(name)

        self.fill("citizenId", citizen_id)

        self.select("gender")

        self.fill("birthDate")

        email = (
            email
            or os.getenv("QA_EMAIL", "").strip()
            or self.data["email"]
        )

        self.fill("email", email)

        self.fill("mobileNo", mobile)

        self.fill("lineId")

        self.screenshot(
            "REG-02-personal-information.png"
        )

        print("[OK] Personal information completed")

    # ==========================================
    # 04 ADDRESS INFORMATION
    # ==========================================

    def fill_address(self):

        print("\n--- STEP 03: ADDRESS INFORMATION ---")

        self.fill("addressNo")

        self.fill("subdistrict")

        district = re.sub(
            r"^(?:เขต|อำเภอ)\s*",
            "",
            str(self.data["district"]).strip()
        )

        subdistrict = re.sub(
            r"^(?:แขวง|ตำบล)\s*",
            "",
            str(self.data["subdistrict"]).strip()
        )

        suggestion = self.page.get_by_text(
            re.compile(
                re.escape(subdistrict)
                + r".*"
                + re.escape(district)
            )
        ).filter(visible=True)

        expect(
            suggestion.last
        ).to_be_visible(timeout=15000)

        self.click_visible(suggestion.last)

        expect(
            self.field("subdistrict")
        ).to_have_value(
            re.compile(
                r"^(?:แขวง|ตำบล)?\s*"
                + re.escape(subdistrict)
                + r"$"
            )
        )

        print("[OK] Subdistrict verified")

        expect(
            self.field("district")
        ).to_have_value(
            re.compile(
                r"^(?:เขต|อำเภอ)?\s*"
                + re.escape(district)
                + r"$"
            )
        )

        print("[OK] District verified")

        expect(
            self.field("zipCode")
        ).to_have_value(
            str(self.data["zipCode"])
        )

        print("[OK] Postal code verified")

        expect(
            self.field("province").locator(
                "option:checked"
            )
        ).to_contain_text(
            str(self.data["province"])
        )

        print("[OK] Province verified")

        self.test_current_address()

        self.screenshot(
            "REG-03-address-information.png"
        )

        print("[OK] Address completed")

    def test_current_address(self):

        print("\n--- TEST CURRENT ADDRESS ---")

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

        # REG-010

        with self.checkpoint(
            "REG-010",
            "Same address selected successfully"
        ):

            self.check_visible(same)

            expect(different).not_to_be_checked()

            expect(current).to_be_hidden()

            self.screenshot(
                "REG-address-same.png",
                full_page=False
            )

            print("[PASS] Same address")

        # REG-011

        with self.checkpoint(
            "REG-011",
            "Different current address entered and verified"
        ):

            self.check_visible(different)

            expect(same).not_to_be_checked()

            expect(current).to_be_visible(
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

            address.fill("88/88 ถนนสายดาว")

            expect(address).to_have_value(
                "88/88 ถนนสายดาว"
            )

            self.focus_field(subdistrict)

            subdistrict.fill("ลาดยาว")

            suggestion = self.page.get_by_text(
                re.compile(r"ลาดยาว.*จตุจักร")
            ).filter(visible=True)

            expect(
                suggestion.last
            ).to_be_visible(timeout=15000)

            self.click_visible(suggestion.last)

            expect(subdistrict).to_have_value(
                re.compile(r"^(?:แขวง)?\s*ลาดยาว$")
            )

            expect(district).to_have_value(
                re.compile(r"^(?:เขต)?\s*จตุจักร$")
            )

            expect(
                province.locator("option:checked")
            ).to_contain_text("กรุงเทพมหานคร")

            expect(zipcode).to_have_value("10900")

            self.screenshot(
                "REG-address-different.png"
            )

            print("[PASS] Different address")

        # Switch back to same address

        self.check_visible(same)

        expect(different).not_to_be_checked()

        expect(current).to_be_hidden()

        self.screenshot(
            "REG-address-switch-back.png",
            full_page=False
        )

        print("[PASS] Switch back to same address")

    # ==========================================
    # 05 EDUCATION INFORMATION
    # ==========================================

    def fill_education(self):

        print("\n--- STEP 04: EDUCATION INFORMATION ---")

        self.select("status")

        self.select("level")

        self.fill("institutionName")

        self.screenshot(
            "REG-04-education-information.png"
        )

        print("[OK] Education completed")

    # ==========================================
    # 06 BANK INFORMATION
    # ==========================================

    def fill_bank(self, account_no):

        print("\n--- STEP 05: BANK INFORMATION ---")

        account_no = (
            str(account_no or "").strip()
            or os.getenv("QA_BANK_ACCOUNT", "").strip()
        )

        assert re.fullmatch(
            r"[0-9]{10}",
            account_no
        ), "QA bank account must contain 10 digits"

        assert account_no != "1234567890", (
            "Configure an unused approved QA bank account"
        )

        bank_name = self.field("bankName")

        expect(bank_name).to_be_visible(
            timeout=15000
        )

        self.focus_field(bank_name)

        account = self.field("accountNo")

        expect(account).to_be_editable()

        self.focus_field(account)

        account.fill(account_no)

        account.press("Tab")

        expect(account).to_have_value(account_no)

        self.page.wait_for_timeout(500)

        self.validate_bank()

        self.screenshot(
            "REG-05-bank-information.png"
        )

        print("[OK] Bank account entered")

    def validate_bank(self):

        duplicate = self.page.get_by_text(
            "เลขที่บัญชีนี้ถูกใช้ลงทะเบียนแล้ว",
            exact=True
        )

        try:

            expect(
                duplicate,
                "Duplicate QA bank account"
            ).not_to_be_visible(timeout=10000)

            expect(
                self.field("accountNo")
            ).not_to_have_attribute(
                "aria-invalid",
                "true"
            )

        except Exception:

            self.focus_field(
                self.field("accountNo")
            )

            self.screenshot(
                "registration-bank-invalid.png",
                full_page=False
            )

            print("[FAIL] Bank account validation")

            raise

    # ==========================================
    # 07 DOCUMENT UPLOAD
    # ==========================================

    def upload_documents(self):

        print("\n--- STEP 06: DOCUMENT UPLOAD ---")

        self.upload_resume()

        self.upload_half_body()

        self.screenshot(
            "REG-06-document-upload.png"
        )

        print("[OK] Document files selected")

    # ==========================================
    # 08 LANGUAGE AND WORK EXPERIENCE
    # ==========================================

    def fill_language(self, upload_certificate=True):

        print("\n--- STEP 07: LANGUAGE AND EXPERIENCE ---")

        self.select("englishLevel")

        self.select("mbtiType")

        self.fill("workExperience")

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
        ).to_be_visible(timeout=15000)

        self.check_visible(language_checkbox)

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

        if upload_certificate:

            self.upload_language_certificate()

        self.screenshot(
            "REG-07-language-information.png"
        )

        print("[OK] Language information completed")

    # ==========================================
    # 09 FORM VALIDATION
    # ==========================================

    def validate_form(self):

        print("\n--- STEP 08: FORM VALIDATION ---")

        self.validate_bank()

        invalid_fields = self.page.locator(
            '[aria-invalid="true"]:visible'
        )

        invalid_count = invalid_fields.count()

        if invalid_count > 0:

            fields = invalid_fields.evaluate_all("""
                elements => elements.map(el => ({
                    name: el.name || el.id || el.tagName
                }))
            """)

            print(
                f"[FAIL] Invalid fields: {invalid_count}"
            )

            for index in range(invalid_count):

                invalid_field = invalid_fields.nth(index)

                field_name = fields[index]["name"]

                print(f"[FAIL] Field: {field_name}")

                self.focus_field(invalid_field)

                self.page.wait_for_timeout(1000)

                safe_name = re.sub(
                    r"[^a-zA-Z0-9_-]",
                    "_",
                    field_name
                )

                self.screenshot(
                    f"registration-invalid-{safe_name}.png",
                    full_page=False
                )

            self.focus_field(
                invalid_fields.first
            )

            self.screenshot(
                "registration-invalid.png"
            )

            raise AssertionError(
                f"Invalid registration fields: {fields}"
            )

        print("[OK] No visible aria-invalid fields")

    # ==========================================
    # 10 PDPA CONSENT
    # ==========================================

    def accept_pdpa(self):

        print("\n--- STEP 09: PDPA CONSENT ---")

        self.validate_form()

        consent = self.page.locator("#consent")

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

            expect(consent).to_be_visible(
                timeout=15000
            )

            expect(consent).to_be_enabled()

            if not pdpa_popup.is_visible():

                if not consent.is_checked():

                    self.click_visible(consent)

                    print("[OK] PDPA checkbox clicked")

                    expect(pdpa_popup).to_be_visible(
                        timeout=15000
                    )

            if pdpa_popup.is_visible():

                print("[OK] PDPA popup opened")

                self.screenshot("PDPA-popup.png")

                expect(accept_button).to_be_visible(
                    timeout=15000
                )

                expect(accept_button).to_be_enabled()

                self.click_visible(accept_button)

                print("[OK] PDPA accept button clicked")

                expect(pdpa_popup).not_to_be_visible(
                    timeout=15000
                )

                print("[OK] PDPA popup closed")

            self.focus_field(consent)

            expect(consent).to_be_checked(
                timeout=10000
            )

            self.screenshot("PDPA-accepted.png")

            print("[OK] PDPA accepted successfully")

        except Exception:

            self.screenshot("PDPA-failed.png")

            print("[FAIL] PDPA acceptance failed")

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
        print("START REGISTRATION AUTOMATION")
        print("=" * 60)

        # ======================================
        # REG-001: OPEN REGISTRATION
        # ======================================

        with self.checkpoint(
            "REG-001",
            "Registration page opened successfully"
        ):

            expect(
                self.field("firstNameTh")
            ).to_be_visible(timeout=15000)

        # ======================================
        # REG-003: PROFILE IMAGE
        # ======================================

        if os.getenv(
            "QA_AVATAR_PREVIEW_SELECTOR",
            ""
        ).strip():

            with self.checkpoint(
                "REG-003",
                "Profile image preview verified"
            ):

                self.upload_profile()

        else:

            self.upload_profile()

            record_case(
                "REG-003",
                "SKIP",
                "Profile preview selector not configured"
            )

        # ======================================
        # REG-006: PERSONAL INFORMATION
        # ======================================

        with self.checkpoint(
            "REG-006",
            "Personal information matches test data; "
            "no detected field validation errors"
        ):

            self.fill_personal(
                mobile,
                citizen_id,
                email=email
            )

            self.field("lineId").press("Tab")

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
        # REG-009: ADDRESS INFORMATION
        # ======================================

        with self.checkpoint(
            "REG-009",
            "Address information matches selected data"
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
            "Education information matches test data; "
            "no detected field validation errors"
        ):

            self.fill_education()

            self.field("institutionName").press("Tab")

            self.verify_fields_validation([
                "status",
                "level",
                "institutionName"
            ])

        # ======================================
        # STEP 05: BANK INFORMATION
        # ======================================

        try:

            self.fill_bank(account_no)

            self.verify_field_validation("accountNo")

        except Exception as error:

            record_case(
                "REG-013",
                "FAIL",
                f"Bank validation failed: {type(error).__name__}"
            )

            raise

        record_case(
            "REG-013",
            "SKIP",
            "Bank input verified; server duplicate-check "
            "completion not independently confirmed"
        )

        # ======================================
        # STEP 06: DOCUMENT UPLOAD
        # ======================================

        self.upload_documents()

        record_case(
            "REG-015",
            "SKIP",
            "Resume selected; upload success not independently verified"
        )

        record_case(
            "REG-016",
            "SKIP",
            "Half-body photo selected; upload success not independently verified"
        )

        # ======================================
        # REG-017: LANGUAGE AND EXPERIENCE
        # ======================================

        with self.checkpoint(
            "REG-017",
            "Language information matches test data; "
            "no detected field validation errors"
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

        record_case(
            "REG-018",
            "SKIP",
            "Language certificate selected; upload success "
            "not independently verified"
        )

        # ======================================
        # STEP 08: FORM VALIDATION
        # ======================================

        self.validate_form()

        # ======================================
        # REG-021: PDPA CONSENT
        # ======================================

        with self.checkpoint(
            "REG-021",
            "PDPA consent accepted successfully"
        ):

            self.accept_pdpa()

            expect(
                self.page.locator("#consent")
            ).to_be_checked()

        self.screenshot(
            "registration-completed.png",
            full_page=True
        )

        print("\n" + "=" * 60)
        print("ALL REGISTRATION FIELDS COMPLETED")
        print("=" * 60)

    # ==========================================
    # 11 SUBMIT REGISTRATION
    # ==========================================

    def submit(self):

        print("\n--- STEP 10: SUBMIT REGISTRATION ---")

        self.validate_form()

        consent = self.page.locator("#consent")

        expect(consent).to_be_checked()

        submit_button = self.page.get_by_role(
            "button",
            name="Submit",
            exact=True
        )

        expect(submit_button).to_be_visible(
            timeout=15000
        )

        expect(submit_button).to_be_enabled()

        self.click_visible(submit_button)

        print("[OK] Submit clicked")

        # ======================================
        # CONFIRM REGISTRATION
        # ======================================

        print("\n--- STEP 11: CONFIRM REGISTRATION ---")

        confirm_popup = self.page.get_by_text(
            "ยืนยันการส่งใบสมัคร?",
            exact=True
        )

        expect(confirm_popup).to_be_visible(
            timeout=15000
        )

        print("[OK] Confirmation popup opened")

        self.screenshot(
            "registration-confirm-popup.png"
        )

        confirm_button = self.page.get_by_role(
            "button",
            name="ยืนยันการส่ง",
            exact=True
        )

        expect(confirm_button).to_be_visible(
            timeout=15000
        )

        expect(confirm_button).to_be_enabled()

        self.click_visible(confirm_button)

        print("[OK] Confirm registration clicked")

        expect(confirm_popup).not_to_be_visible(
            timeout=15000
        )

        print("[OK] Confirmation popup closed")

        print("[INFO] Continue to account verification")

    # ==========================================
    # INDIVIDUAL REGISTRATION TEST ACTIONS
    # ==========================================

    def document_input(self, index):

        return self.page.locator(
            'input[type="file"]:not(#avatar)'
        ).nth(index)

    def upload_resume(self):

        self.upload(
            self.document_input(0),
            self.data["files"]["resume"]
        )

    def upload_half_body(self):

        self.upload(
            self.document_input(1),
            self.data["files"]["halfBody"]
        )

    def upload_language_certificate(self):

        self.upload(
            self.document_input(2),
            self.data["files"]["languageCertificate"]
        )

    def verify_upload_feedback(self, message):

        feedback = self.page.get_by_text(
            message,
            exact=True
        ).filter(visible=True)

        expect(feedback).to_be_visible(
            timeout=15000
        )

        return feedback.inner_text()

    def upload_invalid_file(
        self,
        locator,
        filename,
        mime_type,
        content
    ):

        locator.wait_for(state="attached")

        locator.set_input_files({
            "name": filename,
            "mimeType": mime_type,
            "buffer": content
        })

    def verify_field_rejected(
        self,
        name,
        value,
        message=None
    ):

        field = self.field(name)

        self.focus_field(field)

        field.fill(str(value))

        field.press("Tab")

        if message:

            return self.verify_upload_feedback(
                message
            )

        expect(field).to_have_attribute(
            "aria-invalid",
            "true"
        )

        return f"{name}: aria-invalid=true"

    def verify_required_field(self, name):

        field = self.field(name)

        self.focus_field(field)

        field.fill("")

        field.press("Tab")

        assert field.evaluate(
            "el => el.validity.valueMissing"
        ), "Required field does not report valueMissing"

        return f"{name}: required value missing"

    def verify_duplicate_bank(self):

        return self.verify_upload_feedback(
            "เลขที่บัญชีนี้ถูกใช้ลงทะเบียนแล้ว"
        )

    def verify_consent_unchecked(self):

        expect(
            self.page.locator("#consent")
        ).not_to_be_checked()

    def verify_consent_checked(self):

        expect(
            self.page.locator("#consent")
        ).to_be_checked()

    def verify_submit_disabled(self):

        expect(
            self.page.get_by_role(
                "button",
                name="Submit",
                exact=True
            )
        ).to_be_disabled()