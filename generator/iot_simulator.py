import asyncio
import json
import random
import logging
from datetime import datetime, timezone

from faker import Faker
import websockets
from websockets.exceptions import ConnectionClosedError, ConnectionClosedOK

WS_URL = "ws://localhost:8000/ws/telemetry"

faker = Faker("es_MX")

LAT_BASE = -19.0196 
LON_BASE = -65.2627   

RUIDO_GPS_STD = 0.00045

FLOTA = [f"CAM-{str(i).zfill(3)}" for i in range(1, 6)]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("smartfleet.simulador")

def generar_evento(vehiculo_id: str) -> dict:
    """
    Genera un evento de telemetría IoT sintético y realista para un vehículo.

    Modelado de datos:
    - GPS: ruido gaussiano centrado en Sucre, Bolivia (±50 m aprox.).
    - Velocidad: distribución uniforme en rango urbano (10–80 km/h para operación normal).
    - Temperatura: correlación inversa leve con velocidad (a menor vel. → más calor,
      simulando ralentí prolongado o tráfico). Clamped en [60, 95] en modo normal.
    - Combustible: distribución uniforme (no modela consumo acumulado para simplicidad).
    - Anomalía: 10% de probabilidad de generar un evento de fallo
      (velocidad < 10 + temperatura > 95) para ejercitar la regla de alerta.

    Args:
        vehiculo_id: Identificador del vehículo (ej: "CAM-001").

    Returns:
        dict: Payload JSON estructurado según el esquema EventoTelemetria.
    """
    es_anomalia = random.random() < 0.10

    if es_anomalia:
        velocidad = round(random.uniform(0.0, 9.9), 2)
        temperatura = round(random.uniform(96.0, 115.0), 2)
    else:
        velocidad = round(random.uniform(10.0, 80.0), 2)

        temp_base = 85.0 - (velocidad * 0.1)
        temperatura = round(random.gauss(temp_base, 5), 2) 
        temperatura = max(60.0, min(temperatura, 95.0))

    evento = {
        "vehiculo_id": vehiculo_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "coordenadas": {
            "latitud": round(LAT_BASE + random.gauss(0, RUIDO_GPS_STD), 6),
            "longitud": round(LON_BASE + random.gauss(0, RUIDO_GPS_STD), 6),
        },
        "sensores": {
            "velocidad_kmh": velocidad,
            "temperatura_motor_c": temperatura,
            "nivel_combustible_pct": round(random.uniform(10.0, 100.0), 2),
        },
    }
    return evento

async def simular_vehiculo(vehiculo_id: str) -> None:
    """
    Corrutina que simula indefinidamente un vehículo de la flota.

    Características de resiliencia:
    - Reconexión automática si el servidor cierra la conexión.
    - Backoff exponencial (máximo 30 s) ante fallos de red para no saturar el servidor.
    - Intervalo de envío aleatorio entre 1 y 3 segundos por vehículo (requisito del pipeline).

    Args:
        vehiculo_id: Identificador del vehículo a simular.
    """
    intento = 0

    while True:
        try:
            async with websockets.connect(WS_URL) as ws:
                logger.info(f"🚛  {vehiculo_id} — Conectado al pipeline WebSocket ({WS_URL})")
                intento = 0 

                while True:
                    evento = generar_evento(vehiculo_id)
                    payload = json.dumps(evento, ensure_ascii=False)
                    await ws.send(payload)

                    respuesta_raw = await ws.recv()
                    respuesta = json.loads(respuesta_raw)

                    if respuesta.get("status") == "ok":
                        if respuesta.get("alerta_mantenimiento"):
                            logger.warning(
                                f"🔴 ALERTA MANTENIMIENTO | {vehiculo_id} | "
                                f"ID registro={respuesta.get('id')} | "
                                f"vel={evento['sensores']['velocidad_kmh']} km/h | "
                                f"temp={evento['sensores']['temperatura_motor_c']} °C"
                            )
                        else:
                            logger.info(
                                f"✅ {vehiculo_id} | Registro ID={respuesta.get('id')} guardado. "
                                f"vel={evento['sensores']['velocidad_kmh']} km/h | "
                                f"temp={evento['sensores']['temperatura_motor_c']} °C"
                            )
                    else:
                        logger.error(
                            f"❌ {vehiculo_id} | Error del servidor: {respuesta.get('detalle', respuesta)}"
                        )

                    await asyncio.sleep(random.uniform(1.0, 3.0))

        except (ConnectionClosedError, ConnectionClosedOK) as exc:
            logger.warning(f"⚠️  {vehiculo_id} — Conexión cerrada por el servidor: {exc}. Reconectando...")

        except OSError as exc:
            intento += 1
            espera = min(2 ** intento, 30) 
            logger.error(
                f"❌ {vehiculo_id} — Error de red (intento {intento}): {exc}. "
                f"Reintentando en {espera} s..."
            )
            await asyncio.sleep(espera)

async def main() -> None:
    """
    Lanza todas las corrutinas de vehículos de forma completamente concurrente.
    asyncio.gather() permite que los 5 camiones envíen datos en paralelo
    sin bloquearse entre sí, usando un único hilo de ejecución.
    """
    logger.info("=" * 60)
    logger.info("  SmartFleet IoT Simulator — Iniciando...")
    logger.info(f"  Flota activa: {FLOTA}")
    logger.info(f"  Zona operación: Sucre, Bolivia ({LAT_BASE}, {LON_BASE})")
    logger.info(f"  Destino WebSocket: {WS_URL}")
    logger.info("=" * 60)

    tareas = [asyncio.create_task(simular_vehiculo(vid)) for vid in FLOTA]

    await asyncio.gather(*tareas)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Simulador detenido por el usuario.")
