import json
from typing import Dict, Any
import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
import PyPDF2
import io

class FileHandler:
    @staticmethod
    def save_json(data: Dict[str, Any], filename: str) -> None:
        """Save the data to JSON file"""
        with open(filename, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)

    @staticmethod
    def load_json(filename: str) -> Dict[str, Any]:
        """Load the data from JSON file"""
        with open(filename, "r", encoding="utf-8") as file:
            return json.load(file)

    @staticmethod
    def create_word_document(content: Dict[str, Any], filename: str) -> None:
        """Create a word document with analysis results"""
        document = docx.Document()

        normal_style = document.styles["Normal"]
        normal_style.font.name = "Calibri"
        normal_style.font.size = Pt(11)

        data = dict(content)
        title = data.pop("title", "Resume Analysis Report")
        document.add_heading(str(title), level=0)

        for key, value in data.items():
            heading = str(key).replace("_", " ").strip().title()
            document.add_heading(heading, level=1)

            if isinstance(value, dict):
                for sub_key, sub_value in value.items():
                    sub_heading = str(sub_key).replace("_", " ").strip().title()
                    paragraph = document.add_paragraph()
                    paragraph.add_run(f"{sub_heading}: ").bold = True
                    paragraph.add_run("" if sub_value is None else str(sub_value))

            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        text = "; ".join(f"{k}: {v}" for k, v in item.items())
                    else:
                        text = str(item)
                    document.add_paragraph(text, style="List Bullet")

            else:
                document.add_paragraph("" if value is None else str(value))

        document.save(filename)

    @staticmethod
    def create_cover_letter_doc(cover_letter: str, filename: str) -> None:
        """Create a word document with cover letter"""
        document = docx.Document()

        normal_style = document.styles["Normal"]
        normal_style.font.name = "Calibri"
        normal_style.font.size = Pt(11)

        blocks = [block.strip() for block in cover_letter.split("\n\n") if block.strip()]
        for block in blocks:
            paragraph = document.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            paragraph.paragraph_format.space_after = Pt(10)

            lines = block.split("\n")
            for index, line in enumerate(lines):
                run = paragraph.add_run(line.strip())
                if index < len(lines) - 1:
                    run.add_break()

        document.save(filename)