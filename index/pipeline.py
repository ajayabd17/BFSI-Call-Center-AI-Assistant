import fitz
import os

def extract_text_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)
    full_text = ""
    for page in doc:
        full_text += page.get_text()
    return full_text

def extract_all_pdfs():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    input_folder = os.path.join(base_dir, "raw_pdfs")
    output_folder = os.path.join(base_dir, "raw_text")
    os.makedirs(output_folder, exist_ok=True)

    for file in os.listdir(input_folder):
        if file.endswith(".pdf"):
            path = os.path.join(input_folder, file)
            text = extract_text_from_pdf(path)

            output_path = os.path.join(output_folder, file.replace(".pdf", ".txt"))
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(text)

extract_all_pdfs()
