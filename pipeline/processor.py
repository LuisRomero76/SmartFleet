# pipeline/processor.py
# Motor de procesamiento analítico del pipeline de telemetría.
#
# Responsabilidades de Data Engineering:
#   1. Aplanar la estructura JSON anidada a un registro tabular.
#   2. Cargar el registro en un DataFrame de Pandas para procesamiento vectorizado.
#   3. Aplicar reglas de negocio (Feature Engineering) para enriquecer el dato.
#   4. Retornar un dict listo para ser persistido por el ORM de SQLAlchemy.

import pandas as pd
from schemas.telemetry import EventoTelemetria


def procesar_evento(evento: EventoTelemetria) -> dict:
    """
    Procesa un evento de telemetría IoT y aplica feature engineering.

    Flujo de transformación:
        EventoTelemetria (Pydantic) → dict plano → DataFrame Pandas
        → Feature Engineering → dict para ORM

    Regla de negocio principal:
        Si velocidad_kmh < 10  Y  temperatura_motor_c > 95
        => alerta_mantenimiento = True

        Interpretación: un vehículo prácticamente detenido con el motor
        sobrecalentado indica una posible avería o parada de emergencia.

    Args:
        evento: Instancia validada de EventoTelemetria.

    Returns:
        dict: Registro aplanado y enriquecido con el feature 'alerta_mantenimiento',
              compatible con el constructor del modelo ORM Telemetria.
    """
    # --- Paso 1: Aplanar JSON anidado en un registro tabular plano ---
    # Se extraen los subcampos de 'coordenadas' y 'sensores' al nivel raíz.
    registro_plano = {
        "vehiculo_id": evento.vehiculo_id,
        "timestamp": evento.timestamp,
        # Campos de Coordenadas
        "latitud": evento.coordenadas.latitud,
        "longitud": evento.coordenadas.longitud,
        # Campos de Sensores
        "velocidad_kmh": evento.sensores.velocidad_kmh,
        "temperatura_motor_c": evento.sensores.temperatura_motor_c,
        "nivel_combustible_pct": evento.sensores.nivel_combustible_pct,
    }

    # --- Paso 2: Cargar en DataFrame de Pandas ---
    # Trabajar con DataFrame (aunque sea 1 fila) permite escalar fácilmente
    # a procesamiento en micro-lotes (micro-batching) sin cambiar la lógica.
    df = pd.DataFrame([registro_plano])

    # --- Paso 3: Feature Engineering — Detección de anomalía de mantenimiento ---
    # Operación vectorizada: más eficiente que un if/else en Python puro,
    # especialmente al procesar lotes de eventos.
    condicion_alerta = (
        (df["velocidad_kmh"] < 10.0)
        & (df["temperatura_motor_c"] > 95.0)
    )
    df["alerta_mantenimiento"] = condicion_alerta

    # --- Paso 4: Extraer el único registro como diccionario ---
    resultado = df.iloc[0].to_dict()

    # Convertir bool de numpy (numpy.bool_) a bool nativo de Python.
    # SQLAlchemy y algunos serializadores JSON no manejan numpy.bool_ correctamente.
    resultado["alerta_mantenimiento"] = bool(resultado["alerta_mantenimiento"])

    return resultado
