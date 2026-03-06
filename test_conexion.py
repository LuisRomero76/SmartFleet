"""
Script de diagnóstico de conexión PostgreSQL.
Ejecutar con: python test_conexion.py
"""
import os
import socket
import sys
import importlib

# Forzar mensajes de error en inglés (evita error de encoding con mensajes en español)
os.environ["PGCLIENTENCODING"] = "UTF8"
os.environ["LC_ALL"] = "C"
os.environ["LANG"] = "C"

print("=" * 55)
print("  SmartFleet — Diagnóstico de conexión")
print("=" * 55)
print(f"Python: {sys.version}")
print()

# --- Test 1: Conectividad TCP pura ---
print("[1] Probando TCP en 127.0.0.1:5433...")
for host in ("127.0.0.1", "localhost", "0.0.0.0"):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3)
        code = s.connect_ex((host, 5433))
        s.close()
        print(f"    {host}:5433 → {'ABIERTO ✅' if code == 0 else f'CERRADO/RECHAZADO ❌ (code={code})'}")
    except Exception as e:
        print(f"    {host}:5432 → EXCEPCION: {e}")

print()

# --- Test 2: pg8000 (driver puro Python) ---
print("[2] Probando pg8000 (driver puro Python)...")
try:
    import pg8000.native
    print(f"    pg8000 versión: {importlib.metadata.version('pg8000')}")

    conn = pg8000.native.Connection(
        user="admin",
        password="123456",
        host="127.0.0.1",
        port=5433,
        database="smartfleet_analytics",
        timeout=5,
    )
    result = conn.run("SELECT version()")
    print(f"    Conexión exitosa ✅")
    print(f"    PostgreSQL: {result[0][0][:60]}")
    conn.close()

except Exception as e:
    print(f"    Error: {type(e).__name__}: {e}")

print()
print("=" * 55)
