import pymupdf

from src.tools import native_extraction
from src.tools.verifier import _reporting_period


def test_native_ocr_selection_is_bounded_and_keeps_physical_page_coordinates():
    with pymupdf.open() as pdf:
        for _ in range(20):
            page = pdf.new_page(width=900, height=600)
            page.insert_textbox(pymupdf.Rect(20, 20, 850, 580),
                'Balance Sheet\n' + 'Assets liabilities and equity 12345 67890\n' * 30,
                fontsize=9)
        regions = native_extraction.select_regions(pdf, maximum=3)
        assert len(regions) == 3
        assert regions[0]['kind'] == 'cover'
        assert len({(row['page'], row['half']) for row in regions}) == len(regions)
        for row in regions:
            assert pdf[row['page']].rect.contains(pymupdf.Rect(row['clip']))


def test_missing_native_ocr_runtime_does_not_download_or_accept_text(monkeypatch):
    monkeypatch.setattr(native_extraction.shutil, 'which', lambda _: None)

    def forbidden(*args, **kwargs):
        raise AssertionError('No OCR process may run without the local runtime')

    monkeypatch.setattr(native_extraction.subprocess, 'run', forbidden)
    with pymupdf.open() as pdf:
        pdf.new_page()
        recovered, evidence = native_extraction.recover_arabic_regions(pdf)
    assert recovered == {}
    assert evidence['pages'] == []
    assert evidence['max_regions'] == 10 and evidence['timeout_seconds'] == 60
    assert 'unavailable' in evidence['reason']


def test_arabic_fiscal_period_uses_actual_caption_year_and_month():
    text = 'التقرير السنوي لعام 2024\nكما في 31 مارس 2023\nللسنة المنتهية في 31 مارس 2024'
    result = _reporting_period(text)
    assert result['period_start_year'] == 2023
    assert result['period_end_year'] == 2024
    assert result['reporting_period_end_date'] == '2024-03-31'
