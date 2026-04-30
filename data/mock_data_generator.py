import csv
import random

# Zonas según el enunciado:
# Providencia (Z1): -33.445 a -33.420 / -70.640 a -70.600
# Las Condes (Z2): -33.420 a -33.390 / -70.600 a -70.550
# Maipú (Z3): -33.530 a -33.490 / -70.790 a -70.740
# Santiago Centro(Z4): -33.460 a -33.430 / -70.670 a -70.630
# Pudahuel (Z5): -33.470 a -33.430 / -70.810 a -70.760

ZONES = {
    "Z1": (-33.445, -33.420, -70.640, -70.600),
    "Z2": (-33.420, -33.390, -70.600, -70.550),
    "Z3": (-33.530, -33.490, -70.790, -70.740),
    "Z4": (-33.460, -33.430, -70.670, -70.630),
    "Z5": (-33.470, -33.430, -70.810, -70.760)
}

NUM_BUILDINGS_PER_ZONE = 10000

def generate_mock_data(filename="buildings_rm.csv"):
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["latitude", "longitude", "area_in_meters", "confidence"])
        
        for zone, (lat_min, lat_max, lon_min, lon_max) in ZONES.items():
            for _ in range(NUM_BUILDINGS_PER_ZONE):
                lat = random.uniform(lat_min, lat_max)
                lon = random.uniform(lon_min, lon_max)
                area = random.uniform(20.0, 5000.0) # Area in sq meters
                confidence = random.uniform(0.5, 1.0) # Confidence between 0.5 and 1.0
                
                writer.writerow([lat, lon, area, confidence])

if __name__ == "__main__":
    generate_mock_data()
    print("Mock data generated successfully.")
