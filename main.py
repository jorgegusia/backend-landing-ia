from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
import requests
from bs4 import BeautifulSoup
from openai import OpenAI

# Inicializamos la App Web
app = FastAPI()

# Modelo de datos (Lo que Lovable nos enviará)
class SolicitudLanding(BaseModel):
    api_key: str
    url_producto: str

# --- LÓGICA DEL MOTOR (Tu código optimizado) ---
def analizar_web(url):
    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        respuesta = requests.get(url, headers=headers, timeout=10)
        if respuesta.status_code == 200:
            soup = BeautifulSoup(respuesta.text, 'html.parser')
            titulo = soup.title.string.strip() if soup.title else "Producto"
            return f"Producto: {titulo}"
    except:
        pass
    return "Web genérica"

@app.post("/generar-landing")
def generar_landing_endpoint(datos: SolicitudLanding):
    """
    Este es el punto de entrada. Lovable enviará los datos aquí.
    """
    try:
        client = OpenAI(api_key=datos.api_key)
        info_web = analizar_web(datos.url_producto)
        
        # PROMPT V5 (Optimizado para evitar errores de Schema y usar Defaults)
        prompt = f"""
        Actúa como Experto Shopify. Genera una SECCIÓN LIQUID (.liquid) editable.
        
        INPUT:
        URL: {datos.url_producto}
        Info: {info_web}
        
        REGLAS CRÍTICAS:
        1. SCHEMA: Crea settings para 'heading', 'hero_image' (image_picker), 'cta_text'.
        2. IMAGENES: El 'image_picker' NO puede tener atributo 'default'. Déjalo vacío.
        3. LOGICA: 
           - Si section.settings.hero_image está vacío, usa product.featured_image.
           - Usa {{% form 'product', product %}} para el botón de compra.
        4. SALIDA: Solo código Liquid limpio.
        """

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}]
        )
        
        codigo_final = response.choices[0].message.content.replace('```liquid', '').replace('```', '')
        
        return {"codigo_liquid": codigo_final, "status": "exito"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Para probar en local si quieres
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)