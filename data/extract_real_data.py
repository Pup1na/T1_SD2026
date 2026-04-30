import gzip
import csv
import sys

GZ_PATH = "/home/nikaro/Documentos/967_buildings.csv.gz"
OUT_PATH = "/home/nikaro/Documentos/anty/tarea1_sistemas_distribuidos/data/buildings_rm.csv"

ZONES = {
    "Z1": (-33.445, -33.420, -70.640, -70.600),
    "Z2": (-33.420, -33.390, -70.600, -70.550),
    "Z3": (-33.530, -33.490, -70.790, -70.740),
    "Z4": (-33.460, -33.430, -70.670, -70.630),
    "Z5": (-33.470, -33.430, -70.810, -70.760)
}

LIMIT_PER_ZONE = 10000
zone_counts = {z: 0 for z in ZONES.keys()}

def get_zone(lat, lon):
    for z, (lat_min, lat_max, lon_min, lon_max) in ZONES.items():
        if lat_min <= lat <= lat_max and lon_min <= lon <= lon_max:
            return z
    return None

def main():
    print(f"Abriendo {GZ_PATH}...")
    total_written = 0
    
    with gzip.open(GZ_PATH, 'rt') as f_in, open(OUT_PATH, 'w', newline='') as f_out:
        reader = csv.reader(f_in)
        writer = csv.writer(f_out)
        
        header = next(reader)
        writer.writerow(["latitude", "longitude", "area_in_meters", "confidence"])
        
        # indices de columnas reales
        try:
            lat_idx = header.index("latitude")
            lon_idx = header.index("longitude")
            area_idx = header.index("area_in_meters")
            conf_idx = header.index("confidence")
        except ValueError:
            print("El CSV no tiene las columnas esperadas.")
            return

        for i, row in enumerate(reader):
            if i % 1000000 == 0 and i > 0:
                print(f"Procesadas {i} filas... (Escritas {total_written} válidas)")
                
            if all(c >= LIMIT_PER_ZONE for c in zone_counts.values()):
                print("Se alcanzó el límite para todas las zonas.")
                break
                
            try:
                lat = float(row[lat_idx])
                lon = float(row[lon_idx])
                
                z = get_zone(lat, lon)
                if z and zone_counts[z] < LIMIT_PER_ZONE:
                    area = row[area_idx]
                    conf = row[conf_idx]
                    writer.writerow([lat, lon, area, conf])
                    zone_counts[z] += 1
                    total_written += 1
            except (ValueError, IndexError):
                continue
                
    print(f"Extracción finalizada. Total registros guardados: {total_written}")
    for z, c in zone_counts.items():
        print(f"  {z}: {c} registros")

if __name__ == "__main__":
    main()
