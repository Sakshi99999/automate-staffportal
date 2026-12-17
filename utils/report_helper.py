# ==========================================
# EXPOPASS STAFF PORTAL
# AUTOMATION REPORT MANAGER
# ==========================================

import json
import re
import shutil
import html
import traceback

from datetime import datetime
from pathlib import Path
from collections import Counter

import pytest

from openpyxl import Workbook
from openpyxl.chart import DoughnutChart, Reference
from openpyxl.chart.series import DataPoint

from testcases import TEST_CASES

from utils.detailed_report import (
    add_detailed_report,
    style_table,
    pass_formula,
    execution_formula
)

from utils.step_tracker import (
    build_case_results,
    summarize_cases,
    summarize_modules
)


# ==========================================
# CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parents[1]

SCREENSHOT_DIR = ROOT_DIR / "screenshots"

RUN_ID = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

REPORT_DIR = (
    ROOT_DIR / "reports" / "runs" / RUN_ID
)

EVIDENCE_DIR = REPORT_DIR / "evidence"

TEST_RESULTS = []
STEP_RESULTS = []

BEFORE_SCREENSHOTS = {}
PENDING = {}

STATUS_COLORS = {
    "PASS": "16A34A",
    "FAIL": "DC2626",
    "SKIP": "D97706",
    "NOT EXECUTED": "94A3B8"
}

CASE_PATTERN = re.compile(
    r"^\[?(LOG|REG|PRF|EVT)-(\d{3})\]?"
    r"(?:\s*:\s*|\s+|$)"
)


# ==========================================
# MASK SENSITIVE INFORMATION
# ==========================================

def sanitize(value):

    text = str(value or "")

    text = re.sub(
        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
        "[EMAIL]",
        text
    )

    text = re.sub(
        r"(?<!\d)\d{6,}(?!\d)",
        "[REDACTED]",
        text
    )

    return text


def escape(value):

    return html.escape(
        str(value if value is not None else ""),
        quote=True
    )


# ==========================================
# SCREENSHOT TRACKING
# ==========================================

def screenshot_snapshot():

    if not SCREENSHOT_DIR.exists():

        return {}

    result = {}

    for path in SCREENSHOT_DIR.rglob("*.png"):

        try:

            if path.is_file():

                result[str(path)] = (
                    path.stat().st_mtime_ns
                )

        except OSError:

            continue

    return result


def collect_evidence(before, test_number):

    evidence = []

    current = screenshot_snapshot()

    target = (
        EVIDENCE_DIR /
        f"test_{test_number:03d}"
    )

    for filename, modified in current.items():

        if before.get(filename) == modified:

            continue

        source = Path(filename)

        relative = source.relative_to(
            SCREENSHOT_DIR
        )

        destination = target / relative

        try:

            destination.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            shutil.copy2(
                source,
                destination
            )

            evidence.append(
                destination.relative_to(
                    REPORT_DIR
                ).as_posix()
            )

        except OSError:

            print(
                "[REPORT WARNING] "
                "Cannot copy screenshot"
            )

    return evidence


# ==========================================
# MODULE MAPPING
# ==========================================

def get_module(nodeid):

    filename = Path(
        nodeid.split("::")[0]
    ).name

    modules = {
        "test_login.py":
            "Login & OTP Verification",

        "test_otp.py":
            "Login & OTP Verification",

        "test_access_control.py":
            "Login & OTP Verification",

        "test_register.py":
            "Registration",

        "test_profile.py":
            "Profile Management",

        "test_event_list.py":
            "Event List & Apply Event",

        "test_staff_e2e.py":
            "Staff End-to-End"
    }

    return modules.get(
        filename,
        "Other"
    )


# ==========================================
# PYTEST SESSION START
# ==========================================

def pytest_sessionstart(session):

    # Do not generate reports during collection.

    if session.config.option.collectonly:

        return

    TEST_RESULTS.clear()
    STEP_RESULTS.clear()

    BEFORE_SCREENSHOTS.clear()
    PENDING.clear()

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    EVIDENCE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\n" + "=" * 60)
    print("EXPOPASS AUTOMATION REPORT")
    print("=" * 60)

    print(f"[REPORT] Run ID: {RUN_ID}")
    print(f"[REPORT] Folder: {REPORT_DIR}")


def pytest_runtest_setup(item):

    BEFORE_SCREENSHOTS[item.nodeid] = (
        screenshot_snapshot()
    )


# ==========================================
# TEST CASE ID EXTRACTION
# ==========================================

def get_marker_ids(item):

    ids = []

    for marker in item.iter_markers("tc"):

        for arg in marker.args:

            case_id = str(arg).strip()

            if (
                case_id in TEST_CASES
                and case_id not in ids
            ):

                ids.append(case_id)

    return ids


def extract_id(message):

    match = CASE_PATTERN.match(
        message.strip()
    )

    if not match:

        return "", message

    case_id = (
        f"{match.group(1)}-"
        f"{match.group(2)}"
    )

    if case_id not in TEST_CASES:

        return "", message

    actual = message[
        match.end():
    ].strip()

    return case_id, actual


# ==========================================
# RECORD STEP RESULT
# ==========================================

def add_step(
    test_name,
    status,
    message,
    case_id=""
):

    message = sanitize(message)

    STEP_RESULTS.append({
        "test_name": test_name,
        "test_id": case_id,
        "step": (
            f"{case_id}: {message}"
            if case_id
            else message
        ),
        "actual": message,
        "status": status
    })


def collect_steps(test_name, output):

    recorded_ids = set()

    for line in output.splitlines():

        line = line.strip()

        match = re.match(
            r"^\[(PASS|FAIL|SKIP STEP|SKIP)\]"
            r"\s*(.+)$",
            line
        )

        if match:

            status = match.group(1)

            if status == "SKIP STEP":

                status = "SKIP"

            message = match.group(2).strip()

            case_id, actual = extract_id(
                message
            )

            if case_id:

                recorded_ids.add(case_id)

            add_step(
                test_name,
                status,
                actual or message,
                case_id
            )

            continue

        # E2E logs are not counted as
        # additional test case results.

        e2e_match = re.match(
            r"^\[E2E (COMPLETED|SKIPPED)\]"
            r"\s*(.+)$",
            line
        )

        if e2e_match:

            status = (
                "PASS"
                if e2e_match.group(1)
                == "COMPLETED"
                else "SKIP"
            )

            add_step(
                test_name,
                status,
                e2e_match.group(2)
            )

    return recorded_ids


# ==========================================
# FAILURE SCREENSHOT
# ==========================================

def capture_failure(item, phase):

    page = item.funcargs.get("page")

    if page is None:

        return

    try:

        if page.is_closed():

            return

        SCREENSHOT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        filename = (
            f"FAIL-{RUN_ID}-"
            f"{len(TEST_RESULTS) + 1}-"
            f"{phase}.png"
        )

        page.screenshot(
            path=str(
                SCREENSHOT_DIR / filename
            ),
            full_page=False,
            timeout=5000,
            mask=[
                page.locator("input"),
                page.locator("textarea")
            ]
        )

    except Exception:

        print(
            "[REPORT WARNING] "
            "Failure screenshot unavailable"
        )


# ==========================================
# PYTEST RESULT CAPTURE
# ==========================================

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):

    outcome = yield

    report = outcome.get_result()

    nodeid = item.nodeid

    if nodeid not in PENDING:

        PENDING[nodeid] = {
            "reports": [],
            "error": "",
            "phase": "",
            "output": ""
        }

    pending = PENDING[nodeid]

    pending["reports"].append(
        report
    )

    # capstdout normally accumulates
    # setup, call and teardown output.

    if report.capstdout:

        pending["output"] = (
            report.capstdout
        )

    if report.failed:

        pending["phase"] = report.when

        if call.excinfo:

            pending["error"] = (
                call.excinfo.type.__name__
            )

        else:

            pending["error"] = (
                "Test failure"
            )

        capture_failure(
            item,
            report.when
        )

    if report.when != "teardown":

        return

    reports = pending["reports"]

    if any(r.failed for r in reports):

        status = "FAIL"

    elif any(r.skipped for r in reports):

        status = "SKIP"

    elif any(
        r.when == "call" and r.passed
        for r in reports
    ):

        status = "PASS"

    else:

        status = "NOT EXECUTED"

    duration = round(
        sum(r.duration for r in reports),
        2
    )

    marker_ids = get_marker_ids(
        item
    )

    recorded_ids = collect_steps(
        nodeid,
        pending["output"]
    )

    # Fallback for a single explicitly
    # marked test case.
    #
    # Never infer PASS solely from
    # a successful Pytest script.

    if len(marker_ids) == 1:

        case_id = marker_ids[0]

        if case_id not in recorded_ids:

            if status == "FAIL":

                add_step(
                    nodeid,
                    "FAIL",
                    (
                        f'{pending["error"]} '
                        f'in {pending["phase"]}'
                    ),
                    case_id
                )

            elif status == "SKIP":

                add_step(
                    nodeid,
                    "SKIP",
                    "Pytest skipped this test case",
                    case_id
                )

        elif status == "FAIL":

            # Preserve failure if the
            # script fails after logging PASS.

            add_step(
                nodeid,
                "FAIL",
                (
                    f'{pending["error"]} '
                    f'in {pending["phase"]}'
                ),
                case_id
            )

    # Collect only screenshots created
    # or modified during this test.

    evidence = collect_evidence(
        BEFORE_SCREENSHOTS.get(
            nodeid,
            {}
        ),
        len(TEST_RESULTS) + 1
    )

    TEST_RESULTS.append({
        "test_id": ", ".join(marker_ids),
        "module": get_module(nodeid),
        "test_name": item.name,
        "nodeid": nodeid,
        "status": status,
        "duration": duration,
        "error": pending["error"],
        "phase": pending["phase"],
        "evidence": evidence
    })

    PENDING.pop(
        nodeid,
        None
    )

    BEFORE_SCREENSHOTS.pop(
        nodeid,
        None
    )


# ==========================================
# PYTEST SUMMARY
# ==========================================

def get_summary():

    counts = Counter(
        result["status"]
        for result in TEST_RESULTS
    )

    total = len(TEST_RESULTS)

    passed = counts["PASS"]
    failed = counts["FAIL"]

    executed = passed + failed

    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": counts["SKIP"],
        "not_executed": counts[
            "NOT EXECUTED"
        ],
        "executed": executed,

        "pass_rate": (
            passed / executed
            if executed
            else 0
        ),

        "execution_rate": (
            executed / total
            if total
            else 0
        ),

        "duration": round(
            sum(
                result["duration"]
                for result in TEST_RESULTS
            ),
            2
        )
    }


# ==========================================
# TEST TYPE SUMMARY
# ==========================================

def get_type_summary(results):

    groups = {}

    for result in results:

        test_type = str(
            result.get("type", "Unknown")
        )

        groups.setdefault(
            test_type,
            []
        ).append(result)

    return [
        {
            "type": test_type,
            **summarize_cases(cases)
        }
        for test_type, cases in groups.items()
    ]


# ==========================================
# JSON REPORT
# ==========================================

def generate_json(summary):

    results = build_case_results(
        STEP_RESULTS
    )

    data = {
        "project": "EXPOPASS Staff Portal",
        "environment": "DEV",
        "run_id": RUN_ID,

        "generated_at": (
            datetime.now().isoformat()
        ),

        "summary": summary,

        "test_results": TEST_RESULTS,

        "step_logs": STEP_RESULTS,

        "checkpoint_summary": (
            summarize_cases(results)
        ),

        "module_summary": (
            summarize_modules(results)
        ),

        "test_type_summary": (
            get_type_summary(results)
        ),

        "checkpoint_results": results
    }

    path = (
        REPORT_DIR / "test_results.json"
    )

    path.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=4
        ),
        encoding="utf-8"
    )


# ==========================================
# EXCEL TEXT SAFETY
# ==========================================

def append_text_row(sheet, values):

    sheet.append(values)

    for cell in sheet[sheet.max_row]:

        if isinstance(cell.value, str):

            cell.data_type = "s"


# ==========================================
# EXCEL PYTEST SUMMARY
# ==========================================

def create_pytest_summary(workbook, summary):
    sheet = workbook.active
    sheet.title = "Pytest Summary"
    passed, failed = summary["passed"], summary["failed"]
    executed = passed + failed
    for row in [
        ["Metric", "Result", "Description"],
        ["Project", "EXPOPASS Staff Portal", "Automated Web Testing"],
        ["Environment", "DEV", "Development Environment"],
        ["Run ID", RUN_ID, "Unique execution identifier"],
        ["Total Executed Scripts", executed, "Evaluated Pytest scripts"],
        ["PASS", passed, "Successful scripts"],
        ["FAIL", failed, "Failed scripts"],
        ["Pass Rate", passed / executed if executed else "N/A", pass_formula(summary)],
        ["Duration (Seconds)", summary["duration"], "Recorded execution duration"],
        ["Coverage", f'{executed}/{summary["total"]}', "Evaluated / recorded scripts"]
    ]:
        sheet.append(row)
    style_table(sheet, [32, 40, 65], auto_filter=False)
    sheet["B8"].number_format = "0.00%"
    if executed:
        chart = DoughnutChart()
        chart.title = "Pytest Results"
        chart.holeSize = 70
        chart.width, chart.height = 17, 11
        chart.add_data(Reference(sheet, min_col=2, min_row=6, max_row=7))
        chart.set_categories(Reference(sheet, min_col=1, min_row=6, max_row=7))
        for idx, color in enumerate(("16A34A", "DC2626")):
            point = DataPoint(idx=idx)
            point.graphicalProperties.solidFill = color
            chart.series[0].data_points.append(point)
        sheet.add_chart(chart, "E2")


# ==========================================
# EXCEL TEST REPORT
# ==========================================

def create_test_report(workbook):

    sheet = workbook.create_sheet(
        "Test Report"
    )

    sheet.append([
        "No.",
        "Test Case ID",
        "Module",
        "Test Name",
        "Status",
        "Duration (s)",
        "Error Type",
        "Failure Phase",
        "Evidence"
    ])

    for index, result in enumerate(
        [result for result in TEST_RESULTS if result["status"] in ("PASS", "FAIL")],
        start=1
    ):

        evidence = result["evidence"]

        append_text_row(
            sheet,
            [
                index,
                result["test_id"],
                result["module"],
                result["test_name"],
                result["status"],
                result["duration"],
                result["error"],
                result["phase"],
                f"{len(evidence)} screenshot(s)"
            ]
        )

        if evidence:

            sheet.cell(
                sheet.max_row,
                9
            ).hyperlink = evidence[0]

    style_table(
        sheet,
        [
            8, 22, 32, 55, 20,
            16, 30, 18, 25
        ]
    )


# ==========================================
# EXCEL STEP REPORT
# ==========================================

def create_step_report(workbook):

    sheet = workbook.create_sheet(
        "Step Report"
    )

    sheet.append([
        "No.",
        "Test Case ID",
        "Test Name",
        "Actual Result / Step",
        "Status"
    ])

    for index, step in enumerate(
        [step for step in STEP_RESULTS if step["status"] in ("PASS", "FAIL")],
        start=1
    ):

        append_text_row(
            sheet,
            [
                index,
                step.get("test_id", ""),
                step["test_name"],
                step["actual"],
                step["status"]
            ]
        )

    style_table(
        sheet,
        [8, 20, 65, 85, 22],
        row_height=48
    )


# ==========================================
# EXCEL SCREENSHOT EVIDENCE
# ==========================================

def create_evidence_sheet(workbook):

    sheet = workbook.create_sheet(
        "Evidence"
    )

    sheet.append([
        "No.",
        "Test Name",
        "Screenshot",
        "Preview"
    ])

    index = 0

    for result in TEST_RESULTS:

        for relative_path in result["evidence"]:

            image_path = (
                REPORT_DIR / relative_path
            )

            if not image_path.is_file():

                continue

            index += 1

            append_text_row(
                sheet,
                [
                    index,
                    result["test_name"],
                    image_path.name,
                    ""
                ]
            )

            row = sheet.max_row

            sheet.cell(
                row,
                3
            ).hyperlink = relative_path

            sheet.cell(row, 4, "เปิดภาพจากโฟลเดอร์ evidence")
            sheet.cell(row, 4).hyperlink = relative_path

    # Preserve image row heights.

    heights = {
        row: dimension.height
        for row, dimension
        in sheet.row_dimensions.items()
    }

    style_table(
        sheet,
        [8, 55, 48, 95]
    )

    for row, height in heights.items():

        if height:

            sheet.row_dimensions[
                row
            ].height = height

    if index == 0:

        sheet.append([
            "",
            "No screenshot evidence recorded",
            "",
            ""
        ])


# ==========================================
# GENERATE EXCEL
# ==========================================

def embed_checkpoint_images(workbook):
    from io import BytesIO
    from PIL import Image as PILImage
    from openpyxl.drawing.image import Image as ExcelImage
    from openpyxl.styles import Font, PatternFill, Alignment
    for name in ("Checkpoint Report", "Failed Checkpoints"):
        if name not in workbook.sheetnames:
            continue
        sheet = workbook[name]
        sheet.cell(1, 8, "Screenshot Evidence")
        sheet.cell(1, 8).font = Font(name="Tahoma", bold=True, color="FFFFFF")
        sheet.cell(1, 8).fill = PatternFill("solid", fgColor="172554")
        sheet.cell(1, 8).alignment = Alignment(horizontal="center", wrap_text=True)
        sheet.column_dimensions["H"].width = 40
        for row in range(2, sheet.max_row + 1):
            cid, status = sheet.cell(row, 1).value, sheet.cell(row, 7).value
            if cid not in TEST_CASES:
                continue
            paths = checkpoint_paths(cid, status)
            if not paths:
                sheet.cell(row, 8, "—" if status == "NOT EXECUTED" else "ไม่มีภาพที่ตรงกับ Test Case ID")
                continue
            # One compressed thumbnail per checkpoint; all originals remain in HTML.
            try:
                with PILImage.open(REPORT_DIR / paths[0]) as source:
                    image = source.convert("RGB")
                    image.thumbnail((260, 140))
                    buffer = BytesIO()
                    image.save(buffer, format="JPEG", quality=75)
                    buffer.seek(0)
                sheet.add_image(ExcelImage(buffer), f"H{row}")
                sheet.row_dimensions[row].height = max(sheet.row_dimensions[row].height or 0, image.height * .75 + 8)
            except (OSError, ValueError):
                sheet.cell(row, 8, "ไม่สามารถอ่านภาพหลักฐานได้")
        if sheet.auto_filter.ref:
            sheet.auto_filter.ref = f"A1:H{sheet.max_row}"


def generate_excel(summary):

    workbook = Workbook()

    create_pytest_summary(
        workbook,
        summary
    )

    create_test_report(
        workbook
    )

    create_step_report(
        workbook
    )

    create_evidence_sheet(
        workbook
    )

    add_detailed_report(
        workbook,
        STEP_RESULTS
    )
    embed_checkpoint_images(workbook)

    workbook.active = 0

    path = (
        REPORT_DIR /
        "automation_report.xlsx"
    )

    workbook.save(path)


# ==========================================
# HTML HELPERS
# ==========================================

def status_badge(status):

    color = STATUS_COLORS.get(
        status,
        "64748B"
    )

    return (
        f'<span class="status" '
        f'style="color:#{color};'
        f'background:#{color}18">'
        f'{escape(status)}</span>'
    )


def rate_text(summary, name):

    if name == "pass_rate":

        denominator = (
            summary["passed"]
            + summary["failed"]
        )

        numerator = summary["passed"]

    else:

        denominator = summary["total"]

        numerator = (
            summary["passed"]
            + summary["failed"]
        )

    if denominator == 0:

        return "N/A"

    return (
        f"{numerator / denominator * 100:.2f}%"
    )


def html_table(headers, rows):

    header_html = "".join(
        f"<th>{escape(header)}</th>"
        for header in headers
    )

    body_html = "".join(
        "<tr>"
        + "".join(
            f"<td>{cell}</td>"
            for cell in row
        )
        + "</tr>"
        for row in rows
    )

    return (
        '<div class="table-wrap">'
        '<table>'
        f'<thead><tr>{header_html}</tr></thead>'
        f'<tbody>{body_html}</tbody>'
        '</table></div>'
    )


def metric_cards(summary, scripts=False):
    executed = summary["passed"] + summary["failed"]
    metrics = [
        ("Total Executed Scripts" if scripts else "Total Executed", executed, "#304FC9"),
        ("PASS", summary["passed"], "#16A34A"),
        ("FAIL", summary["failed"], "#DC2626"),
        ("Pass Rate", rate_text(summary, "pass_rate"), "#16A34A")
    ]
    if not scripts:
        metrics.insert(0, ("Total Test Cases", summary["total"], "#304FC9"))
        metrics.extend([("NOT EXECUTED", summary["not_executed"], "#64748B"), ("Execution Rate", rate_text(summary, "execution_rate"), "#304FC9")])
    return (
        '<div class="metrics">' +
        "".join(
            f'<div class="metric"><div>{escape(label)}</div>'
            f'<strong style="color:{color}">{escape(value)}</strong></div>'
            for label, value, color in metrics
        ) + '</div>'
    )


# ==========================================
# HTML STATUS CHART
# ==========================================

def status_chart(summary, scripts=False):
    passed, failed = summary["passed"], summary["failed"]
    total = passed + failed
    if not total:
        return '<p class="muted">No evaluated results.</p>'
    percent = passed / total * 100
    gradient = (
        f"conic-gradient(#16A34A 0% {percent:.6f}%, "
        f"#DC2626 {percent:.6f}% 100%)"
    )
    legend = "".join(
        f'<div class="legend-item"><span class="dot" '
        f'style="background:#{STATUS_COLORS[status]}"></span>'
        f'<span>{status}</span><b>{count}</b></div>'
        for status, count in [("PASS", passed), ("FAIL", failed)]
    )
    label = "Executed Scripts" if scripts else "Executed Cases"
    return (
        '<div class="chart-layout">'
        f'<div class="donut" style="background:{gradient}">'
        f'<div class="donut-center"><strong>{total}</strong>'
        f'<small>{label}</small></div></div>'
        f'<div class="legend">{legend}</div></div>'
    )


# ==========================================
# HTML CHECKPOINT TABLE
# ==========================================

def checkpoint_paths(case_id, status):
    if status == "NOT EXECUTED":
        return []
    pattern = re.compile(r"(?<![A-Za-z0-9])" + re.escape(case_id) + r"(?![A-Za-z0-9])", re.I)
    paths = sorted({path for result in TEST_RESULTS
                    for path in result.get("evidence", [])
                    if pattern.search(Path(path).name) and (REPORT_DIR / path).is_file()})
    return paths


def checkpoint_evidence(case_id, status):
    if status == "NOT EXECUTED":
        return "—"
    paths = checkpoint_paths(case_id, status)
    if not paths:
        return "ไม่มีภาพที่ตรงกับ Test Case ID"
    return "".join(
        f'<a href="{escape(path)}" target="_blank" rel="noopener" '
        f'title="{escape(Path(path).name)}"><img src="{escape(path)}" '
        f'alt="{escape(Path(path).name)}" loading="lazy" '
        'style="width:140px;max-width:100%;height:auto;display:block;margin:4px 0;border-radius:4px"></a>'
        for path in paths
    )


def checkpoint_table(results):
    headers = ["Test Case ID", "Test Scenario", "Test Condition", "Test Data", "Expected Result", "Actual Result", "Status", "Screenshot Evidence"]
    sections = []
    for module in dict.fromkeys(r["module"] for r in results):
        rows = []
        for r in results:
            if r["module"] != module:
                continue
            rows.append([escape(r[k]) for k in ("test_id", "scenario", "condition", "test_data", "expected", "actual")] + [status_badge(r["status"]), checkpoint_evidence(r["test_id"], r["status"])])
        sections.append(f"<h3>{escape(module)}</h3>" + html_table(headers, rows))
    return "".join(sections) or "<p>No results recorded.</p>"


# ==========================================
# HTML MODULE SUMMARY
# ==========================================

def module_table(modules):
    rows = []
    for group in modules:
        executed = group["passed"] + group["failed"]
        rows.append([
            escape(group["module"]),
            escape(executed),
            escape(group["passed"]),
            escape(group["failed"]),
            escape(rate_text(group, "pass_rate")),
            escape(f'{executed}/{group["total"]}'),
            escape(rate_text(group, "execution_rate"))
        ])
    return html_table(
        ["Module", "Total Executed", "PASS", "FAIL",
         "Pass Rate", "Coverage", "Execution Rate"], rows
    )


# ==========================================
# HTML TEST TYPE SUMMARY
# ==========================================

def type_table(results):
    rows = []
    for group in get_type_summary(results):
        executed = group["passed"] + group["failed"]
        rows.append([
            escape(group["type"]),
            escape(executed),
            escape(group["passed"]),
            escape(group["failed"]),
            escape(rate_text(group, "pass_rate")),
            escape(f'{executed}/{group["total"]}'),
            escape(rate_text(group, "execution_rate"))
        ])
    return html_table(
        ["Test Type", "Total Executed", "PASS", "FAIL",
         "Pass Rate", "Coverage", "Execution Rate"], rows
    )


# ==========================================
# HTML PYTEST TABLE
# ==========================================

def build_pytest_table():

    rows = []

    for result in TEST_RESULTS:

        if result["status"] not in ("PASS", "FAIL"):
            continue

        rows.append([
            escape(result["test_id"]),
            escape(result["module"]),
            escape(result["test_name"]),
            status_badge(result["status"]),
            escape(result["duration"]),
            escape(result["error"]),
            escape(result["phase"]),
            escape(len(result["evidence"]))
        ])

    return html_table(
        [
            "Test Case ID",
            "Module",
            "Test Name",
            "Status",
            "Duration (s)",
            "Error",
            "Phase",
            "Screenshots"
        ],
        rows
    )


# ==========================================
# HTML STEP TABLE
# ==========================================

def step_table():

    rows = []

    for step in STEP_RESULTS:

        if step["status"] not in ("PASS", "FAIL"):
            continue

        rows.append([
            escape(step.get("test_id", "")),
            escape(step["test_name"]),
            escape(step["actual"]),
            status_badge(step["status"])
        ])

    return html_table(
        [
            "Test Case ID",
            "Test Name",
            "Actual Result / Step",
            "Status"
        ],
        rows
    )


# ==========================================
# HTML SCREENSHOT GALLERY
# ==========================================

def evidence_gallery():

    cards = []

    for result in TEST_RESULTS:

        for relative_path in result["evidence"]:

            path = escape(
                relative_path
            )

            filename = escape(
                Path(relative_path).name
            )

            test_name = escape(
                result["test_name"]
            )

            cards.append(
                '<div class="evidence-card">'
                f'<a href="{path}" '
                'target="_blank" '
                'rel="noopener">'
                f'<img src="{path}" '
                f'alt="{filename}" '
                'loading="lazy">'
                '</a>'
                f'<b>{filename}</b>'
                f'<small>{test_name}</small>'
                '</div>'
            )

    if not cards:

        return (
            '<p class="muted">'
            'No screenshot evidence recorded.'
            '</p>'
        )

    return (
        '<div class="gallery">'
        + "".join(cards)
        + '</div>'
    )


# ==========================================
# GENERATE HTML
# ==========================================

def generate_html(summary):

    results = build_case_results(
        STEP_RESULTS
    )

    checkpoint_summary = summarize_cases(
        results
    )

    modules = summarize_modules(
        results
    )

    failed = [
        case
        for case in results
        if case["status"] == "FAIL"
    ]


    css = """
    * {
        box-sizing: border-box;
    }

    body {
        margin: 0;
        background: #F1F5F9;
        color: #172554;
        font-family: Tahoma, Arial, sans-serif;
        font-size: 14px;
    }

    header {
        background: #172554;
        color: white;
        padding: 36px;
    }

    header h1 {
        margin: 0 0 12px;
        font-size: 30px;
    }

    header p {
        margin: 6px 0;
        color: #CBD5E1;
    }

    main {
        max-width: 1600px;
        margin: auto;
        padding: 24px;
    }

    section {
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 24px;
    }

    h2 {
        margin-top: 0;
        font-size: 21px;
    }

    .metrics {
        display: grid;
        grid-template-columns:
            repeat(auto-fit, minmax(130px, 1fr));
        gap: 14px;
        margin-bottom: 24px;
    }

    .metric {
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 18px;
        background: #F8FAFC;
    }

    .metric strong {
        display: block;
        margin-top: 10px;
        font-size: 30px;
    }

    .chart-layout {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 40px;
        margin: 30px 0;
    }

    .donut {
        width: 230px;
        height: 230px;
        border-radius: 50%;
        display: grid;
        place-items: center;
    }

    .donut-center {
        width: 165px;
        height: 165px;
        border-radius: 50%;
        background: white;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }

    .donut-center strong {
        font-size: 42px;
    }

    .legend {
        min-width: 220px;
    }

    .legend-item {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 10px 0;
    }

    .legend-item b {
        margin-left: auto;
    }

    .dot {
        width: 12px;
        height: 12px;
        border-radius: 3px;
    }

    .formula {
        background: #F8FAFC;
        border-left: 4px solid #304FC9;
        padding: 16px;
        margin: 12px 0;
    }

    .table-wrap {
        overflow-x: auto;
    }

    table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
    }

    th {
        background: #172554;
        color: white;
        text-align: left;
        padding: 14px;
    }

    td {
        padding: 12px;
        border-bottom: 1px solid #E2E8F0;
        vertical-align: top;
        overflow-wrap: anywhere;
    }

    tr:nth-child(even) {
        background: #F8FAFC;
    }

    .status {
        display: inline-block;
        padding: 6px 10px;
        border-radius: 5px;
        font-weight: bold;
        white-space: nowrap;
    }

    .gallery {
        display: grid;
        grid-template-columns:
            repeat(auto-fit, minmax(260px, 1fr));
        gap: 20px;
    }

    .evidence-card {
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px;
        overflow: hidden;
    }

    .evidence-card img {
        width: 100%;
        height: 220px;
        object-fit: contain;
        background: #F1F5F9;
        border-radius: 6px;
    }

    .evidence-card b,
    .evidence-card small {
        display: block;
        margin-top: 10px;
        overflow-wrap: anywhere;
    }

    .muted {
        color: #64748B;
    }

    footer {
        text-align: center;
        padding: 24px;
        color: #64748B;
    }

    @media print {
        body {
            background: white;
        }

        section {
            break-inside: avoid;
        }
    }
    """

    content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport"
              content="width=device-width,
                       initial-scale=1">
        <title>
            EXPOPASS Automation Report
        </title>
        <style>{css}</style>
    </head>

    <body>

    <header>
        <h1>EXPOPASS Automation Report</h1>
        <p>Staff Portal | Development Environment</p>
        <p>Run ID: {escape(RUN_ID)}</p>
        <p>Generated: {
            escape(
                datetime.now().strftime(
                    "%d/%m/%Y %H:%M:%S"
                )
            )
        }</p>
    </header>

    <main>

    <section>
        <h2>01. Test Execution Summary</h2>

        {metric_cards(checkpoint_summary)}

        {status_chart(checkpoint_summary)}

        <div class="formula">
            <b>Pass Rate</b>
            <p>PASS / (PASS + FAIL) × 100</p>
            <strong>
                {escape(
                    pass_formula(checkpoint_summary)
                )}
            </strong>
        </div>

        <div class="formula">
            <b>Execution Rate</b>
            <p>(PASS + FAIL) / Planned Test Cases × 100</p>
            <strong>
                {escape(
                    execution_formula(
                        checkpoint_summary
                    )
                )}
            </strong>
        </div>

        <p class="muted">
            Only evaluated cases are listed. Coverage is calculated against the full test catalog. Full execution data is retained in JSON.
        </p>
    </section>

    <section>
        <h2>02. Module Summary</h2>
        {module_table(modules)}
    </section>

    <section>
        <h2>03. Test Type Summary</h2>
        {type_table(results)}
    </section>

    <section>
        <h2>04. Detailed Test Case Results</h2>
        <p>PASS: ผลการตรวจสอบผ่านตามเงื่อนไขที่ชุดคำสั่งตรวจสอบจริง | FAIL: ผลการตรวจสอบไม่ผ่านหรือไม่สามารถยืนยันได้ | NOT EXECUTED: ยังไม่ได้ทดสอบ</p>
        {checkpoint_table(results)}
    </section>

    <section>
        <h2>05. Failed Checkpoints</h2>

        {
            checkpoint_table(failed)
            if failed
            else '<p>No failed test cases recorded.</p>'
        }
    </section>



    <section>
        <h2>06. Pytest Execution Summary</h2>

        {metric_cards(summary, scripts=True)}

        {status_chart(summary, scripts=True)}

        <p>
            Total recorded duration:
            {escape(summary["duration"])} seconds
        </p>

        <p class="muted">
            Pytest scripts and test case IDs
            are counted separately.
        </p>
    </section>

    <section>
        <h2>07. Pytest Test Report</h2>
        {build_pytest_table()}
    </section>

    <section>
        <h2>08. Step Report</h2>
        {step_table()}
    </section>


    </main>

    <footer>
        EXPOPASS Staff Portal |
        Automated Web Testing System
    </footer>

    </body>
    </html>
    """

    path = (
        REPORT_DIR /
        "automation_report.html"
    )

    path.write_text(
        content,
        encoding="utf-8"
    )


# ==========================================
# PYTEST SESSION FINISH
# ==========================================

def pytest_sessionfinish(
    session,
    exitstatus
):

    # Skip report generation when
    # pytest is only collecting tests.

    if session.config.option.collectonly:

        return

    summary = get_summary()

    results = build_case_results(
        STEP_RESULTS
    )

    checkpoint_summary = summarize_cases(
        results
    )

    generated = {}

    generators = [
        ("JSON", generate_json),
        ("HTML", generate_html),
        ("Excel", generate_excel)
    ]

    for name, generator in generators:

        try:

            generator(summary)

            generated[name] = True

            print(
                f"[REPORT] {name} generated"
            )

        except Exception as error:

            generated[name] = False

            print(
                f"[REPORT ERROR] {name}: "
                f"{type(error).__name__}: "
                f"{sanitize(error)}"
            )

            # Show the exact source line
            # for report debugging.

            for frame in traceback.extract_tb(
                error.__traceback__
            ):

                print(
                    f"  {Path(frame.filename).name}:"
                    f"{frame.lineno} "
                    f"in {frame.name}"
                )

    print("\n" + "=" * 60)
    print("AUTOMATION EXECUTION SUMMARY")
    print("=" * 60)

    print("\nPYTEST RESULTS")

    print(
        f'Total Executed : {summary["passed"] + summary["failed"]}'
    )

    print(
        f'PASS         : {summary["passed"]}'
    )

    print(
        f'FAIL         : {summary["failed"]}'
    )



    print(
        "Pass Rate    : "
        + rate_text(summary, "pass_rate")
    )

    print(
        f'Duration     : {summary["duration"]}s'
    )

    print("\nCHECKPOINT RESULTS")

    print(
        f'Total Executed : '
        f'{checkpoint_summary["passed"] + checkpoint_summary["failed"]}'
    )

    print(
        f'PASS         : '
        f'{checkpoint_summary["passed"]}'
    )

    print(
        f'FAIL         : '
        f'{checkpoint_summary["failed"]}'
    )



    print(
        "Pass Rate    : "
        + rate_text(
            checkpoint_summary,
            "pass_rate"
        )
    )

    print(
        "Execution    : "
        + rate_text(
            checkpoint_summary,
            "execution_rate"
        )
    )

    print("\nCALCULATION")

    print(
        pass_formula(
            checkpoint_summary
        )
    )

    print(
        execution_formula(
            checkpoint_summary
        )
    )

    print("\nREPORT FILES")

    for name, success in generated.items():

        label = (
            "SUCCESS"
            if success
            else "ERROR"
        )

        print(
            f"[{label}] {name}"
        )

    print(
        f"\nReport Folder: {REPORT_DIR}"
    )

    print("=" * 60)

    if not all(generated.values()):

        print(
            "[REPORT WARNING] "
            "Some report files could not be generated."
        )
