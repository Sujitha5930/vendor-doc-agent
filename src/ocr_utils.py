import fitz  # PyMuPDF - reads text directly embedded in a PDF
import pytesseract  # OCR engine wrapper - reads text from images / scanned pages
from PIL import Image
import io


def ocr_image(img: Image.Image):
    """Run OCR on a PIL image, return (text, average_confidence_0_to_100)."""
    data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
    words = [w for w in data["text"] if w.strip()]
    confs = []
    for c, w in zip(data["conf"], data["text"]):
        if not w.strip():
            continue
        try:
            c_val = float(c)
        except (ValueError, TypeError):
            continue
        if c_val >= 0:
            confs.append(c_val)
    text = " ".join(words)
    avg_conf = sum(confs) / len(confs) if confs else 0
    return text, avg_conf


def extract_text_from_pdf(path):
    """
    Try native text extraction first (fast, perfect accuracy for digital PDFs).
    Any page with almost no embedded text is treated as a scanned page and
    goes through OCR instead. Returns (full_text, average_confidence).
    """
    doc = fitz.open(path)
    pages_text, confidences = [], []
    for page in doc:
        text = page.get_text().strip()
        if len(text) > 30:
            pages_text.append(text)
            confidences.append(100.0)
        else:
            pix = page.get_pixmap(dpi=300)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            ocr_text, conf = ocr_image(img)
            pages_text.append(ocr_text)
            confidences.append(conf)
    full_text = "\n".join(pages_text)
    avg_conf = sum(confidences) / len(confidences) if confidences else 0
    return full_text, avg_conf


def extract_text_from_image_file(path):
    """For a plain image file (jpg/png/etc) - always OCR, no native text exists."""
    return ocr_image(Image.open(path))


def load_document_text(path):
    """Single entry point: routes to the right loader based on file extension."""
    lower = path.lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf(path)
    elif lower.endswith((".png", ".jpg", ".jpeg", ".tiff", ".bmp")):
        return extract_text_from_image_file(path)
    raise ValueError(f"Unsupported file type: {path}")
