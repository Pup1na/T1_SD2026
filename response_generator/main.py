from fastapi import FastAPI
import pandas as pd
import numpy as np

app = FastAPI(title="Generador de Respuestas Backend")

# Ruta del dataset montado en docker
RUTA_DATOS = "/data/buildings_rm.csv"

# Aca vamos a guardar los dataframes separados por zona para que sea mas rapido
datos_por_zona = {}

# Las bounding boxes que dio el profe en el PDF
ZONAS_SANTIAGO = {
    "Z1": (-33.445, -33.420, -70.640, -70.600), # Providencia
    "Z2": (-33.420, -33.390, -70.600, -70.550), # Las Condes
    "Z3": (-33.530, -33.490, -70.790, -70.740), # Maipu
    "Z4": (-33.460, -33.430, -70.670, -70.630), # Santiago Centro
    "Z5": (-33.470, -33.430, -70.810, -70.760)  # Pudahuel
}

def calcular_area_km2(lat_min, lat_max, lon_min, lon_max):
    # Calculo simple: 1 grado latitud son como 111 km, y 1 grado longitud aca en Chile son como 93 km
    alto = (lat_max - lat_min) * 111.0
    ancho = (lon_max - lon_min) * 93.0
    return abs(alto * ancho)

# Calculamos las areas de antemano para no hacerlo en cada peticion
areas_km2 = {zona: calcular_area_km2(*bbox) for zona, bbox in ZONAS_SANTIAGO.items()}

@app.on_event("startup")
def cargar_dataset():
    global datos_por_zona
    print("Cargando el dataset en memoria...")
    try:
        # Leemos el csv
        dataframe_completo = pd.read_csv(RUTA_DATOS)
        
        # Filtramos por zona y lo guardamos en el diccionario
        for zona_id, (lat_min, lat_max, lon_min, lon_max) in ZONAS_SANTIAGO.items():
            filtro = (dataframe_completo['latitude'] >= lat_min) & (dataframe_completo['latitude'] <= lat_max) & \
                     (dataframe_completo['longitude'] >= lon_min) & (dataframe_completo['longitude'] <= lon_max)
            datos_por_zona[zona_id] = dataframe_completo[filtro]
            
        print("¡Dataset cargado y dividido por zonas con exito!")
    except Exception as e:
        print("Uy, hubo un error cargando el CSV:", e)
        # Por si falla, dejamos dataframes vacios para que no se caiga el server
        for zona in ZONAS_SANTIAGO.keys():
            datos_por_zona[zona] = pd.DataFrame(columns=["latitude", "longitude", "area_in_meters", "confidence"])

@app.get("/q1")
def q1_conteo(zone_id: str, confidence_min: float = 0.0):
    # Q1: Conteo basico
    df_zona = datos_por_zona.get(zone_id)
    if df_zona is None or df_zona.empty: 
        return {"count": 0}
        
    df_filtrado = df_zona[df_zona['confidence'] >= confidence_min]
    return {"count": int(len(df_filtrado))}

@app.get("/q2")
def q2_area(zone_id: str, confidence_min: float = 0.0):
    # Q2: Promedio y total del area
    df_zona = datos_por_zona.get(zone_id)
    if df_zona is None or df_zona.empty: 
        return {"avg_area": 0, "total_area": 0, "n": 0}
        
    df_filtrado = df_zona[df_zona['confidence'] >= confidence_min]
    if df_filtrado.empty: 
        return {"avg_area": 0, "total_area": 0, "n": 0}
    
    suma_total = df_filtrado['area_in_meters'].sum()
    cantidad = len(df_filtrado)
    promedio = suma_total / cantidad
    
    return {"avg_area": float(promedio), "total_area": float(suma_total), "n": int(cantidad)}

@app.get("/q3")
def q3_densidad(zone_id: str, confidence_min: float = 0.0):
    # Q3: Densidad = cantidad / area de la zona
    resultado_q1 = q1_conteo(zone_id, confidence_min)
    cantidad = resultado_q1["count"]
    
    area_zona = areas_km2.get(zone_id, 1.0) # 1.0 por si acaso falla algo
    densidad = cantidad / area_zona
    
    return {"density": float(densidad)}

@app.get("/q4")
def q4_comparar(zone_a: str, zone_b: str, confidence_min: float = 0.0):
    # Q4: Cual tiene mas densidad
    dens_a = q3_densidad(zone_a, confidence_min)["density"]
    dens_b = q3_densidad(zone_b, confidence_min)["density"]
    
    if dens_a > dens_b:
        ganador = zone_a
    else:
        ganador = zone_b
        
    return {"zone_a": dens_a, "zone_b": dens_b, "winner": ganador}

@app.get("/q5")
def q5_distribucion(zone_id: str, bins: int = 5):
    # Q5: Histograma de confianza
    df_zona = datos_por_zona.get(zone_id)
    if df_zona is None or df_zona.empty: 
        return {"distribution": []}
    
    # Sacamos los valores a una lista de numpy
    valores_confianza = df_zona['confidence'].values
    conteos, limites = np.histogram(valores_confianza, bins=bins, range=(0.0, 1.0))
    
    distribucion_final = []
    for i in range(bins):
        distribucion_final.append({
            "bucket": i,
            "min": float(limites[i]),
            "max": float(limites[i+1]),
            "count": int(conteos[i])
        })
        
    return {"distribution": distribucion_final}
