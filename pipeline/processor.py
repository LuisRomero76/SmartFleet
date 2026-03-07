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
    
    registro_plano = {
        "vehiculo_id": evento.vehiculo_id,
        "timestamp": evento.timestamp,
        "latitud": evento.coordenadas.latitud,
        "longitud": evento.coordenadas.longitud,
        "velocidad_kmh": evento.sensores.velocidad_kmh,
        "temperatura_motor_c": evento.sensores.temperatura_motor_c,
        "nivel_combustible_pct": evento.sensores.nivel_combustible_pct,
    }

    df = pd.DataFrame([registro_plano])

    condicion_alerta = (
        (df["velocidad_kmh"] < 10.0)
        & (df["temperatura_motor_c"] > 95.0)
    )
    df["alerta_mantenimiento"] = condicion_alerta

    resultado = df.iloc[0].to_dict()

    resultado["alerta_mantenimiento"] = bool(resultado["alerta_mantenimiento"])

    return resultado
