# extractor/extractor.py

import re
from datetime import datetime

def extract_header(text):
    """Extrae datos básicos del encabezado."""
    header = {}

    # Fecha - múltiples formatos
    fecha_patterns = [
        r"(\d{4}-\d{2}-\d{2})",  # 2025-11-21
        r"(\d{2}/\d{2}/\d{4})",  # 21/11/2025
        r"(\d{2}-\d{2}-\d{4})",  # 21-11-2025
        r"Fecha[:\s]+(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"
    ]
    
    fecha = None
    for pattern in fecha_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fecha = match.group(1) if len(match.groups()) == 1 else match.group(1)
            break
    
    header["fecha"] = normalize_date(fecha) if fecha else None

    # Número de factura - múltiples variantes
    num_patterns = [
        r"(?:Factura|Invoice|No\.?|N[úu]mero)[:\s#]*([A-Z0-9\-]+)",
        r"(?:FAC|FACT)[:\s]*([0-9\-]+)"
    ]
    
    numero = None
    for pattern in num_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            numero = match.group(1).strip()
            break
    
    header["numero_factura"] = numero

    # Proveedor
    proveedor_patterns = [
        r"(?:Proveedor|Vendedor|Empresa)[:\s]+(.+?)(?:\n|NIT|RUT)",
        r"^([A-Z][A-Za-z\s]+(?:S\.?A\.?|LTDA|SAS)?)",  # Primera línea con razón social
    ]
    
    proveedor = None
    for pattern in proveedor_patterns:
        match = re.search(pattern, text, re.MULTILINE)
        if match:
            proveedor = match.group(1).strip()
            break
    
    header["proveedor"] = proveedor

    # NIT/RUT
    nit_patterns = [
        r"(?:NIT|RUT)[:\s]*([0-9\.\-]+)",
        r"(?:Tax ID|ID)[:\s]*([0-9\-]+)"
    ]
    
    nit = None
    for pattern in nit_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            nit = match.group(1).strip()
            break
    
    header["nit"] = nit

    # Dirección
    direccion = re.search(r"(?:Direcci[oó]n|Address)[:\s]+(.+)", text, re.IGNORECASE)
    header["direccion"] = direccion.group(1).strip() if direccion else None

    return header


def extract_totals(text):
    """Extrae subtotal, impuestos y total."""
    totals = {}

    # Total - más robusto
    total_patterns = [
        r"Total[:\s]*\$?\s*([\d\.,]+)",
        r"Total\s+a\s+Pagar[:\s]*\$?\s*([\d\.,]+)",
        r"Total\s+General[:\s]*\$?\s*([\d\.,]+)"
    ]
    
    total = None
    for pattern in total_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            total = match.group(1)
            break
    
    totals["total"] = normalize_currency(total) if total else None

    # Subtotal
    subtotal_patterns = [
        r"Subtotal[:\s]*\$?\s*([\d\.,]+)",
        r"Sub-total[:\s]*\$?\s*([\d\.,]+)",
        r"Base[:\s]*\$?\s*([\d\.,]+)"
    ]
    
    subtotal = None
    for pattern in subtotal_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            subtotal = match.group(1)
            break
    
    totals["subtotal"] = normalize_currency(subtotal) if subtotal else None

    # IVA/Impuestos
    iva_patterns = [
        r"(?:IVA|Impuesto)[:\s]*\$?\s*([\d\.,]+)",
        r"Tax[:\s]*\$?\s*([\d\.,]+)"
    ]
    
    iva = None
    for pattern in iva_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            iva = match.group(1)
            break
    
    totals["iva"] = normalize_currency(iva) if iva else None

    # Moneda
    moneda = re.search(r"(COP|USD|EUR|MXN|\$|€)", text)
    totals["moneda"] = moneda.group(1) if moneda else "COP"

    return totals


def extract_items(text):
    """
    Extrae ítems de la tabla usando patrones.
    Busca líneas con: descripción, cantidad, precio unitario, valor
    """
    items = []
    
    # Patrón para líneas de items
    # Ejemplo: "Producto ABC    5    $10.000    $50.000"
    pattern = r"(.{10,50}?)\s+(\d+)\s+\$?\s*([\d\.,]+)\s+\$?\s*([\d\.,]+)"
    
    matches = re.finditer(pattern, text)
    
    for match in matches:
        item = {
            "descripcion": match.group(1).strip(),
            "cantidad": int(match.group(2)),
            "precio_unitario": normalize_currency(match.group(3)),
            "valor_linea": normalize_currency(match.group(4))
        }
        items.append(item)
    
    return items


def normalize_date(date_str):
    """Normaliza fecha al formato YYYY-MM-DD."""
    if not date_str:
        return None
    
    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%m/%d/%Y",
        "%Y/%m/%d"
    ]
    
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    
    return date_str


def normalize_currency(value_str):
    """Normaliza valores monetarios."""
    if not value_str:
        return None
    
    # Remover símbolos y espacios
    cleaned = value_str.replace("$", "").replace(",", "").replace(".", "").strip()
    
    try:
        # Intentar convertir a float
        return float(cleaned)
    except ValueError:
        return value_str


def extract_all(text, boxes=None, ocr_confidence=None):
    """Función principal usada por run_pipeline.py"""
    
    result = {
        "encabezado": extract_header(text),
        "totales": extract_totals(text),
        "items": extract_items(text),
        "metadata": {
            "ocr_boxes": len(boxes['text']) if boxes and 'text' in boxes else 0,
            "ocr_confidence": ocr_confidence,
            "quality": "buena" if (ocr_confidence and ocr_confidence > 70) else "regular"
        }
    }
    
    return result


def validate_extraction(result):
    """
    Valida coherencia de los datos extraídos.
    
    Args:
        result: Diccionario con datos extraídos
    
    Returns:
        dict: Errores y advertencias encontrados
    """
    warnings = []
    errors = []
    
    # Validar que el resultado tenga la estructura esperada
    if not isinstance(result, dict):
        errors.append("Resultado no es un diccionario válido")
        return {"errors": errors, "warnings": warnings, "valid": False}
    
    # Validar encabezado
    encabezado = result.get("encabezado", {})
    if not encabezado:
        warnings.append("Encabezado vacío")
    
    # Validar fecha
    fecha = encabezado.get("fecha")
    if fecha:
        try:
            dt = datetime.strptime(fecha, "%Y-%m-%d")
            if dt > datetime.now():
                warnings.append("Fecha de factura es futura")
        except (ValueError, TypeError):
            errors.append("Formato de fecha inválido")
    else:
        errors.append("Fecha no encontrada")
    
    # Validar número de factura
    if not encabezado.get("numero_factura"):
        errors.append("Número de factura no encontrado")
    
    # Validar proveedor
    if not encabezado.get("proveedor"):
        warnings.append("Proveedor no encontrado")
    
    # Validar totales
    totales = result.get("totales", {})
    if not totales:
        warnings.append("Totales vacíos")
    
    subtotal = totales.get("subtotal")
    iva = totales.get("iva")
    total = totales.get("total")
    
    # Validar que los totales sean números
    if subtotal is not None and not isinstance(subtotal, (int, float)):
        warnings.append("Subtotal no es un número válido")
        
    if iva is not None and not isinstance(iva, (int, float)):
        warnings.append("IVA no es un número válido")
        
    if total is not None and not isinstance(total, (int, float)):
        warnings.append("Total no es un número válido")
    
    # Validar coherencia de totales
    if subtotal and iva and total:
        try:
            expected_total = float(subtotal) + float(iva)
            actual_total = float(total)
            if abs(expected_total - actual_total) > 10:  # Margen de 10
                warnings.append(f"Total no coincide: esperado {expected_total:.2f} vs {actual_total:.2f}")
        except (ValueError, TypeError):
            warnings.append("No se pudo validar coherencia de totales")
    else:
        warnings.append("Falta información de totales para validar coherencia")
    
    # Validar items
    items = result.get("items", [])
    if not items:
        warnings.append("No se detectaron ítems en la tabla")
    else:
        # Validar cada item
        for i, item in enumerate(items):
            if not item.get("descripcion"):
                warnings.append(f"Item {i+1}: Sin descripción")
            if not item.get("cantidad"):
                warnings.append(f"Item {i+1}: Sin cantidad")
            if not item.get("precio_unitario"):
                warnings.append(f"Item {i+1}: Sin precio unitario")
    
    # Validar metadata
    metadata = result.get("metadata", {})
    confidence = metadata.get("ocr_confidence")
    if confidence and confidence < 50:
        warnings.append(f"Confianza OCR baja ({confidence:.1f}%)")
    
    return {
        "errors": errors,
        "warnings": warnings,
        "valid": len(errors) == 0
    }