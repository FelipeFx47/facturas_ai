import os
import json
from pathlib import Path

# Importar módulos propios
from preprocess.preprocess import preprocess_pil
from ocr.ocr import ocr_image, get_ocr_confidence
from extractor.extractor import extract_all, validate_extraction
from llm.llm_processor import create_llm_processor
from rag.rag_validator import create_rag_validator
from reporter.report_generator import ReportGenerator

# Rutas
INPUT_FOLDER = "input"
OUTPUT_FOLDER = "output"
REPORTS_FOLDER = "reports"
DOCS_FOLDER = "docs"

def process_single_invoice(image_path, llm_processor, rag_validator, report_gen):
    """
    Procesa una factura completa.
    
    Args:
        image_path: Ruta de la imagen
        llm_processor: Instancia de LLMProcessor
        rag_validator: Instancia de RAGValidator
        report_gen: Instancia de ReportGenerator
    
    Returns:
        dict: Datos extraídos y validados
    """
    
    image_name = os.path.basename(image_path)
    print(f"\n{'='*60}")
    print(f"📄 Procesando: {image_name}")
    print(f"{'='*60}")
    
    # 1. PREPROCESAMIENTO
    print("🔄 Paso 1/6: Preprocesamiento de imagen...")
    try:
        preprocessed_img = preprocess_pil(image_path)
        print("   ✅ Imagen preprocesada")
    except Exception as e:
        print(f"   ⚠️ Error en preprocesamiento: {e}")
        print("   ℹ️ Continuando con imagen original")
        preprocessed_img = image_path
    
    # 2. OCR
    print("🔄 Paso 2/6: Extracción de texto (OCR)...")
    try:
        text, boxes = ocr_image(preprocessed_img, lang="spa")
        confidence = get_ocr_confidence(boxes)
        print(f"   ✅ Texto extraído (Confianza: {confidence:.1f}%)")
        print(f"   ℹ️ Caracteres detectados: {len(text)}")
    except Exception as e:
        print(f"   ❌ Error en OCR: {e}")
        return None
    
    # 3. EXTRACCIÓN DE CAMPOS
    print("🔄 Paso 3/6: Extracción de campos estructurados...")
    try:
        extracted_data = extract_all(text, boxes, confidence)
        print(f"   ✅ Campos extraídos:")
        print(f"      - Número: {extracted_data['encabezado'].get('numero_factura', 'N/A')}")
        print(f"      - Proveedor: {extracted_data['encabezado'].get('proveedor', 'N/A')}")
        print(f"      - Total: ${extracted_data['totales'].get('total', 'N/A')}")
        print(f"      - Items: {len(extracted_data['items'])}")
    except Exception as e:
        print(f"   ❌ Error en extracción: {e}")
        return None
    
    # 4. NORMALIZACIÓN CON LLM
    print("🔄 Paso 4/6: Normalización con LLM...")
    try:
        normalized_data = llm_processor.normalize_fields(extracted_data, text)
        
        if normalized_data != extracted_data:
            print("   ✅ Datos normalizados por LLM")
            if 'correcciones' in normalized_data:
                for corr in normalized_data.get('correcciones', []):
                    print(f"      - {corr}")
        else:
            print("   ℹ️ LLM no disponible, usando extracción básica")
            normalized_data = extracted_data
    except Exception as e:
        print(f"   ⚠️ Error en LLM: {e}")
        normalized_data = extracted_data
    
    # 5. VALIDACIÓN CON RAG
    print("🔄 Paso 5/6: Validación con documentos de políticas (RAG)...")
    try:
        validations = rag_validator.validate_invoice(normalized_data)
        print(f"   ✅ {len(validations)} validaciones realizadas")
        
        for val in validations:
            status = "✓" if val.get('cumple') else "✗"
            print(f"      {status} {val['campo']}: {val['fuente']}")
    except Exception as e:
        print(f"   ⚠️ Error en validación RAG: {e}")
        validations = []
    
    # Validación básica de coherencia
    basic_validation = validate_extraction(normalized_data)
    if basic_validation['errors']:
        print(f"   ❌ Errores detectados:")
        for err in basic_validation['errors']:
            print(f"      - {err}")
    
    if basic_validation['warnings']:
        print(f"   ⚠️ Advertencias:")
        for warn in basic_validation['warnings']:
            print(f"      - {warn}")
    
    # 6. GENERACIÓN DE REPORTE
    print("🔄 Paso 6/6: Generando reporte...")
    try:
        # Guardar JSON
        json_filename = f"{Path(image_name).stem}.json"
        json_path = os.path.join(OUTPUT_FOLDER, json_filename)
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(normalized_data, f, indent=4, ensure_ascii=False)
        
        print(f"   ✅ JSON guardado: {json_path}")
        
        # Generar reporte HTML
        html_path = report_gen.generate_html_report(
            normalized_data, 
            image_path, 
            validations
        )
        
        print(f"   ✅ Reporte HTML: {html_path}")
        
        # Intentar generar PDF
        pdf_path = report_gen.html_to_pdf(html_path)
        if pdf_path:
            print(f"   ✅ Reporte PDF: {pdf_path}")
        
    except Exception as e:
        print(f"   ⚠️ Error generando reporte: {e}")
    
    print(f"\n✅ Procesamiento completado para {image_name}")
    
    return normalized_data


def process_all_invoices():
    """Pipeline principal que procesa todas las facturas."""
    
    print("\n" + "="*60)
    print("🚀 SISTEMA DE EXTRACCIÓN DE DATOS DE FACTURAS")
    print("="*60 + "\n")
    
    # Crear carpetas si no existen
    for folder in [OUTPUT_FOLDER, REPORTS_FOLDER, DOCS_FOLDER]:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"📁 Carpeta creada: {folder}")
    
    # Inicializar componentes
    print("\n🔧 Inicializando componentes...")
    llm_processor = create_llm_processor()
    rag_validator = create_rag_validator(DOCS_FOLDER)
    report_gen = ReportGenerator(REPORTS_FOLDER)
    
    # Buscar imágenes en carpeta input
    if not os.path.exists(INPUT_FOLDER):
        print(f"\n❌ Error: La carpeta '{INPUT_FOLDER}' no existe.")
        print(f"   Por favor, crea la carpeta y coloca las imágenes de facturas.")
        return
    
    image_extensions = ('.png', '.jpg', '.jpeg', '.tif', '.tiff', '.bmp')
    images = [f for f in os.listdir(INPUT_FOLDER) 
              if f.lower().endswith(image_extensions)]
    
    if not images:
        print(f"\n⚠️ No se encontraron imágenes en '{INPUT_FOLDER}'")
        print(f"   Formatos soportados: {', '.join(image_extensions)}")
        return
    
    print(f"\n📊 Se procesarán {len(images)} facturas\n")
    
    # Procesar cada factura
    all_results = []
    
    for i, img in enumerate(images, 1):
        image_path = os.path.join(INPUT_FOLDER, img)
        
        print(f"\n[{i}/{len(images)}] ", end="")
        
        result = process_single_invoice(
            image_path, 
            llm_processor, 
            rag_validator, 
            report_gen
        )
        
        if result:
            all_results.append(result)
    
    # Generar reporte consolidado
    if all_results:
        print(f"\n{'='*60}")
        print("📊 Generando reporte consolidado...")
        print(f"{'='*60}\n")
        
        consolidated_path = report_gen.generate_consolidated_report(all_results)
        print(f"✅ Reporte consolidado: {consolidated_path}")
    
    # Resumen final
    print(f"\n{'='*60}")
    print("✅ PROCESAMIENTO COMPLETADO")
    print(f"{'='*60}")
    print(f"\n📈 Resumen:")
    print(f"   - Total de facturas: {len(images)}")
    print(f"   - Procesadas exitosamente: {len(all_results)}")
    print(f"   - Con errores: {len(images) - len(all_results)}")
    print(f"\n📁 Salidas generadas:")
    print(f"   - JSONs: {OUTPUT_FOLDER}/")
    print(f"   - Reportes: {REPORTS_FOLDER}/")
    print(f"\n💡 Próximos pasos:")
    print(f"   1. Revisar reportes HTML en '{REPORTS_FOLDER}'")
    print(f"   2. Verificar JSONs en '{OUTPUT_FOLDER}'")
    print(f"   3. Agregar documentos de políticas en '{DOCS_FOLDER}' para mejorar validaciones")
    

if __name__ == "__main__":
    try:
        process_all_invoices()
    except KeyboardInterrupt:
        print("\n\n⚠️ Proceso interrumpido por el usuario")
    except Exception as e:
        print(f"\n\n❌ Error fatal: {e}")
        import traceback
        traceback.print_exc()