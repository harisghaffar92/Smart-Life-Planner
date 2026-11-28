"""ReportLab PDF generator for confirmed Pakistan trips and monthly budgets."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re
import uuid

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from models.trip import Trip
from services.budget_manager import MonthlyBudgetManager
from services.report_generator import ReportGenerator
from utils.data_manager import DataManager
from utils.validators import ValidationError

DEFAULT_COST_DISCLAIMER = (
    "Note: All figures are approximate planning estimates in PKR, not guaranteed market prices."
)


class PDFGenerator:
    """Generates multi-page PKR PDF reports with developer footer and page numbers."""

    def __init__(
        self,
        data_manager: DataManager | None = None,
        report_generator: ReportGenerator | None = None,
    ) -> None:
        self.data_manager = data_manager or DataManager()
        self.report_generator = report_generator or ReportGenerator(self.data_manager)

    def generate_trip_pdf(
        self, trip: Trip, disclaimer: str = DEFAULT_COST_DISCLAIMER
    ) -> Path:
        """Export a confirmed Trip plan to a uniquely named PDF inside reports/."""
        if not trip.confirmed:
            raise ValidationError("Trip must be confirmed before generating a PDF report.")

        reports_dir = self.data_manager.ensure_reports_dir()
        filename = self._unique_filename("trip", trip.destination)
        output_path = reports_dir / filename

        report_data = self.report_generator.build_trip_report_data(trip)
        styles = getSampleStyleSheet()
        title_style = styles["Title"]
        heading_style = styles["Heading2"]
        body_style = styles["BodyText"]
        note_style = ParagraphStyle(
            "Disclaimer",
            parent=body_style,
            fontSize=9,
            textColor=colors.HexColor("#555555"),
        )

        cb = report_data["cost_breakdown"]
        story = [
            Paragraph(report_data["title"], title_style),
            Paragraph(
                f"Trip ID: {report_data['trip_id']} | Departure: {report_data['departure_city']}",
                body_style,
            ),
            Spacer(1, 8),
            Paragraph("Trip Overview", heading_style),
            self._styled_table(
                [
                    ["Parameter", "Value"],
                    ["Destination", report_data["destination"]],
                    ["Departure City", report_data["departure_city"]],
                    ["Travellers", str(report_data["travellers"])],
                    ["Duration", f"{report_data['days']} Day(s) / {report_data['nights']} Night(s)"],
                    ["Travel Category", report_data["travel_category"]],
                    ["Transport Preference", report_data["transport_pref"]],
                    ["Accommodation Preference", report_data["accommodation_pref"]],
                    ["Budget", self._fmt_pkr(report_data["budget"])],
                    ["Feasibility Status", report_data["feasibility_status"]],
                    ["Budget Shortage", self._fmt_pkr(report_data["shortage"])],
                ]
            ),
            Spacer(1, 12),
            Paragraph("PKR Cost Breakdown", heading_style),
            self._styled_table(
                [
                    ["Cost Component", "Amount / Value"],
                    ["Rooms Required", str(cb.get("rooms_required", "-"))],
                    ["Transport Cost", self._fmt_pkr(cb.get("transport_cost", 0.0))],
                    ["Accommodation Cost", self._fmt_pkr(cb.get("accommodation_cost", 0.0))],
                    ["Food Cost", self._fmt_pkr(cb.get("food_cost", 0.0))],
                    ["Activities & Misc", self._fmt_pkr(cb.get("activities_misc_cost", 0.0))],
                    ["Subtotal", self._fmt_pkr(cb.get("subtotal", 0.0))],
                    [
                        f"Emergency Allowance ({int(cb.get('emergency_rate', 0.10) * 100)}%)",
                        self._fmt_pkr(cb.get("emergency_allowance", 0.0)),
                    ],
                    ["Total Estimated Cost", self._fmt_pkr(cb.get("total_cost", 0.0))],
                    ["Cost Per Person", self._fmt_pkr(cb.get("cost_per_person", 0.0))],
                    ["Budget Difference", self._fmt_pkr(cb.get("budget_difference", 0.0))],
                ]
            ),
            Spacer(1, 12),
            Paragraph("Day-Wise Itinerary", heading_style),
        ]

        for line in report_data["itinerary"]:
            story.append(Paragraph(f"• {line}", body_style))
            story.append(Spacer(1, 4))

        story.append(Spacer(1, 10))
        story.append(Paragraph(disclaimer, note_style))

        self._build_document(output_path, story)
        self.report_generator.record_saved_report(
            report_type="trip",
            title=report_data["title"],
            file_path=str(output_path),
            summary=(
                f"{trip.destination} ({trip.days}D/{trip.nights}N, "
                f"Total {self._fmt_pkr(cb.get('total_cost', 0.0))}, {trip.feasibility_status})"
            ),
        )
        return output_path

    def generate_budget_pdf(self, manager: MonthlyBudgetManager) -> Path:
        """Export a confirmed Monthly Budget report to a uniquely named PDF inside reports/."""
        if manager.active_budget is None or not manager.active_budget.confirmed:
            raise ValidationError(
                "Monthly budget must be confirmed before generating a PDF report."
            )

        reports_dir = self.data_manager.ensure_reports_dir()
        summary = manager.get_summary()
        filename = self._unique_filename("budget", f"{summary['month']}_{summary['budget_type']}")
        output_path = reports_dir / filename

        report_data = self.report_generator.build_budget_report_data(manager)
        styles = getSampleStyleSheet()
        title_style = styles["Title"]
        heading_style = styles["Heading2"]
        body_style = styles["BodyText"]

        overspend_text = (
            "YES - Over Monthly Budget"
            if summary["overall_overspending"]
            else "NO - Within Monthly Budget"
        )
        story = [
            Paragraph(report_data["title"], title_style),
            Paragraph(f"Budget Type: {summary['budget_type']} | Month: {summary['month']}", body_style),
            Spacer(1, 8),
            Paragraph("Monthly Summary (PKR)", heading_style),
            self._styled_table(
                [
                    ["Metric", "Value"],
                    ["Total Budget", self._fmt_pkr(summary["total_budget"])],
                    ["Total Planned Allocations", self._fmt_pkr(summary["total_planned"])],
                    ["Total Actual Expenses", self._fmt_pkr(summary["total_actual"])],
                    ["Remaining Balance", self._fmt_pkr(summary["remaining_balance"])],
                    ["Savings", self._fmt_pkr(summary["savings"])],
                    ["Savings Percentage", f"{summary['savings_percentage']:.2f}%"],
                    ["Overall Overspending", overspend_text],
                ]
            ),
            Spacer(1, 12),
            Paragraph("Category Breakdown", heading_style),
        ]

        cat_rows = [["Category", "Planned (PKR)", "Actual (PKR)", "Difference", "Status"]]
        for cat, stats in summary["category_breakdown"].items():
            status = "OVERSPENT" if stats["overspent"] else "Within Plan"
            cat_rows.append(
                [
                    cat,
                    self._fmt_pkr(stats["planned"]),
                    self._fmt_pkr(stats["actual"]),
                    self._fmt_pkr(stats["difference"]),
                    status,
                ]
            )
        story.append(self._styled_table(cat_rows, repeat_rows=1))
        story.append(Spacer(1, 12))
        story.append(Paragraph("Recorded Expenses", heading_style))

        expenses = report_data["expenses"]
        if expenses:
            exp_rows = [["ID", "Date", "Category", "Description", "Amount (PKR)"]]
            for exp in expenses:
                exp_rows.append(
                    [
                        str(exp["expense_id"]),
                        exp["date"],
                        exp["category"],
                        Paragraph(str(exp["description"]), body_style),
                        self._fmt_pkr(exp["amount"]),
                    ]
                )
            story.append(
                self._styled_table(
                    exp_rows,
                    col_widths=[14 * mm, 24 * mm, 35 * mm, 65 * mm, 32 * mm],
                    repeat_rows=1,
                )
            )
        else:
            story.append(Paragraph("No expenses recorded for this month.", body_style))

        self._build_document(output_path, story)
        self.report_generator.record_saved_report(
            report_type="budget",
            title=report_data["title"],
            file_path=str(output_path),
            summary=(
                f"{summary['month']} {summary['budget_type']} - "
                f"Spent {self._fmt_pkr(summary['total_actual'])} / "
                f"{self._fmt_pkr(summary['total_budget'])}"
            ),
        )
        return output_path

    def _build_document(self, output_path: Path, story: list) -> None:
        """Render ReportLab story to PDF with developer footer on every page."""
        try:
            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=A4,
                leftMargin=18 * mm,
                rightMargin=18 * mm,
                topMargin=18 * mm,
                bottomMargin=22 * mm,
            )
            doc.build(
                story,
                onFirstPage=self._draw_footer,
                onLaterPages=self._draw_footer,
            )
        except Exception as exc:  # pragma: no cover - defensive fallback
            raise RuntimeError(f"Failed to generate PDF report at {output_path}: {exc}") from exc

    def _draw_footer(self, canvas, doc) -> None:
        """Draw developer metadata and page number at the bottom of every PDF page."""
        dev = self.data_manager.load_developer_config()
        footer_left = (
            f"Developer: {dev['developer_name']} | "
            f"GitHub: {dev['github_username']} | "
            f"Email: {dev['email']}"
        )
        footer_right = f"Page {doc.page}"

        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#CCCCCC"))
        canvas.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#444444"))
        canvas.drawString(18 * mm, 9 * mm, footer_left)
        canvas.drawRightString(A4[0] - 18 * mm, 9 * mm, footer_right)
        canvas.restoreState()

    @staticmethod
    def _styled_table(
        rows: list[list],
        col_widths: list[float] | None = None,
        repeat_rows: int = 0,
    ) -> Table:
        table = Table(rows, colWidths=col_widths, repeatRows=repeat_rows)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B4332")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D0D7DE")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F8FA")]),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return table

    @staticmethod
    def _unique_filename(prefix: str, label: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_") or "report"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        short_id = uuid.uuid4().hex[:6]
        return f"{prefix}_{slug}_{timestamp}_{short_id}.pdf"

    @staticmethod
    def _fmt_pkr(amount: float) -> str:
        if amount < 0:
            return f"-PKR {abs(amount):,.2f}"
        return f"PKR {amount:,.2f}"
