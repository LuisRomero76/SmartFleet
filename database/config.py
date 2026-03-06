# database/config.py
# Configuración central de la conexión a PostgreSQL con SQLAlchemy 2.0.
# Lee las credenciales desde .env para evitar hardcodear valores sensibles.

import os
import logging
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

logger = logging.getLogger("smartfleet.db")

# Ruta absoluta al .env (relativa a este archivo → sube un nivel al raíz del proyecto)
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ENV_PATH = os.path.join(_BASE_DIR, ".env")

# override=True garantiza que los valores del .env sobreescriben cualquier
# variable de entorno ya cargada en la sesión (evita valores cacheados).
load_dotenv(dotenv_path=_ENV_PATH, override=True)

# --- Construcción segura del string de conexión (DSN) ---
DB_USER = os.getenv("DB_USER", "admin")
DB_PASSWORD = os.getenv("DB_PASSWORD", "123456")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "smartfleet_analytics")

DATABASE_URL = (
    f"postgresql+pg8000://{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# Log de diagnóstico
logger.info(
    f"DSN construido → host={DB_HOST} port={DB_PORT} db={DB_NAME} user={DB_USER} driver=pg8000"
)

# --- Motor de base de datos ---
# pg8000: driver 100% Python — sin libpq.dll, sin bugs de encoding en Windows.
engine = create_engine(
    DATABASE_URL,
    connect_args={"timeout": 10},
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

# --- Fábrica de sesiones ---
# autocommit=False: cada transacción debe confirmarse explícitamente (db.commit())
# autoflush=False: control manual de cuándo se propagan cambios a la BD
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# --- Clase base declarativa (SQLAlchemy 2.0) ---
# Todos los modelos ORM heredan de esta clase para que el motor los reconozca
class Base(DeclarativeBase):
    pass


def get_db():
    """
    Generador / dependencia de inyección para FastAPI.

    Proporciona una sesión de base de datos por request y garantiza
    el cierre correcto incluso si ocurre una excepción (patrón try/finally).
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- Fábrica de sesiones ---
# autocommit=False: cada transacción debe confirmarse explícitamente (db.commit())
# autoflush=False: control manual de cuándo se propagan cambios a la BD
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# --- Clase base declarativa (SQLAlchemy 2.0) ---
# Todos los modelos ORM heredan de esta clase para que el motor los reconozca
class Base(DeclarativeBase):
    pass


def get_db():
    """
    Generador / dependencia de inyección para FastAPI.

    Proporciona una sesión de base de datos por request y garantiza
    el cierre correcto incluso si ocurre una excepción (patrón try/finally).

    Uso en endpoints:
        @app.get("/ruta")
        def mi_ruta(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
