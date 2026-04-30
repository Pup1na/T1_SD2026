from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import redis
import os
import httpx
import time
import json
import asyncio

app = FastAPI(title="Caché Proxy")

# Variables de entorno o por defecto si no existen
HOST_REDIS = os.getenv("REDIS_HOST", "localhost")
PUERTO_REDIS = int(os.getenv("REDIS_PORT", 6379))
URL_GENERADOR = os.getenv("RESPONSE_GENERATOR_URL", "http://localhost:8001")
URL_METRICAS = os.getenv("METRICS_SERVICE_URL", "http://localhost:8002")

# Conexion a la cache (db=0 por defecto)
mi_cache = redis.Redis(host=HOST_REDIS, port=PUERTO_REDIS, db=0, decode_responses=True)

async def guardar_metrica(endpoint, estado_cache, latencia, tipo_q, zona):
    # Funcion para mandar el evento a SQLite de forma asincrona
    try:
        async with httpx.AsyncClient() as cliente:
            datos = {
                "endpoint": endpoint,
                "hit_miss": estado_cache,
                "latency_ms": latencia,
                "query_type": tipo_q,
                "zone_id": zona
            }
            # Mandamos el post
            await cliente.post(f"{URL_METRICAS}/events", json=datos)
    except Exception as e:
        print("Fallo al guardar la metrica:", e)

async def pedir_al_generador(ruta, parametros):
    # Si no esta en cache, le pedimos al backend pesado
    async with httpx.AsyncClient() as cliente:
        res = await cliente.get(f"{URL_GENERADOR}{ruta}", params=parametros)
        return res.json()

def sacar_zona(params):
    # Ayuda para sacar la zona de los parametros
    if 'zone_id' in params: 
        return params['zone_id']
    if 'zone_a' in params and 'zone_b' in params: 
        return params['zone_a'] + "_" + params['zone_b']
    return "desconocida"

@app.middleware("http")
async def interceptor_cache(request: Request, call_next):
    # Ignorar las rutas de documentacion de fastapi
    if request.url.path in ["/docs", "/openapi.json"]:
        return await call_next(request)
        
    inicio = time.time()
    
    params_dict = dict(request.query_params)
    ruta = request.url.path
    
    # Ordenamos los parametros para que la llave siempre quede igual
    params_ordenados = "&".join([f"{llave}={valor}" for llave, valor in sorted(params_dict.items())])
    llave_cache = f"{ruta}?{params_ordenados}"
    
    tipo_consulta = ruta.replace("/", "")
    zona = sacar_zona(params_dict)
    
    # Revisamos redis
    valor_guardado = mi_cache.get(llave_cache)
    
    if valor_guardado:
        # Tuvimos suerte, es un hit
        resultado = "hit"
        respuesta_final = json.loads(valor_guardado)
    else:
        # No estaba, es un miss
        resultado = "miss"
        respuesta_final = await pedir_al_generador(ruta, params_dict)
        
        # Guardamos en redis por 60 segundos (el TTL que pidio el profe)
        mi_cache.setex(llave_cache, 60, json.dumps(respuesta_final))
        
    tiempo_total_ms = (time.time() - inicio) * 1000.0
    
    # Mandar estadistica sin bloquear la respuesta
    asyncio.create_task(guardar_metrica(ruta, resultado, tiempo_total_ms, tipo_consulta, zona))
    
    return JSONResponse(content=respuesta_final)
