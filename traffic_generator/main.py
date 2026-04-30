import os
import time
import random
import requests
import numpy as np

URL_CACHE = os.getenv("CACHE_SERVICE_URL", "http://localhost:8000")
DISTRIBUCION = os.getenv("DISTRIBUTION", "zipf") # puede ser 'uniform' o 'zipf'
REQUESTS_POR_SEGUNDO = int(os.getenv("REQUESTS_PER_SECOND", "10"))
TOTAL_PETICIONES = int(os.getenv("TOTAL_REQUESTS", "500"))

# Nuestras 5 zonas del enunciado
ZONAS = ["Z1", "Z2", "Z3", "Z4", "Z5"]
RUTAS = ["/q1", "/q2", "/q3", "/q4", "/q5"]

def elegir_zona_uniforme():
    # Completamente al azar
    return random.choice(ZONAS)

def elegir_zona_zipf(a=1.5):
    # Usamos la ley de potencia (Zipf) con la libreria de numpy
    # Esto hara que ciertas zonas se repitan mucho mas que otras (simula la vida real)
    indice_random = np.random.zipf(a)
    
    # Ajustamos al arreglo de zonas porque zipf puede tirar un numero muy grande
    indice_final = (indice_random - 1) % len(ZONAS)
    return ZONAS[indice_final]

def armar_parametros(ruta, funcion_zona):
    parametros = {}
    
    if ruta == "/q4":
        # Q4 necesita dos zonas distintas para compararlas
        parametros["zone_a"] = funcion_zona()
        parametros["zone_b"] = funcion_zona()
        
        # Evitamos que pregunte por la misma zona
        while parametros["zone_a"] == parametros["zone_b"]:
            parametros["zone_b"] = funcion_zona()
    else:
        # El resto de queries solo necesita una zona
        parametros["zone_id"] = funcion_zona()
        
    # Le metemos un nivel de confianza minimo a veces para variar, pero acotado para que la llave haga match en Redis
    opciones_confianza = [0.0, 0.5, 0.8]
    parametros["confidence_min"] = random.choice(opciones_confianza)
    
    return parametros

def arrancar_generador():
    print(f"Iniciando el bot generador de trafico. Usando distribucion: {DISTRIBUCION}")
    
    # Esperamos un rato para darle tiempo a los otros servicios (sobre todo al CSV que es pesado)
    print("Esperando 5 segunditos a que los servers arranquen...")
    time.sleep(5) 
    
    # Seleccionamos que funcion usar segun la variable de entorno
    if DISTRIBUCION == 'uniform':
        funcion_zona = elegir_zona_uniforme
    else:
        funcion_zona = elegir_zona_zipf
    
    # Ciclo principal de peticiones
    for i in range(TOTAL_PETICIONES):
        ruta = random.choice(RUTAS)
        params = armar_parametros(ruta, funcion_zona)
        
        try:
            url_completa = f"{URL_CACHE}{ruta}"
            respuesta = requests.get(url_completa, params=params)
            print(f"[{i+1}/{TOTAL_PETICIONES}] GET {url_completa} {params} -> Codigo HTTP: {respuesta.status_code}")
        except Exception as error:
            print(f"Fallo enviando request: {error}")
            
        # Controlamos la tasa de peticiones
        time.sleep(1.0 / REQUESTS_POR_SEGUNDO)
        
if __name__ == "__main__":
    arrancar_generador()
