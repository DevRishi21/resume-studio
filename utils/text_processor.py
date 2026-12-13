import io
import os
import re

import docx
from docx.table import Table
from docx.text.paragraph import Paragraph
import PyPDF2


class TextProcessor:
    SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".txt")

    # Common bullet glyphs found in PDF and Word resumes, normalized to a plain dash
    BULLET_PATTERN = re.compile(r"[\u2022\u25cf\u25aa\u25e6\u2023\u2043\u25cb\u25a0]")

    @staticmethod
    def extract_text(file_bytes: bytes, filename: str) -> str:
        """
        Extract clean plain text from an uploaded resume (PDF, DOCX or TXT).
        Raises ValueError with a user-friendly message if the file type is unsupported
        or no readable text is found.
        """
        extension = os.path.splitext(filename)[1].lower()

        if extension == ".pdf":
            raw_text = TextProcessor._extract_from_pdf(file_bytes)
        elif extension == ".docx":
            raw_text = TextProcessor._extract_from_docx(file_bytes)
        elif extension == ".txt":
            raw_text = TextProcessor._extract_from_txt(file_bytes)
        else:
            raise ValueError(
                f"Unsupported file type '{extension}'. Please upload a PDF, DOCX or TXT file."
            )

        cleaned = TextProcessor.clean_text(raw_text)
        if not cleaned:
            raise ValueError(
                "No readable text was found in this file. If it is a scanned PDF, "
                "upload a text-based version or paste the resume text instead."
            )
        return cleaned

    @staticmethod
    def clean_text(text: str) -> str:
        """Normalize whitespace, bullets and stray characters so the LLM receives tidy input."""
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = text.replace("\u00a0", " ").replace("\t", " ")

        # Drop private-use glyphs (often icons from resume templates)
        text = re.sub(r"[\ue000-\uf8ff]", "", text)
        text = TextProcessor.BULLET_PATTERN.sub("- ", text)

        # Remove control characters except newlines
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

        # Collapse repeated spaces and trailing spaces on each line
        lines = [re.sub(r" {2,}", " ", line).strip() for line in text.split("\n")]
        text = "\n".join(lines)

        # Keep at most one blank line between blocks
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _extract_from_pdf(file_bytes: bytes) -> str:
        reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))

        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                raise ValueError("This PDF is password-protected. Please upload an unlocked copy.")

        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)

    @staticmethod
    def _extract_from_docx(file_bytes: bytes) -> str:
        """Read paragraphs and tables in their original document order."""
        document = docx.Document(io.BytesIO(file_bytes))
        parts = []

        for child in document.element.body.iterchildren():
            tag = child.tag.rsplit("}", 1)[-1]

            if tag == "p":
                parts.append(Paragraph(child, document).text)

            elif tag == "tbl":
                table = Table(child, document)
                for row in table.rows:
                    cells = []
                    seen = set()
                    for cell in row.cells:
                        # Merged cells repeat the same object, so skip duplicates
                        if id(cell._tc) in seen:
                            continue
                        seen.add(id(cell._tc))
                        if cell.text.strip():
                            cells.append(cell.text.strip())
                    if cells:
                        parts.append(" | ".join(cells))

        return "\n".join(parts)

    @staticmethod
    def _extract_from_txt(file_bytes: bytes) -> str:
        try:
            return file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            return file_bytes.decode("latin-1")