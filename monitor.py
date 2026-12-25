import argparse
import json
import platform
import socket
import sqlite3
import subprocess
import sys
import time
from datetime import datetime

BD = "monitor.db"


def abrir_bd(ruta=BD):
    con = sqlite3.connect(ruta)
    con.execute(
        "CREATE TABLE IF NOT EXISTS revisiones ("
        "id INTEGER PRIMARY KEY, equipo TEXT, activo INTEGER, ms REAL, fecha TEXT)"
    )
    return con


def hacer_ping(host, espera=3):
    windows = platform.system() == "Windows"
    comando = ["ping", "-n" if windows else "-c", "1", host]
    inicio = time.perf_counter()
    try:
        r = subprocess.run(comando, capture_output=True, text=True, errors="ignore", timeout=espera)
    except subprocess.TimeoutExpired:
        return False, None
    except FileNotFoundError:
        sys.exit("No se encontró el comando ping en este equipo")
    ms = (time.perf_counter() - inicio) * 1000
    # en Windows ping devuelve 0 aunque el host sea inaccesible
    activo = r.returncode == 0 and "ttl=" in r.stdout.lower()
    return activo, ms if activo else None


def probar_puerto(host, puerto, espera=3):
    inicio = time.perf_counter()
    try:
        with socket.create_connection((host, puerto), timeout=espera):
            return True, (time.perf_counter() - inicio) * 1000
    except OSError:
        return False, None


def revisar(equipo):
    if equipo.get("puerto"):
        return probar_puerto(equipo["host"], equipo["puerto"])
    return hacer_ping(equipo["host"])


def ultimo_estado(con, nombre):
    fila = con.execute(
        "SELECT activo FROM revisiones WHERE equipo = ? ORDER BY id DESC LIMIT 1", (nombre,)
    ).fetchone()
    return None if fila is None else bool(fila[0])


def ronda(con, equipos):
    cambios = []
    for equipo in equipos:
        nombre = equipo["nombre"]
        anterior = ultimo_estado(con, nombre)
        activo, ms = revisar(equipo)
        fecha = datetime.now().isoformat(sep=" ", timespec="seconds")
        con.execute(
            "INSERT INTO revisiones (equipo, activo, ms, fecha) VALUES (?, ?, ?, ?)",
            (nombre, int(activo), ms, fecha),
        )
        detalle = f"{ms:.0f} ms" if activo else "sin respuesta"
        print(f"{fecha}  {nombre:<20} {'OK' if activo else 'CAIDO':<6} {detalle}")
        if anterior is not None and anterior != activo:
            cambios.append((nombre, activo))
    con.commit()
    return cambios


def reporte(con):
    return con.execute(
        "SELECT equipo, COUNT(*), ROUND(100.0 * SUM(activo) / COUNT(*), 1), ROUND(AVG(ms), 1) "
        "FROM revisiones GROUP BY equipo ORDER BY 3, equipo"
    ).fetchall()


def main():
    p = argparse.ArgumentParser(description="Monitor simple de equipos en red")
    p.add_argument("accion", choices=["revisar", "vigilar", "reporte"])
    p.add_argument("--equipos", default="equipos.json")
    p.add_argument("--cada", type=int, default=30, help="segundos entre rondas")
    args = p.parse_args()
    con = abrir_bd()

    if args.accion == "reporte":
        print(f"{'Equipo':<20} {'Revisiones':>10} {'Activo %':>9} {'ms prom.':>9}")
        for equipo, total, porcentaje, ms in reporte(con):
            print(f"{equipo:<20} {total:>10} {porcentaje:>9} {ms if ms is not None else '-':>9}")
        return

    with open(args.equipos, encoding="utf-8") as f:
        equipos = json.load(f)

    try:
        while True:
            for nombre, activo in ronda(con, equipos):
                print(f"  >> {nombre} {'volvió' if activo else 'se cayó'}")
            if args.accion == "revisar":
                break
            time.sleep(args.cada)
    except KeyboardInterrupt:
        print("Monitor detenido")


if __name__ == "__main__":
    main()
