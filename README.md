# SmartFleet Telemetry Pipeline

Pipeline analítico en tiempo real para procesar telemetría IoT de una flota de distribución de 5 camiones operando en Sucre, Bolivia.

## Arquitectura del sistema

```
[Simulador IoT] ──WebSocket──▶ [FastAPI] ──▶ [Pipeline Pandas] ──▶ [PostgreSQL]
  5 camiones                   puerto 8000    Feature Engineering     Docker
  (generator/)                 (main.py)      (pipeline/)             puerto 5433
                                                                          │
                                                                    [Power BI]
                                                                    Dashboard
```

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| API / WebSocket | FastAPI + Uvicorn |
| Validación de datos | Pydantic v2 |
| Feature Engineering | Pandas |
| Base de datos | PostgreSQL 15 (Docker) |
| Driver Python → PostgreSQL | pg8000 (puro Python, sin DLLs) |
| ORM | SQLAlchemy 2.0 |
| Simulador IoT | asyncio + websockets + Faker |
| Dashboard | Power BI Desktop |
| Administración BD | pgAdmin 4 (Docker) |

## Estructura del proyecto

```
smartfleet/
├── main.py                  # Servidor FastAPI (WebSocket + health check)
├── requirements.txt         # Dependencias Python
├── docker-compose.yml       # PostgreSQL 15 + pgAdmin 4
├── .env                     # Variables de entorno (no subir a git)
├── test_conexion.py         # Script de diagnóstico de conexión
│
├── database/
│   ├── config.py            # Conexión SQLAlchemy, DSN, SessionLocal
│   └── models.py            # Modelo ORM tabla telemetria_flota
│
├── schemas/
│   └── telemetry.py         # Validación Pydantic (EventoTelemetria)
│
├── pipeline/
│   └── processor.py         # Feature Engineering con Pandas
│
├── generator/
│   └── iot_simulator.py     # Simulador de 5 camiones IoT
│
└── PowerBI/
    └── SmartFleet_Dashboard.pbix  # Dashboard analítico
```

## Requisitos previos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Python 3.10+ con Anaconda
- [Npgsql driver](https://github.com/npgsql/npgsql/releases) (para Power BI)
- Power BI Desktop

## Instalación y ejecución

### 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd smartfleet
```

### 2. Crear el archivo `.env`

Crea un archivo `.env` en la raíz del proyecto con el siguiente contenido:

```env
DB_USER=admin
DB_PASSWORD=123456
DB_HOST=127.0.0.1
DB_PORT=5433
DB_NAME=smartfleet_analytics
```

### 3. Levantar la base de datos

```bash
docker-compose up -d
```

Esto levanta:
- **PostgreSQL 15** en `127.0.0.1:5433`
- **pgAdmin 4** en `http://localhost:5050`

### 4. Instalar dependencias Python

```bash
pip install -r requirements.txt
```

### 5. Levantar el servidor FastAPI

```bash
uvicorn main:app --reload
```

El servidor arranca en `http://127.0.0.1:8000`. Al iniciar, crea automáticamente la tabla `telemetria_flota` si no existe.

### 6. Ejecutar el simulador IoT

En una terminal separada:

```bash
python -m generator.iot_simulator
```

Simula 5 camiones (`CAM-001` a `CAM-005`) enviando telemetría GPS y de motor cada 1–3 segundos vía WebSocket.

## Endpoints disponibles

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Health check del servidor |
| `WebSocket` | `/ws/telemetry` | Ingesta de eventos IoT en tiempo real |
| `GET` | `/docs` | Documentación Swagger interactiva |

## Modelo de datos — tabla `telemetria_flota`

| Columna | Tipo | Descripción |
|---|---|---|
| `id` | integer | Clave primaria autoincremental |
| `vehiculo_id` | varchar(20) | Identificador del camión (ej: `CAM-001`) |
| `timestamp` | timestamp | Momento del evento (UTC) |
| `latitud` | float | Coordenada GPS — latitud WGS84 |
| `longitud` | float | Coordenada GPS — longitud WGS84 |
| `velocidad_kmh` | float | Velocidad instantánea en km/h |
| `temperatura_motor_c` | float | Temperatura del motor en °C |
| `nivel_combustible_pct` | float | Nivel de combustible (0–100%) |
| `alerta_mantenimiento` | boolean | `true` si velocidad < 10 km/h y temperatura > 95°C |

### Regla de negocio — Feature Engineering

```
velocidad_kmh < 10  AND  temperatura_motor_c > 95  →  alerta_mantenimiento = True
```

Un vehículo prácticamente detenido con el motor sobrecalentado indica una posible avería o parada de emergencia.

## Dashboard Power BI

El archivo `PowerBI/SmartFleet_Dashboard.pbix` contiene un dashboard con:

- **Mapa GPS en tiempo real** — posición de los 5 camiones en Sucre, Bolivia, coloreados por vehículo
- **Tabla resumen de flota** — última fecha de reporte, velocidad actual y temperatura actual por camión
- **Gráfico de líneas de temperatura** — evolución de `temperatura_motor_c` por vehículo a lo largo del tiempo

### Cómo usar el dashboard

1. Instala el driver [Npgsql](https://github.com/npgsql/npgsql/releases) y reinicia Power BI
2. Levanta la base de datos: `docker-compose up -d`
3. Abre `PowerBI/SmartFleet_Dashboard.pbix` en Power BI Desktop
4. Para refrescar datos: **Inicio → Actualizar**

### Configuración de conexión

| Campo | Valor |
|---|---|
| Servidor | `127.0.0.1:5433` |
| Base de datos | `smartfleet_analytics` |
| Usuario | `admin` |
| Contraseña | `123456` |

## Administración de la base de datos — pgAdmin

Accede a `http://localhost:5050` con las credenciales:
- Email: `admin@smartfleet.com`
- Contraseña: `admin`

Para conectar al servidor PostgreSQL dentro de pgAdmin:
- Host: `smartfleet_db` (nombre del contenedor en la red Docker)
- Puerto: `5432`
- Base de datos: `smartfleet_analytics`
- Usuario: `admin`

## Nota sobre el puerto 5432

Este proyecto usa el puerto **5433** (en lugar del estándar 5432) para evitar conflictos con instalaciones locales de PostgreSQL en Windows. El contenedor sigue escuchando internamente en el 5432 — solo el mapeo al host cambia.
