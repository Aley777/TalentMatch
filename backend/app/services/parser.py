"""Extract plain text from PDF, DOCX and TXT uploads."""
from io import BytesIO


class ParseError(ValueError):
    pass


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    try:
        if name.endswith(".pdf"):
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(data))
            text = "\n".join((p.extract_text() or "") for p in reader.pages)
        elif name.endswith(".docx"):
            from docx import Document

            doc = Document(BytesIO(data))
            parts = [p.text for p in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    parts.append(" ".join(c.text for c in row.cells))
            text = "\n".join(parts)
        elif name.endswith(".txt"):
            for enc in ("utf-8-sig", "cp1254", "latin-1"):
                try:
                    text = data.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
        else:
            raise ParseError("Desteklenen formatlar: PDF, DOCX, TXT.")
    except ParseError:
        raise
    except Exception as exc:  # corrupt or encrypted files
        raise ParseError("Dosya okunamadı. Bozuk veya şifreli olabilir.") from exc
    if len(text.strip()) < 30:
        raise ParseError("Dosyadan metin çıkarılamadı. Taranmış (görüntü) PDF olabilir; metni yapıştırın.")
    return text
