import argparse
import os
import sys
import zipfile

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def render_pdf_pages_to_images(path: str, images_dir: str, max_pages: int = 4, dpi: int = 180) -> list:
    """Render pages of an image-only / scanned PDF to PNGs for multimodal AI Agent reading."""
    import fitz  # PyMuPDF

    os.makedirs(images_dir, exist_ok=True)
    rendered = []
    with fitz.open(path) as doc:
        if doc.needs_pass and not doc.authenticate(""):
            raise RuntimeError("该 PDF 受密码保护，请先解除密码保护后再试。")
        total = min(len(doc), max(1, max_pages))
        for idx in range(total):
            out_img = os.path.abspath(os.path.join(images_dir, f"page_{idx + 1}.png"))
            doc[idx].get_pixmap(dpi=dpi).save(out_img)
            rendered.append(out_img)
    return rendered


def extract_pdf(path: str, images_dir: str = None, max_image_pages: int = 4) -> tuple:
    """Return (mode, text, image_paths). mode is 'text' or 'image_pdf'."""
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
            combined = "\n\n".join(pages).strip()
            if len(combined) >= 30:
                return ("text", combined, [])

            # Image-only / Canva / scanned PDF fallback: render PNG pages for multimodal Agent
            if images_dir:
                imgs = render_pdf_pages_to_images(path, images_dir, max_pages=max_image_pages)
                if imgs:
                    return ("image_pdf", combined, imgs)

        raise RuntimeError(
            "该 PDF 未提取到足够可选中文字（疑似纯图片扫描件或 Canva 导出图片版 PDF）。"
            "请传入 --images-dir 自动转为高清图片供多模态 Agent 读取，或先转为可复制文字的 PDF/Word。"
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
        combined = "\n\n".join(pages).strip()
        if len(combined) < 30:
            raise RuntimeError("该 PDF 未提取到可选中文字（疑似纯图片扫描件，且缺少 PyMuPDF 无法转图片）。")
        return ("text", combined, [])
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


def extract_resume_with_fallback(path: str, images_dir: str = None, max_image_pages: int = 4) -> tuple:
    """Return (mode, text, image_paths) where mode in {'text', 'image_pdf', 'image_file'}."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"找不到简历文件（请确认路径指向具体文件而非文件夹）: {path}")
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXTS:
        return ("image_file", "", [os.path.abspath(path)])
    if ext == ".pdf":
        return extract_pdf(path, images_dir=images_dir, max_image_pages=max_image_pages)
    if ext == ".docx":
        text = extract_docx(path).strip()
    elif ext == ".doc":
        raise ValueError("旧版 .doc 格式暂不支持直接解析，请用 Word/WPS 另存为 .docx 或 .pdf 后重试。")
    elif ext in (".txt", ".md", ".markdown"):
        text = extract_text_file(path).strip()
    else:
        raise ValueError(f"暂不支持的文件格式: {ext}（支持 .pdf / .docx / .md / .txt / .png / .jpg / .webp）")

    if len(text) < 30:
        raise RuntimeError(
            "提取到的简历文字过少（少于 30 字）。如果是纯图片简历或扫描版 PDF，请直接传入图片或使用 --images-dir。"
        )
    return ("text", text, [])


def extract_resume(path: str) -> str:
    mode, text, _ = extract_resume_with_fallback(path, images_dir=None)
    if mode != "text":
        raise RuntimeError("输入为图片简历，请使用 extract_resume_with_fallback 或命令行模式交由多模态 Agent 读取。")
    return text


def main():
    setup_utf8_console()
    parser = argparse.ArgumentParser(description="提取中文简历文本 (PDF/DOCX/MD/TXT，自动兼容扫描版 PDF 与图片简历)")
    parser.add_argument("input_path", help="原始简历文件路径")
    parser.add_argument("--out", help="输出纯文本文件路径（可选，不填则打印到 stdout）")
    parser.add_argument(
        "--images-dir",
        default=None,
        help="当 PDF 为纯图片/扫描件时，渲染高清 PNG 页面的输出目录（默认跟随 --out 同级 resume_pages/）",
    )
    parser.add_argument("--max-image-pages", type=int, default=4, help="纯图片 PDF 最多渲染的页数（默认 4）")
    args = parser.parse_args()

    images_dir = args.images_dir
    if not images_dir:
        base_dir = os.path.dirname(os.path.abspath(args.out)) if args.out else os.path.dirname(os.path.abspath(args.input_path))
        images_dir = os.path.join(base_dir, "resume_pages")

    mode, text, img_paths = extract_resume_with_fallback(
        args.input_path, images_dir=images_dir, max_image_pages=args.max_image_pages
    )

    if mode == "image_file":
        print(f"[IMAGE_RESUME] {img_paths[0]}")
        print("提示：输入为图片简历，请直接调用多模态视觉读取工具查看上述图片并转写为 raw_resume.txt 后继续流程。")
        return

    if mode == "image_pdf":
        print(f"[IMAGE_ONLY_PDF] Rendered {len(img_paths)} page image(s):")
        for p in img_paths:
            print(f"  - {p}")
        print("提示：该 PDF 为纯图片/扫描件，已自动渲染高清 PNG；请用视觉读取工具查看上述页面并转写为 raw_resume.txt 后继续流程。")
        return

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"OK: extracted {len(text)} chars -> {args.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
