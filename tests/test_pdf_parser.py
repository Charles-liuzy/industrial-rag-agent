"""PDF 解析与文本清洗测试。"""
import pymupdf as fitz

from backend.services.pdf_parser import clean_text, is_pdf, parse_pdf


def _make_pdf(path: str, pages: list[str]):
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        # 使用内置中文字体，保证测试文本可嵌入并回读
        page.insert_text((72, 72), text, fontsize=11, fontname="china-s")
    doc.save(str(path))
    doc.close()


def test_parse_text_pdf(tmp_path):
    p = tmp_path / "manual.pdf"
    _make_pdf(p, ["第一章 设备概述 额定功率 15kW 额定电压 380V 三相交流异步电动机", "第二章 维修规程 定期检查接线端子是否松动 清洁散热风扇 更换轴承润滑脂"])
    parsed = parse_pdf(str(p), "manual.pdf")
    assert parsed.page_count == 2
    assert not parsed.needs_ocr
    assert "额定功率" in parsed.pages[0].text
    assert parsed.pages[1].page == 2


def test_detect_scanned_pdf(tmp_path):
    p = tmp_path / "scan.pdf"
    doc = fitz.open()
    for _ in range(3):
        doc.new_page()  # 无文本
    doc.save(str(p))
    doc.close()
    parsed = parse_pdf(str(p), "scan.pdf")
    assert parsed.needs_ocr


def test_clean_text():
    assert clean_text("abc   \n  def") == "abc def"
    assert "\x00" not in clean_text("a\x00b")


def test_is_pdf(tmp_path):
    p = tmp_path / "fake.pdf"
    p.write_bytes(b"not a pdf")
    assert not is_pdf(str(p))
    real = tmp_path / "real.pdf"
    _make_pdf(real, ["hello"])
    assert is_pdf(str(real))
