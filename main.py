# main.py
# Punto de entrada del servidor FastAPI para SmartFleet Telemetry Pipeline.

# IMPORTANTE: basicConfig ANTES de cualquier import del proyecto
# para que los loggers de config.py, models.py, etc. ya tengan handler configurado.
import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("smartfleet.main")

import json
from contextlib import asynccontextmanager

import pg8000.native
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from pydantic import ValidationError
from sqlalchemy.orm import Session

from database.config import Base, engine, get_db, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
from database.models import Telemetria
from pipeline.processor import procesar_evento
from schemas.telemetry import EventoTelemetria


# ---------------------------------------------------------------------------
# Ciclo de vida de la aplicación
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Iniciando SmartFleet Telemetry Pipeline...")
    logger.info(
        f"📡 Intentando conectar a PostgreSQL → "
        f"host={DB_HOST} port={DB_PORT} db={DB_NAME} user={DB_USER}"
    )

    # Test de conexión directo con pg8000 ANTES de create_all.
    # pg8000 es 100% Python: no tiene DLLs, no tiene bugs de encoding Windows.
    try:
        conn_test = pg8000.native.Connection(
            user=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=int(DB_PORT),
            database=DB_NAME,
            timeout=10,
        )
        conn_test.close()
        logger.info("✅ Test de conexión pg8000 exitoso.")
    except Exception as e:
        logger.error(f"❌ pg8000 no puede conectar: {type(e).__name__}: {e}")
        raise

    # DDL: CREATE TABLE IF NOT EXISTS para cada modelo en Base.metadata
    Base.metadata.create_all(bind=engine)
    logger.info("✅ Esquema de PostgreSQL verificado/creado correctamente.")
    yield
    logger.info("🛑 SmartFleet Telemetry Pipeline detenido.")


# ---------------------------------------------------------------------------
# Instancia de la aplicación FastAPI
# ---------------------------------------------------------------------------

app = FastAPI(
    title="SmartFleet Telemetry Pipeline",
    description=(
        "Pipeline analítico en tiempo real para procesar telemetría IoT "
        "de una flota de distribución. Ingesta vía WebSocket, Feature Engineering "
        "con Pandas y persistencia en PostgreSQL."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Endpoint HTTP: Health Check
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Monitoreo"])
async def health_check():
    """Verificación rápida del estado del servicio (útil para Docker healthchecks)."""
    return {"status": "ok", "servicio": "SmartFleet Telemetry Pipeline", "version": "1.0.0"}


# ---------------------------------------------------------------------------
# Endpoint WebSocket: Ingesta de telemetría IoT en tiempo real
# ---------------------------------------------------------------------------

@app.websocket("/ws/telemetry")
async def websocket_telemetry(
    websocket: WebSocket,
    db: Session = Depends(get_db),
):
    """
    Canal WebSocket para recibir eventos de telemetría IoT.

    Flujo de procesamiento por cada mensaje recibido:
        1. Recibir texto crudo (JSON string).
        2. Parsear JSON → dict.
        3. Validar con Pydantic (EventoTelemetria) → error semántico temprano.
        4. Procesar con Pandas → feature engineering (alerta_mantenimiento).
        5. Persistir registro enriquecido en PostgreSQL vía SQLAlchemy.
        6. Enviar confirmación JSON al cliente con ID asignado y estado de alerta.

    Los errores se responden al cliente sin cerrar la conexión,
    permitiendo que el simulador continúe enviando datos.
    """
    await websocket.accept()
    cliente = websocket.client.host if websocket.client else "desconocido"
    logger.info(f"🔌 Cliente WebSocket conectado: {cliente}")

    try:
        while True:
            # --- 1. Recibir mensaje crudo ---
            datos_crudos = await websocket.receive_text()

            try:
                # --- 2. Parsear JSON ---
                payload = json.loads(datos_crudos)

                # --- 3. Validar con Pydantic ---
                evento = EventoTelemetria(**payload)

                # --- 4. Feature Engineering con Pandas ---
                registro_procesado = procesar_evento(evento)

                # --- 5. Persistir en PostgreSQL (operación síncrona) ---
                # psycopg2 es extremadamente rápido para inserciones unitarias,
                # por lo que el bloqueo del event loop es imperceptible (<1 ms típico).
                nuevo_registro = Telemetria(**registro_procesado)
                db.add(nuevo_registro)
                db.commit()
                db.refresh(nuevo_registro)  # Obtener el ID autoasignado por Postgres

                alerta = nuevo_registro.alerta_mantenimiento
                logger.info(
                    f"✅ Evento persistido | ID={nuevo_registro.id} | "
                    f"Vehículo={nuevo_registro.vehiculo_id} | "
                    f"Alerta={'🔴 SÍ' if alerta else '🟢 NO'}"
                )

                # --- 6. Confirmación al cliente ---
                await websocket.send_json({
                    "status": "ok",
                    "id": nuevo_registro.id,
                    "vehiculo_id": nuevo_registro.vehiculo_id,
                    "timestamp": nuevo_registro.timestamp.isoformat(),
                    "alerta_mantenimiento": alerta,
                })

            except json.JSONDecodeError as exc:
                logger.warning(f"⚠️ JSON malformado recibido de {cliente}: {exc}")
                await websocket.send_json({
                    "status": "error",
                    "tipo": "json_invalido",
                    "detalle": str(exc),
                })

            except ValidationError as exc:
                logger.warning(f"⚠️ Validación Pydantic fallida (cliente: {cliente}): {exc.errors()}")
                await websocket.send_json({
                    "status": "error",
                    "tipo": "validacion_fallida",
                    "errores": exc.errors(),
                })

            except Exception as exc:
                logger.error(f"❌ Error interno procesando evento de {cliente}: {exc}", exc_info=True)
                db.rollback()
                await websocket.send_json({
                    "status": "error",
                    "tipo": "error_interno",
                    "detalle": str(exc),
                })

    except WebSocketDisconnect:
        logger.info(f"🔌 Cliente WebSocket desconectado: {cliente}")
