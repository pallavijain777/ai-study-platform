"""Study notes as a PDF. Handles the simple Markdown the notes use: headings, bullets and bold text."""
import re
from pathlib import Path

from fpdf import FPDF

FONTS = Path(__file__).resolve().parent.parent / "assets"


def notes_pdf(title: str, markdown: str) -> bytes:
    pdf = FPDF()
    for style, file in (("", "DejaVuSans"), ("B", "DejaVuSans-Bold"), ("I", "DejaVuSans-Oblique")):
        pdf.add_font("DejaVu", style, FONTS / f"{file}.ttf")
    pdf.set_margins(20, 20)
    pdf.set_auto_page_break(True, 20)
    pdf.add_page()

    def write(text, size, style="", gap=2, indent=0, colour=(51, 65, 85)):
        pdf.set_font("DejaVu", style, size)
        pdf.set_text_color(*colour)
        pdf.set_x(20 + indent)
        pdf.multi_cell(0, size * 0.55, text, markdown=not style, align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(gap)

    write(title, 18, "B", 5, colour=(11, 31, 58))
    for line in markdown.splitlines():
        line = line.strip()
        if not line:
            continue
        heading = re.match(r"(#+)\s+(.*)", line)
        bullet = re.match(r"([-*]|\d+\.)\s+(.*)", line)
        if heading:
            pdf.ln(2)
            write(heading[2].replace("**", ""), 13 if len(heading[1]) < 3 else 11, "B", 1.5, colour=(15, 23, 42))
        elif bullet:
            mark = "•" if bullet[1] in "-*" else bullet[1]
            write(f"{mark}  {bullet[2]}", 10.5, gap=1, indent=4)
        else:
            write(line, 10.5)
    return bytes(pdf.output())
