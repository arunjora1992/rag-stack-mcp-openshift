import os
import uuid
from typing import List, Tuple
from pypdf import PdfReader
import pandas as pd

MAX_CHARS = int(os.getenv("MAX_CHARS", "1200"))
OVERLAP = int(os.getenv("OVERLAP", "150"))

def _chunk_text(text: str, max_chars: int = MAX_CHARS, overlap: int = OVERLAP) -> List[str]:
    text = " ".join(text.split())
    if len(text) <= max_chars:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks

def parse_pdf(path: str) -> List[Tuple[str, int]]:
    reader = PdfReader(path)
    out = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            txt = page.extract_text() or ""
        except Exception:
            txt = ""
        if txt.strip():
            out.append((txt, i))
    return out

def parse_csv(path: str) -> List[Tuple[str, int]]:
    df = pd.read_csv(path, dtype=str, low_memory=False)
    texts = []
    for idx, row in df.fillna("").iterrows():
        row_text = " | ".join([f"{col}: {row[col]}" for col in df.columns])
        texts.append((row_text, idx + 1))
    return texts

def chunk_file(filepath: str, filename: str) -> List[dict]:
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        raw = parse_pdf(filepath)
    elif ext == ".csv":
        raw = parse_csv(filepath)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
    payloads = []
    for text, page in raw:
        for ch in _chunk_text(text):
            payloads.append({
                "id": str(uuid.uuid4()),
                "text": ch,
                "source": filename,
                "page": page
            })
    return payloads
