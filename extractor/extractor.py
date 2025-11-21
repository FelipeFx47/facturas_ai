# extractor/extractor.py

import re

def extract_header(text):
    """Extrae datos básicos del encabezado."""
    header = {}

    # Fecha
    fecha = re.search(r"(\d{4}-\d{2}-\d{2})", text)
    header["fecha"] = fecha.group(1) if fecha else None

    # Número de factura
    num = re.search(r"(Factura\s*[:#]?\s*\w+)", text, re.IGNORECASE)
    header["numero_factura"] = num.group(0) if num else None

    # Proveedor (muy simple por ahora)
    proveedor = re.search(r"Proveedor[:\s]+(.+)", text)
    header["proveedor"] = proveedor.group(1).strip() if proveedor else None

    return header


def extract_totals(text):
    """Extrae subtotal, impuestos y total."""
    totals = {}

    total = re.search(r"Total[:\s$]*([\d\.,]+)", text, re.IGNORECASE)
    totals["total"] = total.group(1) if total else None

    subtotal = re.search(r"Subtotal[:\s$]*([\d\.,]+)", text, re.IGNORECASE)
    totals["subtotal"] = subtotal.group(1) if subtotal else None

    iva = re.search(r"(IVA|Impuesto)[:\s$]*([\d\.,]+)", text, re.IGNORECASE)
    totals["iva"] = iva.group(2) if iva else None

    return totals


def extract_items(text):
    """
    Esta versión inicial NO detecta tablas reales.
    Solo devuelve una lista vacía.
    Más adelante lo mejoramos.
    """
    return []


def extract_all(text, boxes=None):
    """Función principal usada por run_pipeline.py"""

    result = {
        "encabezado": extract_header(text),
        "totales": extract_totals(text),
        "items": extract_items(text),
        "metadata": {
            "ocr_boxes": boxes,
            "quality": "pending"
        }
    }

    return result
