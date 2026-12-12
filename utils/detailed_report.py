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

def create_checkpoint_summary(
    workbook,
    summary,
    step_results
):

    sheet = create_sheet(
        workbook,
        "Checkpoint Summary",
        0
    )

    sheet.append([
        "Metric",
        "Result",
        "Calculation / Description"
    ])

    sheet.append([
        "Total Test Cases",
        summary["total"],
        "PASS + FAIL + SKIP + NOT EXECUTED"
    ])

    sheet.append([
        "PASS",
        summary["passed"],
        "ผ่านการทดสอบ"
    ])

    sheet.append([
        "FAIL",
        summary["failed"],
        "ไม่ผ่านการทดสอบ"
    ])

    sheet.append([
        "SKIP",
        summary["skipped"],
        "ข้ามการทดสอบเนื่องจากเงื่อนไข"
    ])

    sheet.append([
        "NOT EXECUTED",
        summary["not_executed"],
        "ยังไม่ได้ดำเนินการหรือไม่มีผลยืนยัน"
    ])

    sheet.append([
        "Executed",
        "=SUM(B3:B4)",
        (
            f'{summary["passed"]} + '
            f'{summary["failed"]} = '
            f'{summary["executed"]}'
        )
    ])

    sheet.append([
        "Pass Rate",
        '=IF(B7=0,"N/A",B3/B7)',
        pass_formula(summary)
    ])

    sheet.append([
        "Execution Rate",
        '=IF(B2=0,"N/A",B7/B2)',
        execution_formula(summary)
    ])

    sheet.append([
        "Recorded Step Logs",
        len(step_results),
        "จำนวน Log ที่ได้รับจากการทดสอบ"
    ])

    sheet.append([
        "Pass Rate Definition",
        "PASS / Executed",
        "ไม่นำ SKIP และ NOT EXECUTED มาคำนวณ"
    ])

    sheet.append([
        "Execution Rate Definition",
        "Executed / Total",
        "Executed = PASS + FAIL"
    ])

    style_table(
        sheet,
        [32, 25, 75],
        row_height=38,
        auto_filter=False
    )

    sheet["B8"].number_format = "0.00%"
    sheet["B9"].number_format = "0.00%"

    # Highlight key metrics.

    for row in (2, 7, 8, 9):

        sheet.cell(row, 2).fill = PatternFill(
            "solid",
            fgColor=LIGHT_BLUE
        )

        sheet.cell(row, 2).font = Font(
            name="Tahoma",
            size=15,
            bold=True,
            color=BLUE
        )

    # Status colors.

    for row, status in enumerate(
        COLORS,
        start=3
    ):

        sheet.cell(row, 2).fill = PatternFill(
            "solid",
            fgColor=FILLS[status]
        )

        sheet.cell(row, 2).font = Font(
            name="Tahoma",
            size=15,
            bold=True,
            color=COLORS[status]
        )

    # Doughnut chart.

    if summary["total"] > 0:

        chart = DoughnutChart()

        chart.title = "Test Case Results"
        chart.holeSize = 70
        chart.width = 17
        chart.height = 11

        chart.add_data(
            Reference(
                sheet,
                min_col=2,
                min_row=3,
                max_row=6
            )
        )

        chart.set_categories(
            Reference(
                sheet,
                min_col=1,
                min_row=3,
                max_row=6
            )
        )

        for index, color in enumerate(
            COLORS.values()
        ):

            point = DataPoint(
                idx=index
            )

            point.graphicalProperties.solidFill = (
                color
            )

            chart.series[0].data_points.append(
                point
            )

        sheet.add_chart(
            chart,
            "E2"
        )

    return sheet


# ==========================================
# MODULE SUMMARY
# ==========================================

def create_module_summary(
    workbook,
    modules
):

    sheet = create_sheet(
        workbook,
        "Module Summary",
        1
    )

    sheet.append([
        "Module",
        "Total",
        "PASS",
        "FAIL",
        "SKIP",
        "NOT EXECUTED",
        "Executed",
        "Pass Rate",
        "Pass Rate Calculation",
        "Execution Rate",
        "Execution Rate Calculation"
    ])

    for module in modules:

        row = sheet.max_row + 1

        sheet.append([
            module["module"],
            module["total"],
            module["passed"],
            module["failed"],
            module["skipped"],
            module["not_executed"],

            f"=SUM(C{row}:D{row})",

            f'=IF(G{row}=0,"N/A",'
            f'C{row}/G{row})',

            pass_formula(module),

            f'=IF(B{row}=0,"N/A",'
            f'G{row}/B{row})',

            execution_formula(module)
        ])

        sheet.cell(
            row,
            8
        ).number_format = "0.00%"

        sheet.cell(
            row,
            10
        ).number_format = "0.00%"

    style_table(
        sheet,
        [
            35, 12, 12, 12,
            12, 20, 14, 16,
            55, 18, 55
        ],
        row_height=52
    )

    # Module status colors.

    for row in range(
        2,
        sheet.max_row + 1
    ):

        for column, status in enumerate(
            COLORS,
            start=3
        ):

            cell = sheet.cell(
                row,
                column
            )

            cell.fill = PatternFill(
                "solid",
                fgColor=FILLS[status]
            )

            cell.font = Font(
                name="Tahoma",
                bold=True,
                color=COLORS[status]
            )

    # Stacked module chart.

    if modules:

        chart = BarChart()

        chart.type = "bar"
        chart.grouping = "stacked"
        chart.overlap = 100

        chart.title = (
            "Test Results by Module"
        )

        chart.x_axis.title = (
            "Number of Test Cases"
        )

        chart.y_axis.title = "Module"

        chart.width = 27
        chart.height = 12

        chart.add_data(
            Reference(
                sheet,
                min_col=3,
                max_col=6,
                min_row=1,
                max_row=sheet.max_row
            ),
            titles_from_data=True
        )

        chart.set_categories(
            Reference(
                sheet,
                min_col=1,
                min_row=2,
                max_row=sheet.max_row
            )
        )

        for series, color in zip(
            chart.series,
            COLORS.values()
        ):

            series.graphicalProperties.solidFill = (
                color
            )

        sheet.add_chart(
            chart,
            f"A{sheet.max_row + 3}"
        )

    return sheet


# ==========================================
# TEST TYPE SUMMARY
# ==========================================

def create_test_type_summary(
    workbook,
    results
):

    sheet = create_sheet(
        workbook,
        "Test Type Summary",
        2
    )

    sheet.append([
        "Test Type",
        "Total",
        "PASS",
        "FAIL",
        "SKIP",
        "NOT EXECUTED",
        "Executed",
        "Pass Rate",
        "Execution Rate"
    ])

    groups = {}

    for case in results:

        test_type = str(
            case.get("type", "Unknown")
        ).strip()

        normalized = test_type.lower()

        if normalized.startswith("positive"):

            test_type = "Positive Testing"

        elif normalized.startswith("negative"):

            test_type = "Negative Testing"

        groups.setdefault(
            test_type,
            []
        ).append(case)

    ordered_types = [
        name
        for name in (
            "Positive Testing",
            "Negative Testing"
        )
        if name in groups
    ]

    ordered_types.extend(
        name
        for name in groups
        if name not in ordered_types
    )

    for test_type in ordered_types:

        cases = groups[test_type]

        summary = summarize_cases(
            cases
        )

        row = sheet.max_row + 1

        sheet.append([
            test_type,
            summary["total"],
            summary["passed"],
            summary["failed"],
            summary["skipped"],
            summary["not_executed"],

            f"=SUM(C{row}:D{row})",

            f'=IF(G{row}=0,"N/A",'
            f'C{row}/G{row})',

            f'=IF(B{row}=0,"N/A",'
            f'G{row}/B{row})'
        ])

        sheet.cell(
            row,
            8
        ).number_format = "0.00%"

        sheet.cell(
            row,
            9
        ).number_format = "0.00%"

    style_table(
        sheet,
        [
            28, 12, 12, 12,
            12, 20, 14, 16, 18
        ]
    )

    # Test type distribution chart.

    if groups:

        chart = BarChart()

        chart.type = "col"
        chart.title = "Test Case Distribution"

        chart.y_axis.title = (
            "Number of Test Cases"
        )

        chart.width = 18
        chart.height = 11

        chart.add_data(
            Reference(
                sheet,
                min_col=2,
                min_row=1,
                max_row=sheet.max_row
            ),
            titles_from_data=True
        )

        chart.set_categories(
            Reference(
                sheet,
                min_col=1,
                min_row=2,
                max_row=sheet.max_row
            )
        )

        chart.series[
            0
        ].graphicalProperties.solidFill = BLUE

        chart.legend = None

        sheet.add_chart(
            chart,
            "A6"
        )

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

def create_pending_checkpoints(
    workbook,
    results
):

    sheet = create_sheet(
        workbook,
        "Pending Checkpoints"
    )

    sheet.append(
        REPORT_HEADERS
    )

    pending_cases = [
        case
        for case in results
        if case["status"] in (
            "SKIP",
            "NOT EXECUTED"
        )
    ]

    for index, result in enumerate(
        pending_cases,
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

    if not pending_cases:

        sheet.merge_cells("A2:H2")

        sheet["A2"] = (
            "No pending test cases."
        )

        sheet["A2"].alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

        sheet.row_dimensions[2].height = 36

        sheet.auto_filter.ref = None

    return sheet


# ==========================================
# MAIN DETAILED REPORT FUNCTION
# ==========================================

def add_detailed_report(
    workbook,
    step_results
):

    step_results = list(
        step_results or []
    )

    # Build results from the test case catalog.

    results = build_case_results(
        step_results
    )

    summary = summarize_cases(
        results
    )

    modules = summarize_modules(
        results
    )

    # Verify report consistency.

    assert len(results) == summary["total"]

    assert (
        summary["passed"]
        + summary["failed"]
        + summary["skipped"]
        + summary["not_executed"]
        == summary["total"]
    ), "Invalid test case summary"

    # ======================================
    # CREATE REPORT SHEETS
    # ======================================

    create_checkpoint_summary(
        workbook,
        summary,
        step_results
    )

    create_module_summary(
        workbook,
        modules
    )

    create_test_type_summary(
        workbook,
        results
    )

    create_checkpoint_report(
        workbook,
        results
    )

    create_failed_checkpoints(
        workbook,
        results
    )

    create_pending_checkpoints(
        workbook,
        results
    )

    # Open workbook on the main dashboard.

    workbook.active = 0

    print(
        "[REPORT] Detailed test case sheets generated",
        flush=True
    )

    return summary