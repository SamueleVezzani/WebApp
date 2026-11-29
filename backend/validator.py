import hashlib
import pymupdf

MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB
MAX_PAGES = 100


def compute_file_hash(file_stream) -> str:
    hasher = hashlib.sha256()
    file_stream.seek(0)
    while True:
        bytes_read = file_stream.read(8192)
        if not bytes_read:
            break
        hasher.update(bytes_read)
    file_stream.seek(0)
    return hasher.hexdigest()


def validate_pdf(file_storage) -> dict:
    if not file_storage or not file_storage.filename:
        raise ValueError("Nessun file selezionato.")

    if not file_storage.filename.lower().endswith(".pdf"):
        raise ValueError("Formato non valido: sono ammessi solo file PDF.")

    stream = file_storage.stream
    stream.seek(0, 2)
    file_size = stream.tell()
    stream.seek(0)

    if file_size == 0:
        raise ValueError("Il file PDF è vuoto.")

    if file_size > MAX_FILE_SIZE_BYTES:
        raise ValueError("Il file supera il limite massimo di 15 MB.")

    pdf_bytes = stream.read()
    stream.seek(0)

    if not pdf_bytes.startswith(b"%PDF-"): #bytes literal
        raise ValueError("Il file non è un PDF valido.")

    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception:
        raise ValueError("File PDF corrotto o non leggibile.")

    try:
        if doc.is_encrypted:
            raise ValueError("Il file PDF è protetto da password.")

        pages_count = doc.page_count
        if pages_count == 0:
            raise ValueError("Il file PDF non contiene pagine.")

        if pages_count > MAX_PAGES:
            raise ValueError(f"Il file supera il limite massimo di {MAX_PAGES} pagine.") #formatted string literal
    finally:
        doc.close()

    file_hash = compute_file_hash(stream)
    return {
        "file_hash": file_hash,
        "pages_count": pages_count,
    }