import io
from fastapi import UploadFile, HTTPException

async def extract_text(file: UploadFile) -> str:
    contents = await file.read()
    name = file.filename.lower()

    if name.endswith(".txt"):
        return contents.decode("utf-8", errors="ignore")

    elif name.endswith(".pdf"):
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(contents))
        return "\n".join(
            page.extract_text() or "" for page in reader.pages
        )

    elif name.endswith(".docx"):
        import docx
        doc = docx.Document(io.BytesIO(contents))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())

    else:
        raise HTTPException(status_code=400, detail="Unsupported file type")