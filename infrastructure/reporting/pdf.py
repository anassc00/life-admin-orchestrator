from decimal import Decimal, InvalidOperation
from io import BytesIO

from application.dtos.finance import DateRangeReportResponse


def _rate(value: str | None) -> str:
    if not value:
        return "Sin dato"
    try:
        return format(Decimal(str(value)), ".4f").rstrip("0").rstrip(".")
    except InvalidOperation:
        return "Sin dato"


def _label(value: str) -> str:
    return {
        "fixed_parity": "Paridad 1:1",
        "bcv": "BCV",
        "binance": "Binance",
        "USDT/VES/BUY": "USDT/VES · compra",
        "USDT/VES/SELL": "USDT/VES · venta",
    }.get(value, value)


def render_date_range_report_pdf(report: DateRangeReportResponse) -> bytes:
    """Render the same report DTO used by JSON into a printable PDF."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=letter,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Life Admin — Informe financiero", styles["Title"]),
        Paragraph(
            f"{report.start_date} al {report.end_date} · moneda: {report.currency.value}",
            styles["Normal"],
        ),
        Spacer(1, 0.18 * inch),
        Paragraph(
            f"Referencia de conversión: {_label(report.conversion_reference.get('source', 'sin referencia'))} · "
            f"{report.conversion_reference.get('pair', '')} · tasa {_rate(report.conversion_reference.get('rate'))}",
            styles["Normal"],
        ),
        Spacer(1, 0.12 * inch),
        Table(
            [
                ["Ingresos", "Gastos", "Ahorros", "Neto"],
                [
                    str(report.total_income),
                    str(report.total_expenses),
                    str(report.total_savings),
                    str(report.net),
                ],
            ],
            colWidths=[1.8 * inch] * 4,
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#681D3D")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                ]
            ),
        ),
        Spacer(1, 0.22 * inch),
        Paragraph("Detalle diario", styles["Heading2"]),
    ]
    day_rows = [["Fecha", "Ingresos", "Gastos", "Ahorros", "Neto"]]
    day_rows.extend(
        [
            [
                item.date.isoformat(),
                str(item.income),
                str(item.expenses),
                str(item.savings),
                str(item.net),
            ]
            for item in report.days
        ]
    )
    story.append(
        Table(
            day_rows,
            repeatRows=1,
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8DB600")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#260F1D")),
                    ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ]
            ),
        )
    )
    if report.expenses_by_category:
        story.extend(
            [Spacer(1, 0.22 * inch), Paragraph("Gastos por categoría", styles["Heading2"])]
        )
        story.append(
            Table(
                [["Categoría", "Monto"]]
                + [
                    [category, str(amount)]
                    for category, amount in report.expenses_by_category.items()
                ],
                repeatRows=1,
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#681D3D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                    ]
                ),
            )
        )
    if report.original_currency_totals:
        story.extend(
            [Spacer(1, 0.22 * inch), Paragraph("Totales en monedas originales", styles["Heading2"])]
        )
        original_rows = [["Moneda", "Ingresos", "Gastos", "Ahorros"]]
        original_rows.extend(
            [
                [
                    currency,
                    str(values.get("income", 0)),
                    str(values.get("expenses", 0)),
                    str(values.get("savings", 0)),
                ]
                for currency, values in sorted(report.original_currency_totals.items())
            ]
        )
        story.append(
            Table(
                original_rows,
                repeatRows=1,
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#681D3D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ]
                ),
            )
        )
    if report.exchange_totals:
        story.extend(
            [Spacer(1, 0.22 * inch), Paragraph("Intercambios de divisas", styles["Heading2"])]
        )
        exchange_rows = [["Moneda", "Salidas", "Entradas"]]
        exchange_rows.extend(
            [
                [currency, str(values.get("outgoing", 0)), str(values.get("incoming", 0))]
                for currency, values in sorted(report.exchange_totals.items())
            ]
        )
        story.append(
            Table(
                exchange_rows,
                repeatRows=1,
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8DB600")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#260F1D")),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ]
                ),
            )
        )
    if report.reference_rates:
        story.extend([Spacer(1, 0.22 * inch), Paragraph("Tasas de referencia", styles["Heading2"])])
        rate_rows = [["Fuente", "Par", "Tasa", "Fecha de consulta"]]
        rate_rows.extend(
            [
                [
                    _label(item["source"]),
                    _label(item["pair"]),
                    _rate(item["rate"]),
                    item["observed_at"],
                ]
                for item in report.reference_rates
            ]
        )
        story.append(
            Table(
                rate_rows,
                repeatRows=1,
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#681D3D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                    ]
                ),
            )
        )
    if report.budget_totals:
        story.extend(
            [Spacer(1, 0.22 * inch), Paragraph("Presupuesto y gasto real", styles["Heading2"])]
        )
        budget_rows = [["Período", "Previsto", "Gastado", "Restante"]]
        budget_rows.extend(
            [
                [
                    item["period"].replace(" to ", " al "),
                    item["planned_usd"],
                    item["actual_usd"],
                    item["residual_usd"],
                ]
                for item in report.budget_totals
            ]
        )
        story.append(
            Table(
                budget_rows,
                repeatRows=1,
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#8DB600")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#260F1D")),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ]
                ),
            )
        )
    if report.savings_goals:
        story.extend([Spacer(1, 0.22 * inch), Paragraph("Metas de ahorro", styles["Heading2"])])
        goal_rows = [["Meta", "Objetivo", "Aportado", "Restante"]]
        goal_rows.extend(
            [
                [item["motive"], item["target_usd"], item["contributed_usd"], item["remaining_usd"]]
                for item in report.savings_goals
            ]
        )
        story.append(
            Table(
                goal_rows,
                repeatRows=1,
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#681D3D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ]
                ),
            )
        )
    if report.account_balances:
        story.extend(
            [
                Spacer(1, 0.22 * inch),
                Paragraph("Saldos de cuentas al generar el informe", styles["Heading2"]),
            ]
        )
        balance_rows = [["Cuenta", "Moneda", "Monto", "Equivalente"]]
        balance_rows.extend(
            [
                [item["name"], item["currency"], item["amount"], item["equivalent"]]
                for item in report.account_balances
            ]
        )
        story.append(
            Table(
                balance_rows,
                repeatRows=1,
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#681D3D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.35, colors.lightgrey),
                        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                    ]
                ),
            )
        )
    document.build(story)
    return output.getvalue()
