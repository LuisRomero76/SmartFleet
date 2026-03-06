# schemas/telemetry.py
# Modelos Pydantic para validar el payload JSON enviado por los dispositivos IoT.
# La estructura es anidada: EventoTelemetria contiene Coordenadas y Sensores.
# Pydantic valida tipos, rangos y formatos antes de que el dato toque la BD.

from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class Coordenadas(BaseModel):
    """
    Posición GPS del vehículo en el sistema de referencia WGS84.
    Rangos válidos según el estándar geográfico internacional.
    """

    latitud: float = Field(
        ...,
        ge=-90.0,
        le=90.0,
        description="Latitud en grados decimales (WGS84).",
    )
    longitud: float = Field(
        ...,
        ge=-180.0,
        le=180.0,
        description="Longitud en grados decimales (WGS84).",
    )


class Sensores(BaseModel):
    """
    Métricas del motor y consumo reportadas por los sensores del vehículo.
    Los rangos reflejan límites físicos reales de camiones de distribución.
    """

    velocidad_kmh: float = Field(
        ...,
        ge=0.0,
        le=300.0,
        description="Velocidad instantánea en km/h.",
    )
    temperatura_motor_c: float = Field(
        ...,
        ge=-40.0,
        le=200.0,
        description="Temperatura del motor en grados Celsius.",
    )
    nivel_combustible_pct: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Nivel de combustible como porcentaje del depósito total.",
    )


class EventoTelemetria(BaseModel):
    """
    Evento completo de telemetría IoT enviado por un vehículo de la flota.

    Estructura anidada que combina:
    - Identidad del vehículo y timestamp del evento.
    - Posición GPS (Coordenadas).
    - Métricas de motor y combustible (Sensores).

    Ejemplo de payload JSON válido:
    {
        "vehiculo_id": "CAM-001",
        "timestamp": "2026-03-06T14:30:00Z",
        "coordenadas": {"latitud": -19.0196, "longitud": -65.2627},
        "sensores": {"velocidad_kmh": 45.5, "temperatura_motor_c": 82.3, "nivel_combustible_pct": 67.8}
    }
    """

    vehiculo_id: str = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Identificador único del vehículo (ej: 'CAM-001').",
    )
    timestamp: datetime = Field(
        ...,
        description="Timestamp ISO 8601 del momento en que el sensor capturó el evento.",
    )
    coordenadas: Coordenadas
    sensores: Sensores

    @field_validator("vehiculo_id")
    @classmethod
    def vehiculo_id_formato_valido(cls, v: str) -> str:
        """
        Sanitización de entrada: el ID solo puede contener caracteres
        alfanuméricos, guiones (-) y guiones bajos (_).
        Se normaliza a mayúsculas para consistencia en la BD.
        Previene inyección de caracteres especiales en el identificador.
        """
        caracteres_validos = v.replace("-", "").replace("_", "")
        if not caracteres_validos.isalnum():
            raise ValueError(
                "vehiculo_id solo puede contener letras, números, "
                "guiones (-) y guiones bajos (_)."
            )
        return v.upper()
