# ocr/ocr.py
from PIL import Image
import pytesseract
import cv2
import numpy as np

# Ajusta la ruta si Tesseract está en otra carpeta
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def ocr_image(path, lang="spa", preprocess=True):
    """
    Retorna (texto_completo, boxes_dict)
    
    Args:
        path: Ruta de la imagen o PIL Image
        lang: Idioma para OCR
        preprocess: Si aplicar preprocesamiento
    
    Returns:
        tuple: (texto, boxes)
    """
    if isinstance(path, str):
        img = Image.open(path)
    else:
        img = path
    
    # OCR con mejor configuración
    custom_config = r'--oem 3 --psm 6'
    text = pytesseract.image_to_string(img, lang=lang, config=custom_config)
    boxes = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT, lang=lang)
    
    return text, boxes


def get_ocr_confidence(boxes_dict):
    """
    Calcula confianza promedio del OCR.
    
    Args:
        boxes_dict: Diccionario con resultados de image_to_data
    
    Returns:
        float: Confianza promedio (0-100)
    """
    if not boxes_dict or 'conf' not in boxes_dict:
        return 0.0
    
    confidences = []
    for conf in boxes_dict['conf']:
        try:
            conf_val = float(conf)
            if conf_val >= 0:  # -1 significa sin confianza
                confidences.append(conf_val)
        except (ValueError, TypeError):
            continue
    
    if confidences:
        return sum(confidences) / len(confidences)
    return 0.0


def detect_layout_regions(image_path):
    """
    Detecta regiones principales: cabecera, tabla, totales.
    
    Returns:
        dict: Coordenadas de cada región
    """
    img = cv2.imread(image_path)
    if img is None:
        return {}
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    
    # Heurística simple: dividir en tercios
    regions = {
        "header": {
            "y_start": 0,
            "y_end": int(h * 0.25),
            "x_start": 0,
            "x_end": w
        },
        "table": {
            "y_start": int(h * 0.25),
            "y_end": int(h * 0.75),
            "x_start": 0,
            "x_end": w
        },
        "totals": {
            "y_start": int(h * 0.75),
            "y_end": h,
            "x_start": int(w * 0.5),
            "x_end": w
        }
    }
    
    return regions


def ocr_by_region(image_path, lang="spa"):
    """
    Ejecuta OCR por regiones detectadas.
    
    Returns:
        dict: Texto por cada región
    """
    img = cv2.imread(image_path)
    if img is None:
        return {}
    
    regions = detect_layout_regions(image_path)
    
    results = {}
    
    for region_name, coords in regions.items():
        # Recortar región
        y1, y2 = coords["y_start"], coords["y_end"]
        x1, x2 = coords["x_start"], coords["x_end"]
        
        roi = img[y1:y2, x1:x2]
        roi_pil = Image.fromarray(cv2.cvtColor(roi, cv2.COLOR_BGR2RGB))
        
        # OCR en región
        text = pytesseract.image_to_string(roi_pil, lang=lang)
        results[region_name] = text
    
    return results


def extract_table_structure(image_path, region_coords=None):
    """
    Detecta estructura de tabla usando líneas horizontales/verticales.
    
    Returns:
        list: Coordenadas de celdas detectadas
    """
    img = cv2.imread(image_path, 0)
    if img is None:
        return []
    
    if region_coords:
        y1 = region_coords["y_start"]
        y2 = region_coords["y_end"]
        x1 = region_coords["x_start"]
        x2 = region_coords["x_end"]
        img = img[y1:y2, x1:x2]
    
    # Detectar líneas horizontales
    horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
    horizontal_lines = cv2.morphologyEx(img, cv2.MORPH_OPEN, horizontal_kernel, iterations=2)
    
    # Detectar líneas verticales
    vertical_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 40))
    vertical_lines = cv2.morphologyEx(img, cv2.MORPH_OPEN, vertical_kernel, iterations=2)
    
    # Combinar líneas
    table_structure = cv2.addWeighted(horizontal_lines, 0.5, vertical_lines, 0.5, 0.0)
    
    # Encontrar contornos (celdas)
    contours, _ = cv2.findContours(table_structure, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    
    cells = []
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if w > 30 and h > 15:  # Filtrar ruido
            cells.append((x, y, w, h))
    
    return sorted(cells, key=lambda c: (c[1], c[0]))  # Ordenar por posición