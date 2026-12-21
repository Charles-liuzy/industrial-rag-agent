"""中文文本切片与 metadata 测试。"""
from backend.services.document_processor import split_parsed_document
from backend.services.pdf_parser import ParsedDocument, ParsedPage


def test_chunk_metadata():
    parsed = ParsedDocument(
        filename="电机手册.pdf",
        pages=[ParsedPage(page=3, text="额定功率是指电机在额定工况下输出的功率。" * 50)],
    )
    docs = list(split_parsed_document(parsed, "kb_1", "doc_1", chunk_size=200, chunk_overlap=40))
    assert len(docs) > 1
    for d in docs:
        assert d.metadata["source"] == "电机手册.pdf"
        assert d.metadata["page"] == 3
        assert d.metadata["knowledge_base_id"] == "kb_1"
        assert d.metadata["document_id"] == "doc_1"
        assert d.metadata["chunk_id"]
    # chunk_id 唯一
    ids = [d.metadata["chunk_id"] for d in docs]
    assert len(set(ids)) == len(ids)


def test_empty_page_skipped():
    parsed = ParsedDocument(filename="a.pdf", pages=[ParsedPage(page=1, text="")])
    assert list(split_parsed_document(parsed, "kb", "doc")) == []
