import argparse
import os
import sys
import zipfile


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def extract_pdf(path: str) -> str:
    pymupdf_error = None
    try:
        import fitz  # PyMuPDF
        with fitz.open(path) as doc:
            if doc.needs_pass:
                if not doc.authenticate(""):
                    raise RuntimeError("该 PDF 受密码保护，请先解除密码保护后再试。")
            pages = []
            for idx, page in enumerate(doc):
                txt = page.get_text("text", sort=True).strip()
                if txt:
                    pages.append(f"--- Page {idx + 1} ---\n{txt}")
        if pages:
            return "\n\n".join(pages)
        raise RuntimeError(
            "该 PDF 未提取到可选中文字（疑似纯图片扫描件或 Canva 导出的图片版 PDF）。请先转为可复制文字的 PDF/Word，或直接粘贴简历文字。"
        )
    except ImportError as e:
        pymupdf_error = e
    except RuntimeError:
        raise
    except Exception as e:
        pymupdf_error = e
        print(f"[warn] PyMuPDF 解析异常，尝试回退 pypdf: {e}", file=sys.stderr)

    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        if reader.is_encrypted:
            try:
                if not reader.decrypt(""):
                    raise RuntimeError("该 PDF 受密码保护，请先解除密码保护后再试。")
            except Exception:
                raise RuntimeError("该 PDF 受密码保护，请先解除密码保护后再试。")
        pages = []
        for idx, page in enumerate(reader.pages):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append(f"--- Page {idx + 1} ---\n{txt}")
        if not pages:
            raise RuntimeError("该 PDF 未提取到可选中文字（疑似纯图片扫描件）。")
        return "\n\n".join(pages)
    except ImportError:
        raise RuntimeError(f"缺少 PDF 解析库，请运行: pip install pymupdf（原因: {pymupdf_error}）")
    except RuntimeError:
        raise
    except Exception as e:
        raise RuntimeError(f"无法解析 PDF 文件（请确认未损坏且非纯图片扫描件）: {e}")


def _extract_xml_textboxes(root_elem) -> list:
    lines = []
    try:
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        for p in root_elem.xpath(".//w:txbxContent//w:p", namespaces=ns):
            txt = "".join(p.xpath(".//w:t/text()", namespaces=ns)).strip()
            if txt:
                lines.append(txt)
    except Exception:
        pass
    return lines


def _extract_table_recursive(table, out_blocks: list):
    prev_row = None
    visited_tc = set()
    for row in table.rows:
        cells_text = []
        for cell in row.cells:
            tc_id = id(cell._tc)
            if tc_id in visited_tc:
                continue
            visited_tc.add(tc_id)
            c_txt = " ".join(p.text.strip() for p in cell.paragraphs if p.text.strip())
            if c_txt and (not cells_text or cells_text[-1] != c_txt):
                cells_text.append(c_txt)
            for nt in cell.tables:
                _extract_table_recursive(nt, out_blocks)
        if cells_text:
            row_str = " | ".join(cells_text)
            if row_str != prev_row:
                out_blocks.append(row_str)
                prev_row = row_str


def extract_docx(path: str) -> str:
    try:
        import docx
        from docx.oxml.table import CT_Tbl
        from docx.oxml.text.paragraph import CT_P
        from docx.table import Table
        from docx.text.paragraph import Paragraph
    except ImportError:
        raise RuntimeError("缺少 python-docx 依赖，请运行: pip install python-docx")

    try:
        doc = docx.Document(path)
    except (zipfile.BadZipFile, Exception) as e:
        raise RuntimeError(f"无法读取 DOCX 文件（可能已损坏或实为旧版 .doc 改后缀）: {e}")

    blocks = []
    hf_seen = set()

    def add_hf(line: str):
        s = line.strip()
        if s and s not in hf_seen:
            hf_seen.add(s)
            blocks.append(s)

    def add_body(line: str):
        s = line.strip()
        # Only deduplicate consecutive identical lines so repeated legitimate roles/titles are kept!
        if s and (not blocks or blocks[-1] != s):
            blocks.append(s)

    # 1. Headers & Footers
    for section in doc.sections:
        for hf in (section.header, section.first_page_header, section.footer):
            if hf is None:
                continue
            for p in hf.paragraphs:
                add_hf(p.text)
            for tb in hf.tables:
                t_lines = []
                _extract_table_recursive(tb, t_lines)
                for l in t_lines:
                    add_hf(l)
            for l in _extract_xml_textboxes(hf._element):
                add_hf(l)

    # 2. Body elements in exact document order
    body = doc.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            add_body(Paragraph(child, doc).text)
        elif isinstance(child, CT_Tbl):
            t_lines = []
            _extract_table_recursive(Table(child, doc), t_lines)
            for l in t_lines:
                add_body(l)

    # 3. Floating textboxes in body
    for l in _extract_xml_textboxes(body):
        if l not in blocks:
            add_body(l)

    return "\n".join(blocks)


def extract_text_file(path: str) -> str:
    for enc in ("utf-8-sig", "utf-8", "utf-16", "gb18030", "gbk"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"无法识别文本文件编码: {path}")


def extract_resume(path: str) -> str:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"找不到简历文件（请确认路径指向具体文件而非文件夹）: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        text = extract_pdf(path)
    elif ext == ".docx":
        text = extract_docx(path)
    elif ext == ".doc":
        raise ValueError("旧版 .doc 格式暂不支持直接解析，请用 Word/WPS 另存为 .docx 或 .pdf 后重试。")
    elif ext in (".txt", ".md", ".markdown"):
        text = extract_text_file(path)
    else:
        raise ValueError(f"暂不支持的文件格式: {ext}（支持 .pdf / .docx / .md / .txt）")

    text = text.strip()
    if len(text) < 30:
        raise RuntimeError(
            "提取到的简历文字过少（少于 30 字）。如果是纯图片扫描版 PDF，请先转为可复制文字的 PDF/Word 或直接粘贴文本。"
        )
    return text


def main():
    setup_utf8_console()
    parser = argparse.ArgumentParser(description="提取中文简历文本 (PDF/DOCX/MD/TXT)")
    parser.add_argument("input_path", help="原始简历文件路径")
    parser.add_argument("--out", help="输出纯文本文件路径（可选，不填则打印到 stdout）")
    args = parser.parse_args()

    text = extract_resume(args.input_path)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"OK: extracted {len(text)} chars -> {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
