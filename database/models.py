# database/models.py
# Modelo ORM que representa la tabla de telemetría en PostgreSQL.
# Cada instancia de Telemetria equivale a un evento IoT persistido.

from datetime import datetime
from sqlalchemy import Integer, String, Float, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column

# Importar Base desde config para que create_all() descubra este modelo
from database.config import Base


class Telemetria(Base):
    """
    Tabla 'telemetria_flota'.

    Almacena cada evento de telemetría recibido por el WebSocket.
    El campo 'alerta_mantenimiento' es un feature derivado calculado
    en el pipeline de procesamiento (pipeline/processor.py) y no llega
    directamente del dispositivo IoT.
    """

    __tablename__ = "telemetria_flota"

    # Clave primaria autoincremental
    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True, autoincrement=True
    )

    # Identificador único del vehículo (ej: "CAM-001")
    vehiculo_id: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )

    # Timestamp del evento generado por el dispositivo IoT (UTC)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # --- Posición GPS ---
    latitud: Mapped[float] = mapped_column(Float, nullable=False)
    longitud: Mapped[float] = mapped_column(Float, nullable=False)

    # --- Métricas del motor y consumo ---
    velocidad_kmh: Mapped[float] = mapped_column(Float, nullable=False)
    temperatura_motor_c: Mapped[float] = mapped_column(Float, nullable=False)
    nivel_combustible_pct: Mapped[float] = mapped_column(Float, nullable=False)

    # Feature derivado por el pipeline: True si velocidad baja + motor caliente
    alerta_mantenimiento: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    def __repr__(self) -> str:
        return (
            f"<Telemetria(id={self.id}, vehiculo='{self.vehiculo_id}', "
            f"ts={self.timestamp}, alerta={self.alerta_mantenimiento})>"
        )
