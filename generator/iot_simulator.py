import json
import time
import random
from datetime import datetime
from faker import Faker

fake = Faker()

# Lista de nuestros camiones de distribución
FLOTA = ["Unidad-01", "Unidad-02", "Unidad-03", "Unidad-04", "Unidad-05"]

# Límites geográficos aproximados de la zona urbana de Sucre, Bolivia
LAT_MIN, LAT_MAX = -19.0600, -19.0100
LON_MIN, LON_MAX = -65.2800, -65.2400

def generar_evento_telemetria(vehiculo_id):
    """
    Genera un registro simulado de los sensores de un camión.
    """
    # Simulamos variables con cierta lógica
    velocidad = random.randint(0, 80) # Velocidad en km/h
    
    # Si va muy rápido o muy lento (en tráfico), la temperatura del motor varía
    temperatura_base = 85
    variacion_temp = random.uniform(-5, 15) if velocidad > 60 else random.uniform(-2, 5)
    temperatura_motor = round(temperatura_base + variacion_temp, 1)

    evento = {
        "vehiculo_id": vehiculo_id,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "coordenadas": {
            "latitud": round(random.uniform(LAT_MIN, LAT_MAX), 6),
            "longitud": round(random.uniform(LON_MIN, LON_MAX), 6)
        },
        "sensores": {
            "velocidad_kmh": velocidad,
            "temperatura_motor_c": temperatura_motor,
            "nivel_combustible_pct": round(random.uniform(10, 100), 1)
        }
    }
    return evento

def iniciar_simulacion():
    print("Iniciando simulación de flota IoT... Presiona Ctrl+C para detener.")
    try:
        while True:
            # Elegimos un camión al azar de la flota
            camion = random.choice(FLOTA)
            
            # Generamos su telemetría actual
            datos = generar_evento_telemetria(camion)
            
            # Por ahora lo imprimimos en la consola en formato JSON
            print(json.dumps(datos, indent=2))
            
            # Pausamos entre 1 y 3 segundos para simular el delay de la red celular
            time.sleep(random.uniform(1, 3))
            
    except KeyboardInterrupt:
        print("\nSimulación detenida manualmente.")

if __name__ == "__main__":
    iniciar_simulacion()