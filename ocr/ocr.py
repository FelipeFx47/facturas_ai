# ocr/ocr.py
from PIL import Image
import pytesseract

# Ajusta la ruta si Tesseract está en otra carpeta
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def ocr_image(path, lang="spa"):
    """
    Retorna (texto_completo, boxes_dict)
    """
    img = Image.open(path)
    text = pytesseract.image_to_string(img, lang=lang)
    boxes = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT, lang=lang)
    return text, boxes