# setup.py
"""
Script de configuración inicial para el proyecto de extracción de facturas.
Verifica dependencias, crea estructura de carpetas y ejecuta pruebas básicas.
"""

import os
import sys
import subprocess
from pathlib import Path

def print_header(text):
    """Imprime un encabezado con formato."""
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}\n")

def check_python_version():
    """Verifica que la versión de Python sea compatible."""
    print_header("Verificando versión de Python")
    
    version = sys.version_info
    print(f"Python {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Se requiere Python 3.8 o superior")
        return False
    
    print("✅ Versión de Python compatible")
    return True

def check_tesseract():
    """Verifica que Tesseract esté instalado."""
    print_header("Verificando Tesseract OCR")
    
    try:
        result = subprocess.run(
            ['tesseract', '--version'],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            version_line = result.stdout.split('\n')[0]
            print(f"✅ {version_line}")
            return True
        else:
            print("❌ Tesseract no encontrado")
            return False
            
    except FileNotFoundError:
        print("❌ Tesseract no está instalado")
        print("\nInstrucciones de instalación:")
        print("  Windows: https://github.com/UB-Mannheim/tesseract/wiki")
        print("  Linux: sudo apt-get install tesseract-ocr tesseract-ocr-spa")
        print("  Mac: brew install tesseract tesseract-lang")
        return False

def create_directory_structure():
    """Crea la estructura de carpetas del proyecto."""
    print_header("Creando estructura de carpetas")
    
    folders = [
        "input",
        "output",
        "reports",
        "docs",
        "preprocess",
        "ocr",
        "extractor",
        "llm",
        "rag",
        "reporter"
    ]
    
    for folder in folders:
        path = Path(folder)
        if not path.exists():
            path.mkdir(parents=True)
            print(f"✅ Carpeta creada: {folder}/")
        else:
            print(f"ℹ️  Carpeta ya existe: {folder}/")
    
    # Crear archivos __init__.py
    modules = ["preprocess", "ocr", "extractor", "llm", "rag", "reporter"]
    for module in modules:
        init_file = Path(module) / "__init__.py"
        if not init_file.exists():
            init_file.touch()
            print(f"✅ Creado {module}/__init__.py")

def check_dependencies():
    """Verifica las dependencias de Python."""
    print_header("Verificando dependencias de Python")
    
    required = [
        ("PIL", "pillow"),
        ("cv2", "opencv-python"),
        ("pytesseract", "pytesseract"),
        ("numpy", "numpy"),
    ]
    
    optional = [
        ("PyPDF2", "PyPDF2"),
        ("docx", "python-docx"),
        ("jinja2", "jinja2"),
        ("openai", "openai"),
        ("sentence_transformers", "sentence-transformers"),
        ("faiss", "faiss-cpu"),
    ]
    
    missing_required = []
    missing_optional = []
    
    print("Dependencias obligatorias:")
    for module, package in required:
        try:
            __import__(module)
            print(f"  ✅ {package}")
        except ImportError:
            print(f"  ❌ {package}")
            missing_required.append(package)
    
    print("\nDependencias opcionales:")
    for module, package in optional:
        try:
            __import__(module)
            print(f"  ✅ {package}")
        except ImportError:
            print(f"  ⚠️  {package} (opcional)")
            missing_optional.append(package)
    
    return missing_required, missing_optional

def install_dependencies(packages):
    """Intenta instalar paquetes faltantes."""
    if not packages:
        return True
    
    print(f"\n¿Desea instalar los paquetes faltantes? (s/n)")
    choice = input().strip().lower()
    
    if choice == 's':
        print("\nInstalando paquetes...")
        try:
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", *packages
            ])
            print("✅ Paquetes instalados correctamente")
            return True
        except subprocess.CalledProcessError:
            print("❌ Error al instalar paquetes")
            return False
    
    return False

def create_sample_docs():
    """Crea documentos de ejemplo para RAG."""
    print_header("Creando documentos de ejemplo")
    
    docs_folder = Path("docs")
    sample_file = docs_folder / "politicas_ejemplo.txt"
    
    if sample_file.exists():
        print("ℹ️  Archivo de ejemplo ya existe")
        return
    
    sample_content = """
POLÍTICAS DE FACTURAS - EMPRESA XYZ

1. FORMATO DE NIT
   - El NIT debe tener formato: XXX.XXX.XXX-X
   - Debe estar registrado en el catálogo de proveedores

2. IMPUESTO AL VALOR AGREGADO (IVA)
   - El IVA estándar es del 19%
   - Productos exentos: 0%
   - Alimentos básicos: 5%

3. FECHAS VÁLIDAS
   - Las facturas no pueden tener fecha futura
   - Las facturas deben ser del periodo fiscal actual
   - Fecha máxima de antigüedad: 90 días

4. TOTALES
   - El total debe ser exactamente: Subtotal + IVA
   - Se permite margen de error de $10 por redondeo

5. PROVEEDORES APROBADOS
   - Todos los proveedores deben estar en el catálogo
   - Se requiere verificación anual de documentos
   - NIT debe coincidir con registros

6. VALIDACIÓN DE ITEMS
   - Cada ítem debe tener descripción clara
   - Cantidad debe ser número entero positivo
   - Precio unitario debe ser coherente con catálogo
"""
    
    with open(sample_file, 'w', encoding='utf-8') as f:
        f.write(sample_content)
    
    print(f"✅ Archivo de ejemplo creado: {sample_file}")
    print("   Edita este archivo o agrega tus propios PDFs/DOCX en la carpeta docs/")

def create_sample_invoice():
    """Crea una imagen de factura de ejemplo."""
    print_header("Creando factura de ejemplo")
    
    input_folder = Path("input")
    
    # Verificar si ya hay imágenes
    images = list(input_folder.glob("*.png")) + list(input_folder.glob("*.jpg"))
    
    if images:
        print(f"ℹ️  Ya hay {len(images)} imágenes en la carpeta input/")
        return
    
    print("\n⚠️  No se encontraron imágenes de facturas en input/")
    print("\nPor favor, agrega imágenes de facturas en la carpeta 'input/'")
    print("Formatos soportados: PNG, JPG, JPEG, TIF, TIFF, BMP")
    print("\nPara el proyecto final necesitas mínimo 50 facturas")

def run_test():
    """Ejecuta una prueba básica del sistema."""
    print_header("Ejecutando prueba básica")
    
    try:
        import pytesseract
        from PIL import Image
        import numpy as np
        
        print("✅ Importaciones correctas")
        
        # Verificar que pytesseract puede encontrar tesseract
        try:
            version = pytesseract.get_tesseract_version()
            print(f"✅ Tesseract accesible: versión {version}")
        except Exception as e:
            print(f"⚠️  Tesseract no accesible desde Python: {e}")
            print("\nEdita ocr/ocr.py y ajusta la ruta de tesseract:")
            print('pytesseract.pytesseract.tesseract_cmd = r"RUTA_A_TESSERACT"')
        
        return True
        
    except ImportError as e:
        print(f"❌ Error de importación: {e}")
        return False

def main():
    """Función principal de configuración."""
    print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   CONFIGURACIÓN DEL SISTEMA DE EXTRACCIÓN DE FACTURAS       ║
║                                                              ║
║   Proyecto Final - Deep Learning                            ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """)
    
    # 1. Verificar Python
    if not check_python_version():
        print("\n❌ Configuración abortada: Python incompatible")
        return
    
    # 2. Verificar Tesseract
    tesseract_ok = check_tesseract()
    
    # 3. Crear estructura
    create_directory_structure()
    
    # 4. Verificar dependencias
    missing_req, missing_opt = check_dependencies()
    
    if missing_req:
        print(f"\n⚠️  Faltan dependencias obligatorias: {', '.join(missing_req)}")
        install_dependencies(missing_req)
    
    if missing_opt:
        print(f"\n💡 Dependencias opcionales no instaladas:")
        print(f"   {', '.join(missing_opt)}")
        print("\n   Para funcionalidad completa, instala con:")
        print("   pip install -r requirements.txt")
    
    # 5. Crear documentos de ejemplo
    create_sample_docs()
    
    # 6. Verificar imágenes
    create_sample_invoice()
    
    # 7. Prueba básica
    if tesseract_ok:
        run_test()
    
    # Resumen final
    print_header("RESUMEN DE CONFIGURACIÓN")
    
    print("Estado del sistema:")
    print(f"  {'✅' if tesseract_ok else '❌'} Tesseract OCR")
    print(f"  {'✅' if not missing_req else '❌'} Dependencias obligatorias")
    print(f"  {'✅' if not missing_opt else '⚠️ '} Dependencias opcionales")
    
    print("\n📁 Estructura de carpetas creada:")
    print("  ✅ input/    - Coloca aquí tus facturas")
    print("  ✅ output/   - Salida JSON")
    print("  ✅ reports/  - Reportes HTML/PDF")
    print("  ✅ docs/     - Documentos de políticas")
    
    print("\n🚀 Próximos pasos:")
    print("  1. Agregar imágenes de facturas en input/")
    print("  2. (Opcional) Agregar PDFs de políticas en docs/")
    print("  3. (Opcional) Configurar OPENAI_API_KEY")
    print("  4. Ejecutar: python run_pipeline.py")
    
    if not tesseract_ok:
        print("\n⚠️  IMPORTANTE: Instala Tesseract antes de continuar")
    
    print("\n" + "="*60)
    print("Configuración completada")
    print("="*60 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Configuración interrumpida por el usuario")
    except Exception as e:
        print(f"\n\n❌ Error durante la configuración: {e}")
        import traceback
        traceback.print_exc()