"""Dựng write-up PDF từ Markdown: python docs/writeup/build.py  →  docs/writeup/safesight-writeup.pdf

Dùng markdown-pdf (PyMuPDF). Hình tham chiếu đường dẫn tương đối từ docs/writeup/ (ví dụ ../experiments/img/…).
"""

from pathlib import Path

from markdown_pdf import MarkdownPdf, Section

HERE = Path(__file__).parent
CSS = """
body { font-family: sans-serif; font-size: 10pt; line-height: 1.35; }
h1 { font-size: 16pt; margin-bottom: 4pt; }
h2 { font-size: 12.5pt; margin-top: 10pt; border-bottom: 1px solid #ccc; }
h3 { font-size: 11pt; margin-top: 8pt; }
table { border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: 4pt 0; }
th, td { border: 1px solid #bbb; padding: 2pt 4pt; }
th { background: #eee; }
img { width: 100%; }
code { font-size: 8.8pt; }
"""


def main() -> None:
    pdf = MarkdownPdf(toc_level=0, optimize=True)
    pdf.meta["title"] = "SafeSight Edge – báo cáo kỹ thuật v1.0"
    pdf.meta["author"] = "Nguyễn Đào Nam Hải"
    # markdown-pdf không đọc ảnh ngoài `root` → lấy docs/ làm gốc, bỏ "../" của đường dẫn (vẫn đúng khi xem trên GitHub)
    text = (HERE / "writeup.md").read_text(encoding="utf-8").replace("](../", "](")
    pdf.add_section(Section(text, root=str(HERE.parent), paper_size="A4"),
                    user_css=CSS)
    out = HERE / "safesight-writeup.pdf"
    pdf.save(str(out))
    import pymupdf

    print(f"{out}  ({len(pymupdf.open(out))} trang)")


if __name__ == "__main__":
    main()
