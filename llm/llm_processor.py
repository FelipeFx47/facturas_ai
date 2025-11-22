# llm/llm_processor.py
import json
import os

# Opción 1: OpenAI (requiere API key)
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Opción 2: Transformers local (HuggingFace)
try:
    from transformers import pipeline
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False


class LLMProcessor:
    """Procesador de lenguaje para normalizar y completar extracciones."""
    
    def __init__(self, provider="openai", model="gpt-3.5-turbo"):
        self.provider = provider
        self.model = model
        self.client = None
        self.pipeline = None
        
        if provider == "openai" and OPENAI_AVAILABLE:
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                try:
                    self.client = OpenAI(api_key=api_key)
                    print("✅ LLM: OpenAI conectado")
                except Exception as e:
                    print(f"⚠️ Error conectando OpenAI: {e}")
                    self.client = None
            else:
                print("⚠️ OPENAI_API_KEY no configurada. LLM deshabilitado.")
                self.client = None
        elif provider == "local" and TRANSFORMERS_AVAILABLE:
            # Modelo local pequeño para completar texto
            try:
                self.pipeline = pipeline("text-generation", model="gpt2")
                print("✅ LLM: Modelo local cargado")
            except Exception as e:
                print(f"⚠️ Error cargando modelo local: {e}")
                self.pipeline = None
        else:
            print("ℹ️ LLM no disponible. Ejecutando en modo básico.")
            self.client = None
    
    def normalize_fields(self, extracted_data, original_text):
        """
        Usa LLM para normalizar campos ambiguos o faltantes.
        
        Args:
            extracted_data: Datos extraídos con regex
            original_text: Texto OCR original
        
        Returns:
            dict: Datos normalizados con explicaciones
        """
        if not self.client:
            # Sin LLM, retornar datos originales
            return extracted_data
        
        # Limitar texto para no exceder límites de tokens
        text_sample = original_text[:1000] if len(original_text) > 1000 else original_text
        
        prompt = f"""
Eres un asistente experto en procesar facturas. Dada la siguiente extracción de datos y el texto OCR original, normaliza y completa los campos faltantes o ambiguos.

Datos extraídos:
{json.dumps(extracted_data, indent=2, ensure_ascii=False)}

Texto OCR (muestra):
{text_sample}

Instrucciones:
1. Normaliza fechas al formato YYYY-MM-DD
2. Completa campos vacíos si es posible inferirlos del texto
3. Normaliza nombres de proveedores (mayúsculas, eliminar caracteres especiales)
4. Valida que los totales sean coherentes
5. Explica cualquier ambigüedad o corrección realizada

Responde en formato JSON con esta estructura:
{{
  "encabezado": {{}},
  "totales": {{}},
  "items": [],
  "correcciones": ["explicación de cambios"],
  "ambiguedades": ["campos con dudas"]
}}
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Eres un experto en procesamiento de facturas."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1000
            )
            
            result = response.choices[0].message.content
            
            # Intentar parsear JSON
            try:
                # Limpiar markdown si existe
                if "```json" in result:
                    result = result.split("```json")[1].split("```")[0]
                elif "```" in result:
                    result = result.split("```")[1].split("```")[0]
                
                normalized = json.loads(result.strip())
                return normalized
            except json.JSONDecodeError:
                print("⚠️ LLM no retornó JSON válido")
                return extracted_data
                
        except Exception as e:
            print(f"⚠️ Error en LLM: {e}")
            return extracted_data
    
    def explain_ambiguity(self, field_name, extracted_value, context):
        """Explica por qué un campo es ambiguo y sugiere interpretación."""
        
        if not self.client:
            return f"Campo {field_name} no detectado con certeza."
        
        context_sample = context[:300] if len(context) > 300 else context
        
        prompt = f"""
El campo "{field_name}" extraído de una factura tiene el valor "{extracted_value}".

Contexto:
{context_sample}

¿Este valor es correcto? ¿Hay ambigüedad? Explica brevemente.
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.5,
                max_tokens=150
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            return f"No se pudo analizar: {e}"
    
    def complete_missing_items(self, items_text):
        """Intenta extraer items usando LLM cuando el regex falla."""
        
        if not self.client:
            return []
        
        prompt = f"""
Extrae los ítems de esta sección de factura y devuélvelos en formato JSON.

Texto:
{items_text[:500]}

Formato esperado:
[
  {{
    "descripcion": "Producto X",
    "cantidad": 5,
    "precio_unitario": 1000.0,
    "valor_linea": 5000.0
  }}
]

Responde SOLO con el array JSON, sin explicaciones.
"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=500
            )
            
            result = response.choices[0].message.content.strip()
            
            # Limpiar markdown si está presente
            if result.startswith("```"):
                result = result.split("```")[1]
                if result.startswith("json"):
                    result = result[4:]
                result = result.split("```")[0]
            
            items = json.loads(result.strip())
            return items
            
        except Exception as e:
            print(f"⚠️ Error extrayendo items con LLM: {e}")
            return []


def create_llm_processor():
    """Factory para crear procesador LLM según disponibilidad."""
    
    # Intentar OpenAI primero
    if OPENAI_AVAILABLE and os.getenv("OPENAI_API_KEY"):
        return LLMProcessor(provider="openai", model="gpt-3.5-turbo")
    
    # Intentar modelo local
    if TRANSFORMERS_AVAILABLE:
        print("ℹ️ Usando modelo local (limitado)")
        return LLMProcessor(provider="local")
    
    # Modo sin LLM
    print("ℹ️ Ejecutando sin LLM. Instala openai o transformers para mejores resultados.")
    return LLMProcessor(provider=None)