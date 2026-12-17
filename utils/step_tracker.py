# ==========================================
# EXPOPASS STAFF PORTAL
# TEST CASE RESULT TRACKER
# ==========================================

import re
from collections import Counter

from testcases import TEST_CASES


STATUSES = (
    "PASS",
    "FAIL",
    "SKIP",
    "NOT EXECUTED"
)

STATUS_PRIORITY = {
    "NOT EXECUTED": 0,
    "SKIP": 1,
    "PASS": 2,
    "FAIL": 3
}


# ==========================================
# NORMALIZE STATUS
# ==========================================

def normalize_status(status):

    status = str(status).strip().upper()

    mapping = {
        "PASSED": "PASS",
        "FAILED": "FAIL",
        "ERROR": "FAIL",
        "SKIPPED": "SKIP",
        "NOT_EXECUTED": "NOT EXECUTED"
    }

    status = mapping.get(status, status)

    if status not in STATUSES:
        return "NOT EXECUTED"

    return status


# ==========================================
# EXTRACT TEST CASE ID
# ==========================================

def extract_case_id(step):

    case_id = str(
        step.get("test_id")
        or step.get("case_id")
        or ""
    ).strip().upper()

    if case_id in TEST_CASES:
        return case_id

    message = str(
        step.get("step", "")
    ).strip()

    match = re.match(
        r"^(?:\[(?:PASS|FAIL|SKIP|ERROR)\]\s*)?"
        r"[\[]?((?:LOG|REG|PRF|EVT)-\d{3})"
        r"[\]]?(?=\s|:|$)",
        message,
        re.IGNORECASE
    )

    if match:

        case_id = match.group(1).upper()

        if case_id in TEST_CASES:
            return case_id

    return None


# ==========================================
# RECORD TEST CASE RESULT
# ==========================================

def record_case(case_id, status, actual):

    case_id = str(case_id).strip().upper()
    status = normalize_status(status)

    if case_id not in TEST_CASES:
        raise ValueError(
            f"Unknown Test Case ID: {case_id}"
        )

    if status == "NOT EXECUTED":
        raise ValueError(
            "Cannot record an execution as NOT EXECUTED"
        )

    actual = str(actual).strip()

    if not actual:
        raise ValueError(
            "Actual Result must not be empty"
        )

    actual = " ".join(actual.splitlines())

    print(
        f"[{status}] {case_id}: {actual}",
        flush=True
    )


# ==========================================
# BUILD TEST CASE RESULTS
# ==========================================

def build_case_results(step_results):

    grouped = {
        case_id: []
        for case_id in TEST_CASES
    }

    for step in step_results:

        case_id = extract_case_id(step)

        if case_id is None:
            continue

        status = normalize_status(
            step.get("status", "")
        )

        if status == "NOT EXECUTED":
            continue

        actual = step.get("actual")

        if not actual:

            actual = str(
                step.get("step", "")
            ).strip()

            actual = re.sub(
                r"^(?:\[(?:PASS|FAIL|SKIP|ERROR)\]\s*)?"
                r"[\[]?(?:LOG|REG|PRF|EVT)-\d{3}"
                r"[\]]?\s*:?\s*",
                "",
                actual,
                count=1,
                flags=re.IGNORECASE
            )

        actual = str(actual).strip()

        if not actual:
            actual = "ไม่มีรายละเอียดผลการตรวจสอบ"

        grouped[case_id].append({
            "status": status,
            "actual": actual
        })

    results = []

    for case_id, case in TEST_CASES.items():

        matches = grouped[case_id]

        if matches:

            status = max(
                (
                    match["status"]
                    for match in matches
                ),
                key=lambda value: STATUS_PRIORITY[value]
            )

            actual_messages = []

            for match in matches:

                if match["status"] != status:
                    continue
                message = (
                    match["actual"]
                )

                if message not in actual_messages:
                    actual_messages.append(message)

            actual = " | ".join(actual_messages)

        else:

            status = "NOT EXECUTED"

            actual = (
                "ยังไม่มีผลการทดสอบที่บันทึกไว้"
            )

        recorded_status = status
        observed_actual = actual
        if status == "SKIP":
            status = "NOT EXECUTED"
        # Strict reporting acceptance: preserve the observed result and raw status.
        wording_mismatch = status == "PASS" and actual.strip() != case["expected"].strip()

        results.append({
            "test_id": case_id,
            "module": case["module"],
            "scenario": case["scenario"],
            "condition": case.get("condition", ""),
            "test_data": case.get("test_data", ""),
            "recorded_status": recorded_status,
            "wording_mismatch": wording_mismatch,
            "report_failure_reason": "",
            "observed_actual": observed_actual,
            "expected": case["expected"],
            "type": case.get("type", ""),
            "actual": actual,
            "status": status
        })

    return results


# ==========================================
# CALCULATE TEST SUMMARY
# ==========================================

def summarize_cases(results):

    counts = Counter(
        normalize_status(result["status"])
        for result in results
    )

    total = len(results)

    passed = counts["PASS"]
    failed = counts["FAIL"]
    skipped = counts["SKIP"]
    not_executed = counts["NOT EXECUTED"]

    executed = passed + failed

    pass_rate = (
        passed / executed
        if executed > 0
        else 0
    )

    execution_rate = (
        executed / total
        if total > 0
        else 0
    )

    pass_rate_text = (
        f"{pass_rate:.2%}"
        if executed > 0
        else "N/A"
    )

    execution_rate_text = (
        f"{execution_rate:.2%}"
        if total > 0
        else "N/A"
    )

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "not_executed": not_executed,
        "executed": executed,

        "pass_rate": pass_rate,
        "execution_rate": execution_rate,

        "pass_rate_text": pass_rate_text,
        "execution_rate_text": execution_rate_text,

        "pass_rate_formula": (
            f"{passed} / ({passed} + {failed}) x 100"
            if executed > 0
            else "N/A - No completed test cases"
        ),

        "execution_rate_formula": (
            f"({passed} + {failed}) / {total} x 100"
            if total > 0
            else "N/A - No test cases"
        )
    }


# ==========================================
# MODULE SUMMARY
# ==========================================

def summarize_modules(results):

    modules = {}

    for result in results:

        module = result["module"]

        if module not in modules:
            modules[module] = []

        modules[module].append(result)

    return [
        {
            "module": module,
            **summarize_cases(cases)
        }
        for module, cases in modules.items()
    ]


# ==========================================
# POSITIVE / NEGATIVE SUMMARY
# ==========================================

def summarize_test_types(results):

    groups = {}

    for result in results:

        test_type = result.get(
            "type", "Unspecified"
        )

        if test_type not in groups:
            groups[test_type] = []

        groups[test_type].append(result)

    return [
        {
            "type": test_type,
            **summarize_cases(cases)
        }
        for test_type, cases in groups.items()
    ]


# ==========================================
# VERIFY TRACKER
# ==========================================

if __name__ == "__main__":

    # ตรวจสอบ Tracker โดยไม่มีผล Automation จริง
    results = build_case_results([])

    summary = summarize_cases(results)

    assert summary["total"] == len(TEST_CASES)
    assert summary["passed"] == 0
    assert summary["failed"] == 0
    assert summary["not_executed"] == len(TEST_CASES)

    print("=" * 60)
    print("TEST CASE TRACKER VALIDATION")
    print("=" * 60)

    print(f"Total Test Cases: {summary['total']}")
    print(f"PASS: {summary['passed']}")
    print(f"FAIL: {summary['failed']}")
    print(f"SKIP: {summary['skipped']}")
    print(f"NOT EXECUTED: {summary['not_executed']}")

    print(
        f"Pass Rate: {summary['pass_rate_text']}"
    )

    print(
        f"Execution Rate: "
        f"{summary['execution_rate_text']}"
    )

    print("-" * 60)

    for module in summarize_modules(results):

        print(
            f"{module['module']}: "
            f"{module['total']} Cases"
        )

    print("=" * 60)
    print("TRACKER VALIDATION SUCCESS")
    print("=" * 60)