# rag/rag_validator.py
import os
import json
from pathlib import Path

# Dependencias opcionales
try:
    from sentence_transformers import SentenceTransformer
    import faiss
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    EMBEDDINGS_AVAILABLE = False
    print("ℹ️ sentence-transformers/faiss no instalados. RAG en modo simple.")

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("ℹ️ PyPDF2 no instalado. No se pueden leer PDFs.")

try:
    from docx import Document
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    print("ℹ️ python-docx no instalado. No se pueden leer DOCX.")


class RAGValidator:
    """Sistema RAG para validar extracciones contra políticas/manuales."""
    
    def __init__(self, docs_folder="docs"):
        self.docs_folder = docs_folder
        self.documents = []
        self.index = None
        self.model = None
        self.chunks = []
        self.chunk_metadata = []
        
        if EMBEDDINGS_AVAILABLE:
            try:
                print("🔄 Cargando modelo de embeddings...")
                self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
                print("✅ Modelo de embeddings cargado")
            except Exception as e:
                print(f"⚠️ Error cargando modelo: {e}")
                self.model = None
        
        self._load_documents()
        if self.documents and self.model:
            self._build_index()
    
    def _load_documents(self):
        """Carga y procesa documentos PDF/DOCX de la carpeta docs."""
        
        if not os.path.exists(self.docs_folder):
            print(f"ℹ️ Carpeta {self.docs_folder} no existe. Creándola...")
            os.makedirs(self.docs_folder)
            return
        
        docs_path = Path(self.docs_folder)
        
        # Procesar PDFs
        if PDF_AVAILABLE:
            for pdf_file in docs_path.glob("*.pdf"):
                text = self._extract_pdf(pdf_file)
                if text:
                    self.documents.append({
                        "file": pdf_file.name,
                        "text": text,
                        "type": "pdf"
                    })
        
        # Procesar DOCX
        if DOCX_AVAILABLE:
            for docx_file in docs_path.glob("*.docx"):
                text = self._extract_docx(docx_file)
                if text:
                    self.documents.append({
                        "file": docx_file.name,
                        "text": text,
                        "type": "docx"
                    })
        
        # Procesar TXT
        for txt_file in docs_path.glob("*.txt"):
            text = self._extract_txt(txt_file)
            if text:
                self.documents.append({
                    "file": txt_file.name,
                    "text": text,
                    "type": "txt"
                })
        
        if self.documents:
            print(f"✅ Cargados {len(self.documents)} documentos para RAG")
        else:
            print(f"ℹ️ No se encontraron documentos en {self.docs_folder}")
    
    def _extract_pdf(self, pdf_path):
        """Extrae texto de PDF."""
        try:
            with open(pdf_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text()
                return text
        except Exception as e:
            print(f"⚠️ Error leyendo {pdf_path}: {e}")
            return None
    
    def _extract_docx(self, docx_path):
        """Extrae texto de DOCX."""
        try:
            doc = Document(docx_path)
            text = "\n".join([para.text for para in doc.paragraphs])
            return text
        except Exception as e:
            print(f"⚠️ Error leyendo {docx_path}: {e}")
            return None
    
    def _extract_txt(self, txt_path):
        """Extrae texto de TXT."""
        try:
            with open(txt_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            print(f"⚠️ Error leyendo {txt_path}: {e}")
            return None
    
    def _build_index(self):
        """Construye índice FAISS con embeddings."""
        
        if not EMBEDDINGS_AVAILABLE or not self.documents or not self.model:
            return
        
        print("🔄 Construyendo índice RAG...")
        
        # Dividir documentos en chunks
        chunks = []
        chunk_metadata = []
        
        for doc in self.documents:
            # Dividir en párrafos o secciones
            paragraphs = doc["text"].split("\n\n")
            
            for i, para in enumerate(paragraphs):
                if len(para.strip()) > 50:  # Filtrar vacíos
                    chunks.append(para.strip())
                    chunk_metadata.append({
                        "file": doc["file"],
                        "chunk_id": i
                    })
        
        if not chunks:
            print("⚠️ No se generaron chunks de texto")
            return
        
        try:
            # Crear embeddings
            embeddings = self.model.encode(chunks, show_progress_bar=False)
            
            # Crear índice FAISS
            dimension = embeddings.shape[1]
            self.index = faiss.IndexFlatL2(dimension)
            self.index.add(embeddings)
            
            self.chunks = chunks
            self.chunk_metadata = chunk_metadata
            
            print(f"✅ Índice RAG construido con {len(chunks)} chunks")
        except Exception as e:
            print(f"⚠️ Error construyendo índice: {e}")
    
    def query(self, question, top_k=3):
        """
        Busca información relevante en los documentos.
        
        Args:
            question: Pregunta o regla a buscar
            top_k: Número de resultados
        
        Returns:
            list: Chunks relevantes con metadata
        """
        if not self.index or not EMBEDDINGS_AVAILABLE or not self.model:
            return self._simple_search(question, top_k)
        
        try:
            # Generar embedding de la pregunta
            query_embedding = self.model.encode([question])
            
            # Buscar en índice
            distances, indices = self.index.search(query_embedding, top_k)
            
            results = []
            for i, idx in enumerate(indices[0]):
                if idx < len(self.chunks):  # Verificar índice válido
                    results.append({
                        "text": self.chunks[idx],
                        "file": self.chunk_metadata[idx]["file"],
                        "score": float(distances[0][i])
                    })
            
            return results
        except Exception as e:
            print(f"⚠️ Error en búsqueda RAG: {e}")
            return self._simple_search(question, top_k)
    
    def _simple_search(self, query, top_k=3):
        """Búsqueda simple por palabras clave si no hay embeddings."""
        
        if not self.documents:
            return []
        
        results = []
        query_lower = query.lower()
        
        for doc in self.documents:
            # Buscar coincidencias simples
            if query_lower in doc["text"].lower():
                # Extraer contexto alrededor
                text_lower = doc["text"].lower()
                idx = text_lower.find(query_lower)
                context_start = max(0, idx - 100)
                context_end = min(len(doc["text"]), idx + 200)
                
                results.append({
                    "text": doc["text"][context_start:context_end],
                    "file": doc["file"],
                    "score": 0.0
                })
        
        return results[:top_k]
    
    def validate_invoice(self, extracted_data):
        """
        Valida datos extraídos contra políticas en documentos.
        
        Returns:
            dict: Validaciones con citas
        """
        validations = []
        
        if not self.documents:
            print("ℹ️ No hay documentos para validación RAG")
            return validations
        
        # Validar fecha
        if extracted_data.get("encabezado", {}).get("fecha"):
            results = self.query("fecha válida facturas política")
            if results:
                validations.append({
                    "campo": "fecha",
                    "regla": results[0]["text"][:200],
                    "fuente": results[0]["file"],
                    "cumple": True  # Implementar lógica real según necesidad
                })
        
        # Validar NIT
        if extracted_data.get("encabezado", {}).get("nit"):
            results = self.query("formato NIT RUT válido")
            if results:
                validations.append({
                    "campo": "nit",
                    "regla": results[0]["text"][:200],
                    "fuente": results[0]["file"],
                    "cumple": True
                })
        
        # Validar IVA
        if extracted_data.get("totales", {}).get("iva"):
            results = self.query("IVA impuesto porcentaje permitido")
            if results:
                validations.append({
                    "campo": "iva",
                    "regla": results[0]["text"][:200],
                    "fuente": results[0]["file"],
                    "cumple": True
                })
        
        return validations


def create_rag_validator(docs_folder="docs"):
    """Factory para crear validador RAG."""
    return RAGValidator(docs_folder)