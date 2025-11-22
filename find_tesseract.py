"""
Script para encontrar Tesseract en Windows y configurarlo automáticamente
"""
import os
import subprocess
from pathlib import Path

def find_tesseract_windows():
    """Busca Tesseract en las ubicaciones comunes de Windows."""
    
    print("🔍 Buscando Tesseract en tu sistema...\n")
    
    # Ubicaciones comunes
    possible_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Tesseract-OCR\tesseract.exe",
        r"C:\Users\{}\AppData\Local\Tesseract-OCR\tesseract.exe".format(os.getlogin()),
    ]
    
    # Buscar en PATH
    try:
        result = subprocess.run(
            ['where', 'tesseract'],
            capture_output=True,
            text=True,
            check=True
        )
        if result.stdout:
            path_from_where = result.stdout.strip().split('\n')[0]
            print(f"✅ Tesseract encontrado en PATH: {path_from_where}")
            return path_from_where
    except subprocess.CalledProcessError:
        pass
    
    # Buscar en ubicaciones comunes
    for path in possible_paths:
        if os.path.exists(path):
            print(f"✅ Tesseract encontrado: {path}")
            return path
    
    # Buscar en todo Program Files
    print("🔍 Buscando en Program Files...")
    program_files = [
        os.environ.get('PROGRAMFILES', r'C:\Program Files'),
        os.environ.get('PROGRAMFILES(X86)', r'C:\Program Files (x86)')
    ]
    
    for base_path in program_files:
        tesseract_path = Path(base_path) / "Tesseract-OCR" / "tesseract.exe"
        if tesseract_path.exists():
            print(f"✅ Tesseract encontrado: {tesseract_path}")
            return str(tesseract_path)
    
    print("❌ No se encontró Tesseract automáticamente")
    return None

def test_tesseract(tesseract_path):
    """Prueba que Tesseract funcione correctamente."""
    
    try:
        result = subprocess.run(
            [tesseract_path, '--version'],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            version = result.stdout.split('\n')[0]
            print(f"\n✅ Tesseract funciona correctamente!")
            print(f"   {version}")
            return True
        else:
            print(f"\n❌ Tesseract no responde correctamente")
            return False
            
    except Exception as e:
        print(f"\n❌ Error al probar Tesseract: {e}")
        return False

def update_ocr_file(tesseract_path):
    """Actualiza ocr/ocr.py con la ruta correcta."""
    
    ocr_file = Path("ocr") / "ocr.py"
    
    if not ocr_file.exists():
        print(f"\n⚠️  Archivo {ocr_file} no existe")
        return False
    
    # Leer contenido actual
    with open(ocr_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Buscar y reemplazar la línea de configuración
    new_line = f'pytesseract.pytesseract.tesseract_cmd = r"{tesseract_path}"\n'
    updated = False
    
    for i, line in enumerate(lines):
        if 'pytesseract.pytesseract.tesseract_cmd' in line and '=' in line:
            lines[i] = new_line
            updated = True
            print(f"\n📝 Línea {i+1} actualizada")
            break
    
    if not updated:
        print("\n⚠️  No se encontró la línea de configuración")
        return False
    
    # Guardar
    with open(ocr_file, 'w', encoding='utf-8') as f:
        f.writelines(lines)
    
    print(f"✅ Archivo {ocr_file} actualizado con la ruta correcta")
    return True

def test_python_tesseract():
    """Prueba que pytesseract pueda acceder a Tesseract."""
    
    try:
        import pytesseract
        from PIL import Image
        import numpy as np
        
        print("\n🧪 Probando pytesseract...")
        
        # Crear imagen de prueba simple
        img_array = np.ones((100, 200, 3), dtype=np.uint8) * 255
        img = Image.fromarray(img_array)
        
        # Intentar OCR
        version = pytesseract.get_tesseract_version()
        print(f"✅ pytesseract puede acceder a Tesseract v{version}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error en pytesseract: {e}")
        return False

def main():
    print("="*60)
    print("  CONFIGURADOR AUTOMÁTICO DE TESSERACT")
    print("="*60)
    
    # 1. Buscar Tesseract
    tesseract_path = find_tesseract_windows()
    
    if not tesseract_path:
        print("\n" + "="*60)
        print("⚠️  TESSERACT NO ENCONTRADO")
        print("="*60)
        print("\nPor favor, verifica que Tesseract esté instalado:")
        print("1. Descargar de: https://github.com/UB-Mannheim/tesseract/wiki")
        print("2. Ejecutar el instalador")
        print("3. Ejecutar este script de nuevo")
        return
    
    # 2. Probar Tesseract
    if not test_tesseract(tesseract_path):
        print("\n⚠️  Tesseract instalado pero no funciona correctamente")
        return
    
    # 3. Actualizar ocr.py
    update_ocr_file(tesseract_path)
    
    # 4. Probar Python + Tesseract
    if test_python_tesseract():
        print("\n" + "="*60)
        print("✅ CONFIGURACIÓN EXITOSA")
        print("="*60)
        print(f"\nTesseract configurado en: {tesseract_path}")
        print("\n🚀 Ahora puedes ejecutar:")
        print("   python run_pipeline.py")
    else:
        print("\n" + "="*60)
        print("⚠️  CONFIGURACIÓN PARCIAL")
        print("="*60)
        print("\nTesseract encontrado pero pytesseract tiene problemas.")
        print("Reinicia tu terminal o IDE y vuelve a intentar.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()