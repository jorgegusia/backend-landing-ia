import os
import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import OpenAI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# --- CONFIGURACIÓN DE SEGURIDAD (CORS) ---
# Esto permite que Lovable (el frontend) hable con este Backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permite conexiones desde cualquier lugar (Lovable)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- MODELO DE DATOS ---
# CAMBIO IMPORTANTE: Ya no pedimos 'api_key' al usuario.
# Solo pedimos la URL, porque la clave ya la tiene el servidor.
class SolicitudLanding(BaseModel):
    url_producto: str

# --- LÓGICA DE SCRAPING (Conservada de tu código anterior) ---
def analizar_web(url):
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        respuesta = requests.get(url, headers=headers, timeout=10)
        if respuesta.status_code == 200:
            soup = BeautifulSoup(respuesta.text, 'html.parser')
            titulo = soup.title.string.strip() if soup.title else "Producto"
            return f"Producto detectado: {titulo}"
    except Exception as e:
        print(f"Error analizando web: {e}")
        pass
    return "Web genérica (No se pudo analizar el título)"

# --- ENDPOINT PRINCIPAL ---
@app.post("/generar-landing")
def generar_landing_endpoint(datos: SolicitudLanding):
    
    # 1. SEGURIDAD: Obtenemos la API Key de las variables de entorno de Render
    api_key = os.environ.get("OPENAI_API_KEY")
    
    if not api_key:
        print("CRITICAL ERROR: No se encontró OPENAI_API_KEY en las variables de entorno.")
        raise HTTPException(status_code=500, detail="Error de servidor: Falta configuración de API Key.")

    try:
        # 2. Inicializamos OpenAI con la clave segura del servidor
        client = OpenAI(api_key=api_key)
        
        # 3. Ejecutamos tu analizador web original
        info_web = analizar_web(datos.url_producto)
        
        # 4. PROMPT V5 (TU PROMPT ORIGINAL RESTAURADO)
        # Es vital mantener esto para que genere código Shopify Liquid válido
        prompt = f"""
        Actúa como Experto Shopify. Genera una SECCIÓN LIQUID (.liquid) editable.
        
        INPUT:
        URL: {datos.url_producto}
        Info Extraída: {info_web}
        
        REGLAS CRÍTICAS:
        1. SCHEMA: Crea settings para 'heading', 'hero_image' (type: image_picker), 'cta_text'.
        2. IMAGENES: El 'image_picker' NO puede tener atributo 'default'. Déjalo vacío.
        3. LÓGICA: 
           - Si section.settings.hero_image está vacío, usa product.featured_image.
           - Usa {{% form 'product', product %}} para el botón de compra real de Shopify.
        4. DISEÑO: Usa Tailwind CSS (vía CDN) o estilos inline modernos para que se vea profesional.
        5. SALIDA: Solo código Liquid limpio (sin markdown ```liquid).
        """

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}]
        )
        
        # Limpieza del código
        codigo_final = response.choices[0].message.content.replace('```liquid', '').replace('```', '')
        
        return {"codigo_liquid": codigo_final, "status": "exito"}

    except Exception as e:
        print(f"Error en generación: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error del servidor: {str(e)}")

# Endpoint de salud para que Render sepa que estamos vivos
@app.get("/")
def read_root():
    return {"status": "Backend Shopify Generator Activo 🚀"}
