"""PDF 解析服务：基于 PyMuPDF。

- 逐页提取文本，保留页码
- 清洗空白字符、合并断行
- 检测扫描版 PDF（文本密度过低时标记 needs_ocr）
"""
import logging
import re
from dataclasses import dataclass, field

import pymupdf as fitz  # PyMuPDF

logger = logging.getLogger(__name__)

# 每页最少字符数，低于该值视为疑似扫描页
MIN_CHARS_PER_PAGE = 20


@dataclass
class ParsedPage:
    page: int  # 1 起始
    text: str


@dataclass
class ParsedDocument:
    filename: str
    pages: list[ParsedPage] = field(default_factory=list)
    page_count: int = 0
    total_chars: int = 0
    needs_ocr: bool = False
    metadata: dict = field(default_factory=dict)


def clean_text(text: str) -> str:
    """清洗提取出的文本：统一空白、修复断行，保留中文排版。"""
    # 去掉 \x00 等控制字符
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    # 行内多余空白
    text = re.sub(r"[ \t]+", " ", text)
    # 修复 PDF 常见断行：行尾换行且下一行不是段落开头时合并
    lines = [ln.strip() for ln in text.splitlines()]
    merged: list[str] = []
    for ln in lines:
        if not ln:
            if merged and merged[-1] != "":
                merged.append("")
            continue
        if merged and merged[-1] and not merged[-1].endswith(("。", "；", "：", "！", "？", ".", ";", ":", "!", "?", "】", ")", "）")):
            # 上一行不是句尾，且当前行不以标题/项目符号开头 -> 合并
            if not re.match(r"^([（(]?\d+[）).、]|[-•*]|第[一二三四五六七八九十\d]+[章节])", ln):
                prev = merged[-1]
                # 两侧均为 ASCII 单词字符时补空格，中文之间直接拼接
                if prev[-1].isascii() and prev[-1].isalnum() and ln[0].isascii() and ln[0].isalnum():
                    merged[-1] = prev + " " + ln
                else:
                    merged[-1] = prev + ln
                continue
        merged.append(ln)
    text = "\n".join(merged)
    # 压缩连续空行
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_pdf(file_path: str, filename: str) -> ParsedDocument:
    """解析 PDF 文件。文本不足时标记 needs_ocr，不抛异常。"""
    doc = ParsedDocument(filename=filename)
    try:
        pdf = fitz.open(file_path)
    except Exception as exc:
        logger.error("PDF 打开失败 %s: %s", filename, exc)
        raise ValueError(f"无法打开 PDF 文件: {exc}") from exc

    with pdf:
        doc.page_count = pdf.page_count
        raw_meta = pdf.metadata or {}
        doc.metadata = {
            "title": raw_meta.get("title", "") or "",
            "author": raw_meta.get("author", "") or "",
            "subject": raw_meta.get("subject", "") or "",
        }
        empty_pages = 0
        for i, page in enumerate(pdf):
            try:
                text = page.get_text("text") or ""
            except Exception as exc:
                logger.warning("第 %d 页提取失败: %s", i + 1, exc)
                text = ""
            text = clean_text(text)
            if len(text) < MIN_CHARS_PER_PAGE:
                empty_pages += 1
            doc.pages.append(ParsedPage(page=i + 1, text=text))
            doc.total_chars += len(text)

        # 超过 70% 的页几乎无文本 -> 判定为扫描版
        if doc.page_count > 0 and empty_pages / doc.page_count >= 0.7:
            doc.needs_ocr = True
            logger.warning("%s 疑似扫描版 PDF（空文本页 %d/%d）", filename, empty_pages, doc.page_count)

    if doc.total_chars == 0:
        doc.needs_ocr = True
    return doc


def is_pdf(file_path: str) -> bool:
    """基本的 PDF 魔数校验，防止伪造扩展名。"""
    try:
        with open(file_path, "rb") as f:
            header = f.read(5)
        return header.startswith(b"%PDF-")
    except OSError:
        return False
