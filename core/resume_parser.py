from pypdf import PdfReader
from pypdf.errors import PyPdfError

MAX_RESUME_PDF_BYTES = 5 * 1024 * 1024

def extract_pdf_resume_text(upload):
    if not upload.name.lower().endswith(".pdf"):
        raise ValueError("Choose a PDF file.")

    if upload.size > MAX_RESUME_PDF_BYTES:
        raise ValueError("Choose a PDF that is 5 MB or smaller.")

    try: 
        reader = PdfReader(upload)

        if reader.is_encrypted:
            raise ValueError("Choose a PDF without password protection.")

        text = "\n".join(
            page.extract_text() or "" for page in reader.pages
        ).strip()
    except (PyPdfError, OSError) as error:
        raise ValueError(
            "This PDF could not be read. Try another file or paste the text."
        ) from error

    if not text:
        raise ValueError("No selectable text was found. Paste your resume text instead.")

    return text