# preprocess/preprocess.py
import cv2
import numpy as np
from PIL import Image

def deskew_image(image):
    """Corrige la inclinación de la imagen."""
    # Convertir a escala de grises
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Detectar bordes
    edges = cv2.Canny(gray, 50, 150, apertureSize=3)
    
    # Detectar líneas con Hough Transform
    lines = cv2.HoughLines(edges, 1, np.pi/180, 200)
    
    if lines is not None:
        # Calcular ángulo promedio
        angles = []
        for rho, theta in lines[:10, 0]:
            angle = np.degrees(theta) - 90
            angles.append(angle)
        
        median_angle = np.median(angles)
        
        # Rotar imagen si el ángulo es significativo
        if abs(median_angle) > 0.5:
            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, median_angle, 1.0)
            image = cv2.warpAffine(image, M, (w, h), 
                                   flags=cv2.INTER_CUBIC, 
                                   borderMode=cv2.BORDER_REPLICATE)
    
    return image


def denoise_image(image):
    """Elimina ruido de la imagen."""
    return cv2.fastNlMeansDenoisingColored(image, None, 10, 10, 7, 21)


def binarize_image(image):
    """Convierte la imagen a blanco y negro con umbral adaptativo."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    binary = cv2.adaptiveThreshold(
        gray, 255, 
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY, 
        11, 2
    )
    return binary


def enhance_contrast(image):
    """Mejora el contraste de la imagen."""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    enhanced = clahe.apply(gray)
    return cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)


def resize_image(image, max_width=2000, max_height=2000):
    """Redimensiona la imagen manteniendo aspecto."""
    h, w = image.shape[:2]
    
    if w > max_width or h > max_height:
        scale = min(max_width/w, max_height/h)
        new_w = int(w * scale)
        new_h = int(h * scale)
        image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    return image


def preprocess_invoice(image_path, output_path=None):
    """
    Pipeline completo de preprocesamiento.
    
    Args:
        image_path: Ruta de la imagen original
        output_path: Ruta para guardar imagen procesada (opcional)
    
    Returns:
        image: Imagen procesada
        binary: Imagen binarizada para OCR
    """
    # Leer imagen
    image = cv2.imread(image_path)
    
    if image is None:
        raise ValueError(f"No se pudo leer la imagen: {image_path}")
    
    # 1. Redimensionar si es muy grande
    image = resize_image(image)
    
    # 2. Mejorar contraste
    image = enhance_contrast(image)
    
    # 3. Eliminar ruido
    image = denoise_image(image)
    
    # 4. Corregir inclinación
    image = deskew_image(image)
    
    # 5. Binarizar para OCR
    binary = binarize_image(image)
    
    # Guardar si se especifica ruta
    if output_path:
        cv2.imwrite(output_path, binary)
    
    return image, binary


def preprocess_pil(image_path):
    """Versión que retorna PIL Image para pytesseract."""
    _, binary = preprocess_invoice(image_path)
    return Image.fromarray(binary)