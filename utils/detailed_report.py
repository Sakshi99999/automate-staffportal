# ==========================================
# EXPOPASS STAFF PORTAL
# DETAILED AUTOMATION REPORT
# ==========================================

from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment,
    Border,
    Side
)

from openpyxl.chart import (
    DoughnutChart,
    BarChart,
    Reference
)

from openpyxl.chart.series import DataPoint
from openpyxl.utils import get_column_letter

from utils.step_tracker import (
    build_case_results,
    summarize_cases,
    summarize_modules
)


# ==========================================
# REPORT THEME
# ==========================================

NAVY = "172554"
BLUE = "304FC9"
WHITE = "FFFFFF"
LIGHT_BLUE = "EFF6FF"
BORDER_COLOR = "E2E8F0"

COLORS = {
    "PASS": "16A34A",
    "FAIL": "DC2626",
    "SKIP": "D97706",
    "NOT EXECUTED": "94A3B8"
}

FILLS = {
    "PASS": "DCFCE7",
    "FAIL": "FEE2E2",
    "SKIP": "FEF3C7",
    "NOT EXECUTED": "E5E7EB"
}


# ==========================================
# TABLE STYLING
# ==========================================

def style_table(
    sheet,
    widths,
    row_height=42,
    auto_filter=True
):

    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = "A2"

    thin_border = Side(
        style="thin",
        color=BORDER_COLOR
    )

    for row in sheet.iter_rows():

        for cell in row:

            cell.font = Font(
                name="Tahoma",
                size=11,
                color=NAVY
            )

            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

            cell.border = Border(
                bottom=thin_border
            )

            if cell.row == 1:

                cell.fill = PatternFill(
                    "solid",
                    fgColor=NAVY
                )

                cell.font = Font(
                    name="Tahoma",
                    bold=True,
                    color=WHITE,
                    size=11
                )

                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center",
                    wrap_text=True
                )

            elif (
                isinstance(cell.value, str)
                and cell.value in FILLS
            ):

                cell.fill = PatternFill(
                    "solid",
                    fgColor=FILLS[cell.value]
                )

                cell.font = Font(
                    name="Tahoma",
                    bold=True,
                    color=COLORS[cell.value],
                    size=11
                )

            elif cell.row % 2 == 0:

                cell.fill = PatternFill(
                    "solid",
                    fgColor="F1F5F9"
                )

            if (
                cell.row > 1
                and (
                    isinstance(
                        cell.value,
                        (int, float)
                    )
                    or cell.data_type == "f"
                )
            ):

                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center",
                    wrap_text=True
                )

        sheet.row_dimensions[
            row[0].row
        ].height = (
            34
            if row[0].row == 1
            else row_height
        )

    for index, width in enumerate(
        widths,
        start=1
    ):

        sheet.column_dimensions[
            get_column_letter(index)
        ].width = width

    if auto_filter:

        sheet.auto_filter.ref = (
            sheet.dimensions
        )


# ==========================================
# FORMULA DESCRIPTION
# ==========================================

def pass_formula(summary):

    passed = summary["passed"]
    failed = summary["failed"]

    executed = passed + failed

    if executed == 0:

        return (
            "PASS / (PASS + FAIL) × 100 "
            "= N/A (0/0)"
        )

    rate = (
        passed / executed
    ) * 100

    return (
        f"{passed} / ({passed} + {failed}) "
        f"× 100 = {rate:.2f}% "
        f"({passed}/{executed})"
    )


def execution_formula(summary):

    passed = summary["passed"]
    failed = summary["failed"]
    total = summary["total"]

    executed = passed + failed

    if total == 0:

        return (
            "(PASS + FAIL) / Total × 100 "
            "= N/A (0/0)"
        )

    rate = (
        executed / total
    ) * 100

    return (
        f"({passed} + {failed}) / {total} "
        f"× 100 = {rate:.2f}% "
        f"({executed}/{total})"
    )


# ==========================================
# SAFE SHEET CREATION
# ==========================================

def create_sheet(
    workbook,
    title,
    index=None
):

    if title in workbook.sheetnames:

        del workbook[title]

    if index is None:

        return workbook.create_sheet(
            title
        )

    return workbook.create_sheet(
        title,
        index
    )


# ==========================================
# TEST CASE SUMMARY
# ==========================================

def create_checkpoint_summary(workbook, summary, step_results):
    sheet = create_sheet(workbook, "Checkpoint Summary", 0)
    passed, failed, planned = summary["passed"], summary["failed"], summary["total"]
    executed = passed + failed
    for row in [
        ["Metric", "Result", "Calculation / Description"],
        ["Total Executed", executed, "PASS + FAIL"],
        ["PASS", passed, "ผ่านการทดสอบ"],
        ["FAIL", failed, "ไม่ผ่านการทดสอบ"],
        ["Pass Rate", passed / executed if executed else "N/A", pass_formula(summary)],
        ["Planned Test Cases", planned, "จำนวน Test Case ใน Catalog"],
        ["Coverage", f"{executed}/{planned}", "Evaluated / Planned"],
        ["Execution Rate", executed / planned if planned else "N/A", execution_formula(summary)],
        ["Report Scope", "PASS / FAIL", "Full execution data is retained in JSON"]
    ]:
        sheet.append(row)
    style_table(sheet, [32, 26, 80], auto_filter=False)
    sheet["B5"].number_format = "0.00%"
    sheet["B8"].number_format = "0.00%"
    if executed:
        chart = DoughnutChart()
        chart.title = "Test Execution Results"
        chart.holeSize = 70
        chart.width, chart.height = 17, 11
        chart.add_data(Reference(sheet, min_col=2, min_row=3, max_row=4))
        chart.set_categories(Reference(sheet, min_col=1, min_row=3, max_row=4))
        for idx, color in enumerate(("16A34A", "DC2626")):
            point = DataPoint(idx=idx)
            point.graphicalProperties.solidFill = color
            chart.series[0].data_points.append(point)
        sheet.add_chart(chart, "E2")
    return sheet


# ==========================================
# MODULE SUMMARY
# ==========================================

def create_module_summary(workbook, modules):
    return create_group_summary(workbook, "Module Summary", "Module", modules, "module", 1)


# ==========================================
# TEST TYPE SUMMARY
# ==========================================

def create_test_type_summary(workbook, results):
    groups = {}
    for result in results:
        groups.setdefault(result.get("type", "Unknown"), []).append(result)
    summaries = [{"type": name, **summarize_cases(cases)} for name, cases in groups.items()]
    return create_group_summary(workbook, "Test Type Summary", "Test Type", summaries, "type", 2)


def create_group_summary(workbook, title, label, summaries, key, index):
    sheet = create_sheet(workbook, title, index)
    sheet.append([label, "Total Executed", "PASS", "FAIL", "Pass Rate",
                  "Coverage", "Execution Rate"])
    for group in summaries:
        passed, failed, planned = group["passed"], group["failed"], group["total"]
        executed = passed + failed
        sheet.append([
            group[key], executed, passed, failed,
            passed / executed if executed else "N/A",
            f"{executed}/{planned}",
            executed / planned if planned else "N/A"
        ])
        row = sheet.max_row
        sheet.cell(row, 5).number_format = "0.00%"
        sheet.cell(row, 7).number_format = "0.00%"
    style_table(sheet, [36, 20, 14, 14, 18, 18, 20])
    if sheet.max_row > 1:
        chart = BarChart()
        chart.type = "col"
        chart.title = "Evaluated Test Results"
        chart.y_axis.title = "Test Cases"
        chart.width, chart.height = 18, 11
        chart.add_data(Reference(sheet, min_col=3, max_col=4,
                                 min_row=1, max_row=sheet.max_row),
                       titles_from_data=True)
        chart.set_categories(Reference(sheet, min_col=1, min_row=2, max_row=sheet.max_row))
        for series, color in zip(chart.series, ("16A34A", "DC2626")):
            series.graphicalProperties.solidFill = color
        sheet.add_chart(chart, "A" + str(sheet.max_row + 3))
    return sheet


# ==========================================
# CHECKPOINT REPORT HEADERS
# ==========================================

REPORT_HEADERS = [
    "No.",
    "Test Case ID",
    "Module",
    "Test Type",
    "Test Scenario",
    "Expected Result",
    "Actual Result",
    "Status"
]

REPORT_WIDTHS = [
    8,
    18,
    32,
    22,
    48,
    55,
    65,
    22
]


# ==========================================
# CHECKPOINT REPORT
# ==========================================

def append_case(
    sheet,
    index,
    result
):

    sheet.append([
        index,
        result["test_id"],
        result["module"],
        result.get("type", "Unknown"),
        result["scenario"],
        result["expected"],
        result.get("actual", ""),
        result["status"]
    ])

    # Treat text as literal values.
    # Prevent formula interpretation in log text.

    row = sheet.max_row

    for column in range(
        2,
        9
    ):

        cell = sheet.cell(
            row,
            column
        )

        if isinstance(
            cell.value,
            str
        ):

            cell.data_type = "s"


def create_checkpoint_report(
    workbook,
    results
):

    sheet = create_sheet(
        workbook,
        "Checkpoint Report",
        3
    )

    sheet.append(
        REPORT_HEADERS
    )

    for index, result in enumerate(
        results,
        start=1
    ):

        append_case(
            sheet,
            index,
            result
        )

    style_table(
        sheet,
        REPORT_WIDTHS,
        row_height=65
    )

    sheet.freeze_panes = "E2"

    return sheet


# ==========================================
# FAILED CHECKPOINTS
# ==========================================

def create_failed_checkpoints(
    workbook,
    results
):

    sheet = create_sheet(
        workbook,
        "Failed Checkpoints"
    )

    sheet.append(
        REPORT_HEADERS
    )

    failed_cases = [
        case
        for case in results
        if case["status"] == "FAIL"
    ]

    for index, result in enumerate(
        failed_cases,
        start=1
    ):

        append_case(
            sheet,
            index,
            result
        )

    style_table(
        sheet,
        REPORT_WIDTHS,
        row_height=65
    )

    if not failed_cases:

        sheet.merge_cells("A2:H2")

        sheet["A2"] = (
            "No failed test cases recorded."
        )

        sheet["A2"].font = Font(
            name="Tahoma",
            bold=True,
            color=NAVY,
            size=12
        )

        sheet["A2"].alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

        sheet["A2"].fill = PatternFill(
            "solid",
            fgColor="F1F5F9"
        )

        sheet.row_dimensions[2].height = 36

        sheet.auto_filter.ref = None

    return sheet


# ==========================================
# PENDING TEST CASES
# ==========================================



# ==========================================
# MAIN DETAILED REPORT FUNCTION
# ==========================================

def add_detailed_report(workbook, step_results):
    step_results = list(step_results or [])
    all_results = build_case_results(step_results)
    results = [result for result in all_results if result["status"] in ("PASS", "FAIL")]
    summary = summarize_cases(all_results)
    assert len(results) == summary["passed"] + summary["failed"], "Inconsistent evaluated results"
    create_checkpoint_summary(workbook, summary, step_results)
    create_module_summary(workbook, summarize_modules(all_results))
    create_test_type_summary(workbook, all_results)
    create_checkpoint_report(workbook, results)
    create_failed_checkpoints(workbook, results)
    if "Pending Checkpoints" in workbook.sheetnames:
        del workbook["Pending Checkpoints"]
    workbook.active = 0
    print("[REPORT] PASS/FAIL detailed report generated", flush=True)
    return summary
