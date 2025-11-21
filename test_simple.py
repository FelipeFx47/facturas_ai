import pytesseract

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

print("Tesseract encontrado. Versión:")
print(pytesseract.get_tesseract_version())
