from pdf2image import convert_from_path
import pytesseract
import os

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def ocr_pdf_to_text(pdf_path, output_txt):
    poppler_path = os.environ.get(
        "POPPLER_PATH", r"C:\Program Files\poppler-25.12.0\Library\bin"
    )
    pages = convert_from_path(pdf_path, poppler_path=poppler_path)

    full_text = ""
    
    print(f"  Processing {len(pages)} pages...")
    for i, page in enumerate(pages, 1):
        text = pytesseract.image_to_string(
            page,
            config="--oem 3 --psm 6"
        )
        full_text += text + "\n"
        print(f"  Page {i}/{len(pages)} done", end="\r")
    
    print()  # New line after progress

    with open(output_txt, "w", encoding="utf-8") as f:
        f.write(full_text)

base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Process RBI IR.pdf  (scanned/image-based PDF)
print("Starting OCR for RBI IR.pdf...")
ocr_pdf_to_text(
    os.path.join(base_dir, "raw_pdfs", "RBI IR.pdf"),
    os.path.join(base_dir, "raw_text", "RBI IR.txt"),
)
print("OCR completed. Output saved to raw_text/RBI IR.txt")
