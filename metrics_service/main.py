from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel
import sqlite3
import datetime
import os

app = FastAPI(title="Servicio de Metricas")

CARPETA_DB = "/app/db"
ARCHIVO_DB = f"{CARPETA_DB}/metrics.db"

# Aseguramos que la carpeta exista para que sqlite no se caiga
os.makedirs(CARPETA_DB, exist_ok=True)

def crear_tablas():
    # Inicializa la base de datos si no existe
    conexion = sqlite3.connect(ARCHIVO_DB)
    cursor = conexion.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            endpoint TEXT,
            hit_miss TEXT,
            latency_ms REAL,
            query_type TEXT,
            zone_id TEXT
        )
    ''')
    conexion.commit()
    conexion.close()

# Llamamos a la funcion apenas arranca
crear_tablas()

class EventoMetrica(BaseModel):
    # El body del request de metricas
    endpoint: str
    hit_miss: str
    latency_ms: float
    query_type: str = ""
    zone_id: str = ""

def guardar_en_sqlite(evento: EventoMetrica):
    # Esta funcion corre en segundo plano para no demorar la request
    conexion = sqlite3.connect(ARCHIVO_DB)
    cursor = conexion.cursor()
    
    fecha_hora = datetime.datetime.utcnow().isoformat()
    
    cursor.execute('''
        INSERT INTO metrics (timestamp, endpoint, hit_miss, latency_ms, query_type, zone_id)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (fecha_hora, evento.endpoint, evento.hit_miss, evento.latency_ms, evento.query_type, evento.zone_id))
    
    conexion.commit()
    conexion.close()

@app.post("/events")
async def registrar_evento(evento: EventoMetrica, background_tasks: BackgroundTasks):
    # La mandamos al background
    background_tasks.add_task(guardar_en_sqlite, evento)
    return {"mensaje": "metrica registrada"}

@app.get("/stats")
async def obtener_estadisticas():
    # Un endpoint extra para ver como vamos
    conexion = sqlite3.connect(ARCHIVO_DB)
    cursor = conexion.cursor()
    
    # Contamos cuantos hits y misses hay
    cursor.execute("SELECT hit_miss, count(*) FROM metrics GROUP BY hit_miss")
    conteos = {fila[0]: fila[1] for fila in cursor.fetchall()}
    
    hits = conteos.get("hit", 0)
    misses = conteos.get("miss", 0)
    total = hits + misses
    hit_rate = hits / total if total > 0 else 0
    
    # Promedio de latencia
    cursor.execute("SELECT AVG(latency_ms) FROM metrics")
    promedio_latencia = cursor.fetchone()[0] or 0
    
    conexion.close()
    
    return {
        "peticiones_totales": total,
        "hits": hits,
        "misses": misses,
        "hit_rate": hit_rate,
        "latencia_promedio": promedio_latencia
    }
