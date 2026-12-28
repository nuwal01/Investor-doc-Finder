"""Annual identity and reporting dates across fiscal calendars and filing layouts."""
import pymupdf
import pytest

from src.agent.state import Company, ReportRequest
from src.tools.errors import VerificationError
from src.tools.verifier import _reporting_period
from tests.test_tools import ENGLISH, pdf_bytes, verifier_for


@pytest.mark.parametrize("caption,end,period", [
    ("Financial year ended December 31, 2024", "2024-12-31", "2024"),
    ("For the fiscal year ended June 30, 2024", "2024-06-30", "FY 2023\u20132024"),
    ("For the year ended 31st March, 2024", "2024-03-31", "FY 2023\u20132024"),
])
def test_actual_annual_reporting_date_takes_priority_over_cover_year(caption, end, period):
    evidence = _reporting_period("Acme Annual Report 2024\n" + caption)
    assert evidence["period"] == period
    assert evidence["reporting_period_end_date"] == end
    assert evidence["period_evidence"] in caption


def test_calendar_year_ended_is_not_invented_as_cross_year_fiscal_period():
    evidence = _reporting_period("Annual Report\nFinancial year ended December 31, 2024")
    assert evidence["period"] == "2024"
    assert evidence["period_start_year"] is None


def test_comparative_dates_do_not_override_report_year():
    evidence = _reporting_period("Annual Report 2024\nThe year ended 31 December 2023 is comparative.\n"
                                 "Consolidated income statement for the year ended 31 December 2024")
    assert evidence["reporting_period_end_date"] == "2024-12-31"


def test_conflicting_fiscal_label_cannot_select_a_prior_comparative_year():
    with pytest.raises(VerificationError, match="cover year and explicit fiscal year-end date disagree"):
        _reporting_period("Annual Report 2024\nFor the fiscal year ended February 1, 2025.\n"
                          "Comparative year ended February 3, 2024.")


def test_week_based_fiscal_period_has_observed_dates_and_duration():
    evidence = _reporting_period("Annual Report 2024\n52 weeks ended September 28, 2024")
    assert evidence["period"] == "FY 2023\u20132024"
    assert evidence["reporting_period_start_date"] == "2023-10-01"
    assert evidence["reporting_period_end_date"] == "2024-09-28"
    assert evidence["reporting_period_weeks"] == 52


def test_explicit_fiscal_range_retained_without_inventing_dates():
    evidence = _reporting_period("Annual report 2023-24")
    assert evidence["period"] == "FY 2023\u20132024"
    assert "reporting_period_end_date" not in evidence


def test_explicit_fiscal_range_with_notice_comparative_year_is_not_conflicting():
    evidence = _reporting_period("Annual Report 2023-24\nNotice: financial year ended 31 March 2023.\n"
                                 "Financial statements for the year ended 31 March 2024")
    assert evidence["reporting_period_end_date"] == "2024-03-31"


async def test_complete_form_10_k_is_an_annual_report_and_uses_fiscal_date():
    data = pdf_bytes(company="Acme Industries", period="", heading="FORM 10-K",
                     body="For the fiscal year ended June 30, 2024. " + ENGLISH)
    verifier, url = verifier_for(data)
    result = await verifier.verify(url, Company(name="Acme Industries", official_domains=["example.com"]),
                                   ReportRequest(company_query="Acme Industries", period_end_year=2024))
    assert result.evidence["detected_document_type"] == "annual_report"
    assert result.evidence["document_title_evidence"] == "FORM 10-K"
    assert result.evidence["reporting_period_end_date"] == "2024-06-30"
    assert result.evidence["full_report"] is True


async def test_form_10_k_cover_and_contents_without_statements_is_rejected():
    with pymupdf.open() as pdf:
        for _ in range(25):
            page = pdf.new_page()
            page.insert_textbox(pymupdf.Rect(40, 40, 550, 780),
                                "Acme Industries\nFORM 10-K\nFor the fiscal year ended June 30, 2024\n"
                                "Contents: balance sheet, income statement, cash flow statement.\n" + ENGLISH * 5)
        data = pdf.tobytes()
    verifier, url = verifier_for(data)
    with pytest.raises(VerificationError, match="Incomplete annual report"):
        await verifier.verify(url, Company(name="Acme Industries", official_domains=["example.com"]),
                              ReportRequest(company_query="Acme Industries", period_end_year=2024))


async def test_reporting_date_in_financial_section_beyond_cover_is_used():
    base = pdf_bytes(company="Acme Industries", period="2024")
    with pymupdf.open(stream=base, filetype="pdf") as pdf:
        # Date is on the actual statement page after eighty pages of narrative.
        pdf[81].insert_text((40, 25), "For the year ended 31 March 2024")
        data = pdf.tobytes()
    verifier, url = verifier_for(data)
    result = await verifier.verify(url, Company(name="Acme Industries", official_domains=["example.com"]),
                                   ReportRequest(company_query="Acme Industries", period_end_year=2024))
    assert result.period == "FY 2023\u20132024"
    assert result.evidence["reporting_period_end_date"] == "2024-03-31"
