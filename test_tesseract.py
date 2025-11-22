import pytesseract
from PIL import Image

pytesseract.pytesseract.tesseract_cmd = r'<C:\Program Files\Tesseract-OCR\tesseract.exe>'

print("Tesseract funcionando en Python")
print("Intentando abrir imagen...")

img = Image.open("prueba.png")
print("Imagen cargada correctamente!")

texto = pytesseract.image_to_string(img, lang="spa")

print("\nTexto detectado:")
print(texto)
