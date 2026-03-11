import pdfplumber
import docx


def extract_text(file):

    filename = file.filename.lower()
    text = ""

    if filename.endswith(".pdf"):

        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text

    elif filename.endswith(".docx"):

        doc = docx.Document(file)

        for para in doc.paragraphs:
            text += para.text

    return text