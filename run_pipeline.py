import os
import json
from ocr.ocr import ocr_image
from extractor.extractor import extract_all

# Rutas
INPUT_FOLDER = "input"
OUTPUT_FOLDER = "output"

def process_images():
    # Crear carpeta output si no existe
    if not os.path.exists(OUTPUT_FOLDER):
        os.makedirs(OUTPUT_FOLDER)

    # Leer todos los archivos en input
    images = [f for f in os.listdir(INPUT_FOLDER) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]

    for img in images:
        image_path = os.path.join(INPUT_FOLDER, img)
        print(f"\n📄 Procesando: {image_path}")

        # 1. OCR
        text = ocr_image(image_path)

        # 2. Extracción
        extracted = extract_all(text)

        # 3. Guardar JSON
        output_file = os.path.join(OUTPUT_FOLDER, img + ".json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(extracted, f, indent=4, ensure_ascii=False)

        print(f"✅ Resultado guardado en: {output_file}")

if __name__ == "__main__":
    process_images()
