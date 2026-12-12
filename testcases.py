# ==========================================
# EXPOPASS STAFF PORTAL
# AUTOMATION TEST CASES
# ==========================================

TEST_CASES = {}

LOGIN = "Login & OTP Verification"
REGISTER = "Registration"
PROFILE = "Profile Management"
EVENT = "Event List & Apply Event"


def add_case(case_id, module, scenario, expected, test_type):

    if case_id in TEST_CASES:
        raise ValueError(f"Duplicate Test Case ID: {case_id}")

    TEST_CASES[case_id] = {
        "module": module,
        "scenario": scenario,
        "expected": expected,
        "type": test_type,
        "log": case_id
    }


# ==========================================
# MODULE 1: LOGIN & OTP VERIFICATION
# ==========================================

add_case(
    "LOG-001", LOGIN,
    "เปิดหน้า Login",
    "ระบบแสดงช่องเบอร์โทรศัพท์และปุ่ม Login",
    "Positive"
)

add_case(
    "LOG-002", LOGIN,
    "ไม่กรอกเบอร์โทรศัพท์",
    "ระบบแจ้งเตือนหรือไม่อนุญาตให้เข้าสู่ขั้นตอน OTP",
    "Negative"
)

add_case(
    "LOG-003", LOGIN,
    "กรอกเบอร์โทรศัพท์ไม่ครบ 10 หลัก",
    "ระบบไม่อนุญาตให้เข้าสู่ขั้นตอน OTP",
    "Negative"
)

add_case(
    "LOG-004", LOGIN,
    "กรอกเบอร์โทรศัพท์ผิดรูปแบบ",
    "ระบบปฏิเสธข้อมูลหรือแสดงข้อความแจ้งเตือน",
    "Negative"
)

add_case(
    "LOG-005", LOGIN,
    "กรอกเบอร์โทรศัพท์ถูกต้องและขอ OTP",
    "ระบบแสดงหน้าต่างยืนยัน OTP",
    "Positive"
)

add_case(
    "LOG-006", LOGIN,
    "กรอก OTP ไม่ครบ 6 หลัก",
    "ระบบไม่อนุญาตให้ยืนยัน OTP",
    "Negative"
)

add_case(
    "LOG-007", LOGIN,
    "กรอก OTP ไม่ถูกต้อง",
    "ระบบแสดงข้อความแจ้งเตือนและไม่เข้าสู่ระบบ",
    "Negative"
)

add_case(
    "LOG-008", LOGIN,
    "ตรวจสอบ OTP หมดอายุ",
    "ระบบไม่อนุญาตให้ใช้ OTP ที่หมดอายุ",
    "Negative"
)

add_case(
    "LOG-009", LOGIN,
    "ขอ OTP ใหม่",
    "ระบบอนุญาตให้ขอ OTP ใหม่เมื่อครบเงื่อนไข",
    "Positive"
)

add_case(
    "LOG-010", LOGIN,
    "ยืนยัน OTP ถูกต้อง",
    "ระบบเข้าสู่ระบบสำเร็จและแสดงหน้าหลัก",
    "Positive"
)

add_case(
    "LOG-011", LOGIN,
    "เข้าถึงหน้าที่ต้องเข้าสู่ระบบโดยไม่มี Session",
    "ระบบปฏิเสธการเข้าถึงหรือเปลี่ยนไปหน้า Login",
    "Negative"
)

add_case(
    "LOG-012", LOGIN,
    "ออกจากระบบ",
    "ระบบยกเลิก Session และกลับสู่สถานะก่อนเข้าสู่ระบบ",
    "Positive"
)


# ==========================================
# MODULE 2: REGISTRATION
# ==========================================

add_case(
    "REG-001", REGISTER,
    "เปิดหน้าลงทะเบียน",
    "ระบบแสดงแบบฟอร์มลงทะเบียน",
    "Positive"
)

add_case(
    "REG-002", REGISTER,
    "เว้นว่างข้อมูลบังคับ",
    "ระบบแจ้งเตือนและไม่อนุญาตให้ลงทะเบียน",
    "Negative"
)

add_case(
    "REG-003", REGISTER,
    "อัปโหลดรูปโปรไฟล์ถูกประเภท",
    "ระบบแสดงรูปโปรไฟล์ที่อัปโหลด",
    "Positive"
)

add_case(
    "REG-004", REGISTER,
    "อัปโหลดรูปโปรไฟล์ผิดประเภท",
    "ระบบปฏิเสธไฟล์และแสดงข้อความแจ้งเตือน",
    "Negative"
)

add_case(
    "REG-005", REGISTER,
    "อัปโหลดไฟล์เกินขนาดที่กำหนด",
    "ระบบปฏิเสธไฟล์ที่มีขนาดเกินกำหนด",
    "Negative"
)

add_case(
    "REG-006", REGISTER,
    "กรอกข้อมูลส่วนบุคคลถูกต้อง",
    "ระบบแสดงและรับข้อมูลที่กรอกได้ถูกต้อง",
    "Positive"
)

add_case(
    "REG-007", REGISTER,
    "กรอกข้อมูลส่วนบุคคลผิดรูปแบบ",
    "ระบบปฏิเสธข้อมูลหรือแสดงข้อความแจ้งเตือน",
    "Negative"
)

add_case(
    "REG-008", REGISTER,
    "กรอกข้อมูลที่มีอยู่ในระบบแล้ว",
    "ระบบแจ้งเตือนข้อมูลซ้ำและไม่สร้างบัญชีซ้ำ",
    "Negative"
)

add_case(
    "REG-009", REGISTER,
    "กรอกที่อยู่ตามบัตรประชาชน",
    "ระบบแสดงจังหวัด เขตหรืออำเภอ แขวงหรือตำบล "
    "และรหัสไปรษณีย์สอดคล้องกัน",
    "Positive"
)

add_case(
    "REG-010", REGISTER,
    "เลือกที่อยู่ปัจจุบันตรงกับบัตรประชาชน",
    "ระบบใช้ที่อยู่เดียวกันและซ่อนฟอร์มที่อยู่เพิ่มเติม",
    "Positive"
)

add_case(
    "REG-011", REGISTER,
    "กรอกที่อยู่ปัจจุบันที่แตกต่างจากบัตรประชาชน",
    "ระบบแสดงฟอร์มและรับข้อมูลที่อยู่ปัจจุบัน",
    "Positive"
)

add_case(
    "REG-012", REGISTER,
    "กรอกข้อมูลการศึกษา",
    "ระบบแสดงข้อมูลการศึกษาที่เลือกถูกต้อง",
    "Positive"
)

add_case(
    "REG-013", REGISTER,
    "กรอกข้อมูลบัญชีธนาคารถูกต้อง",
    "ระบบรับข้อมูลบัญชีธนาคารตามเงื่อนไข",
    "Positive"
)

add_case(
    "REG-014", REGISTER,
    "กรอกเลขบัญชีธนาคารผิดรูปแบบ",
    "ระบบปฏิเสธข้อมูลหรือแสดงข้อความแจ้งเตือน",
    "Negative"
)

add_case(
    "REG-015", REGISTER,
    "อัปโหลดไฟล์ Resume",
    "ระบบรับไฟล์ Resume และแสดงสถานะการอัปโหลด",
    "Positive"
)

add_case(
    "REG-016", REGISTER,
    "อัปโหลดรูปถ่ายตนเอง",
    "ระบบรับรูปถ่ายและแสดงสถานะการอัปโหลด",
    "Positive"
)

add_case(
    "REG-017", REGISTER,
    "กรอกข้อมูลความสามารถทางภาษา",
    "ระบบรับและแสดงข้อมูลความสามารถทางภาษา",
    "Positive"
)

add_case(
    "REG-018", REGISTER,
    "อัปโหลดหลักฐานผลคะแนนสอบภาษา",
    "ระบบรับไฟล์หลักฐานและแสดงสถานะการอัปโหลด",
    "Positive"
)

add_case(
    "REG-019", REGISTER,
    "อัปโหลดเอกสารผิดประเภท",
    "ระบบปฏิเสธเอกสารที่ไม่ตรงตามเงื่อนไข",
    "Negative"
)

add_case(
    "REG-020", REGISTER,
    "ไม่ยอมรับ PDPA",
    "ระบบไม่อนุญาตให้ยืนยันการลงทะเบียน",
    "Negative"
)

add_case(
    "REG-021", REGISTER,
    "ยอมรับ PDPA",
    "ระบบแสดงสถานะการยอมรับ PDPA",
    "Positive"
)

add_case(
    "REG-022", REGISTER,
    "ยืนยันการลงทะเบียนด้วยข้อมูลถูกต้อง",
    "ระบบสร้างบัญชีสำเร็จและสามารถเข้าสู่ระบบได้",
    "Positive"
)


# ==========================================
# MODULE 3: PROFILE MANAGEMENT
# ==========================================

add_case(
    "PRF-001", PROFILE,
    "เปิดหน้า My Profile",
    "ระบบแสดงข้อมูลโปรไฟล์ของผู้ใช้งาน",
    "Positive"
)

add_case(
    "PRF-002", PROFILE,
    "เข้าสู่โหมดแก้ไขโปรไฟล์",
    "ระบบแสดงช่องข้อมูลที่สามารถแก้ไขได้",
    "Positive"
)

add_case(
    "PRF-003", PROFILE,
    "แก้ไขข้อมูลส่วนบุคคลถูกต้อง",
    "ระบบรับและแสดงข้อมูลที่แก้ไข",
    "Positive"
)

add_case(
    "PRF-004", PROFILE,
    "แก้ไขข้อมูลผิดรูปแบบ",
    "ระบบแจ้งเตือนและไม่บันทึกข้อมูลที่ไม่ถูกต้อง",
    "Negative"
)

add_case(
    "PRF-005", PROFILE,
    "บันทึกข้อมูลโปรไฟล์",
    "ระบบแสดงผลการบันทึกสำเร็จ",
    "Positive"
)

add_case(
    "PRF-006", PROFILE,
    "ตรวจสอบข้อมูลหลังบันทึกและ Reload",
    "ข้อมูลที่แก้ไขยังคงแสดงถูกต้องหลังโหลดหน้าใหม่",
    "Positive"
)


# ==========================================
# MODULE 4: EVENT LIST & APPLY EVENT
# ==========================================

add_case(
    "EVT-001", EVENT,
    "เปิดหน้า Event List",
    "ระบบแสดงรายการ Event",
    "Positive"
)

add_case(
    "EVT-002", EVENT,
    "ค้นหา Event ที่มีข้อมูล",
    "ระบบแสดงรายการ Event ที่ตรงกับคำค้นหา",
    "Positive"
)

add_case(
    "EVT-003", EVENT,
    "ค้นหา Event ที่ไม่มีข้อมูล",
    "ระบบแสดงสถานะไม่พบข้อมูล",
    "Negative"
)

add_case(
    "EVT-004", EVENT,
    "กรอง Event ตามสถานะการรับสมัคร",
    "ระบบแสดงรายการตรงกับสถานะที่เลือก "
    "All Events, Apply Now, Coming Soon และ Closed",
    "Positive"
)

add_case(
    "EVT-005", EVENT,
    "เปิดรายละเอียด Event",
    "ระบบแสดงรายละเอียดของ Event ที่เลือก",
    "Positive"
)

add_case(
    "EVT-006", EVENT,
    "เลือกตำแหน่งที่ต้องการสมัคร",
    "ระบบแสดงตำแหน่งที่เลือกถูกต้องตามลำดับ",
    "Positive"
)

add_case(
    "EVT-007", EVENT,
    "สมัครงานโดยกรอกข้อมูลบังคับไม่ครบ",
    "ระบบแจ้งเตือนและไม่อนุญาตให้ส่งใบสมัคร",
    "Negative"
)

add_case(
    "EVT-008", EVENT,
    "ตอบแบบสอบถามและยอมรับ PDPA",
    "ระบบรับคำตอบและสถานะการยอมรับตามเงื่อนไข",
    "Positive"
)

add_case(
    "EVT-009", EVENT,
    "ยืนยันการสมัครงาน",
    "ระบบแสดงผลการสมัครสำเร็จและสร้างใบสมัคร",
    "Positive"
)

add_case(
    "EVT-010", EVENT,
    "ตรวจสอบใบสมัครใน My Event",
    "ระบบแสดง Event ตำแหน่ง และสถานะการสมัครถูกต้อง",
    "Positive"
)


# ==========================================
# TEST CASE SUMMARY
# ==========================================

if __name__ == "__main__":

    from collections import Counter

    modules = Counter(
        case["module"]
        for case in TEST_CASES.values()
    )

    types = Counter(
        case["type"]
        for case in TEST_CASES.values()
    )

    print("=" * 60)
    print("EXPOPASS STAFF PORTAL - TEST CASE SUMMARY")
    print("=" * 60)

    for module, total in modules.items():
        print(f"{module}: {total}")

    print("-" * 60)

    for test_type, total in types.items():
        print(f"{test_type} Testing: {total}")

    print("-" * 60)
    print(f"Total Test Cases: {len(TEST_CASES)}")
    print("=" * 60)