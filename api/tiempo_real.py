# tiempo real: gps por mqtt -> tile38 + postgis, geocercas y avisos en vivo (sse)
import hashlib
import hmac
import json
import math
import re
import time
import urllib.request

import click
import psycopg
from flask import Blueprint, Response, abort, request

from .comun import requiere, usuario_actual
from .config import Config
from .db import confirmar, uno

bp = Blueprint("tiempo_real", __name__, url_prefix="/api/tiempo-real")

PLACA = re.compile(r"[A-Z0-9]{5,7}")
TOPICO = "rcd/vehiculos/+/posicion"


def t38(comando):
    """Manda un comando a Tile38 por HTTP; error si responde ok=false."""
    r = urllib.request.urlopen(Config.TILE38_URL, data=comando.encode(), timeout=5)
    respuesta = json.load(r)
    if not respuesta.get("ok"):
        raise RuntimeError(f"Tile38 rechazó '{comando[:60]}': {respuesta.get('err')}")
    return respuesta


def en_vivo(placa, lat, lon, velocidad):
    """Actualiza el punto en Tile38. Si Tile38 no está, la plataforma sigue con PostGIS."""
    try:
        t38(f"SET flota {placa} FIELD velocidad {velocidad or 0} POINT {lat} {lon}")
    except (OSError, RuntimeError) as e:
        print(f"[tile38] no se actualizó {placa}: {e}", flush=True)


def clave_hook():
    # sale de SECRET_KEY: solo Tile38 conoce la URL completa del hook
    return hmac.new(Config.SECRET_KEY.encode(), b"tile38", hashlib.sha256).hexdigest()[:32]


def registrar_geocercas(conn):
    """Una geocerca de Tile38 por cada receptor activo: avisa al entrar y al salir."""
    t38("PDELHOOK receptor_*")
    url = f"{Config.URL_HOOK}?clave={clave_hook()}"
    filas = conn.execute("SELECT id, ST_AsGeoJSON(geocerca, 6) FROM rcd.receptor WHERE activo").fetchall()
    for id_receptor, geojson in filas:
        t38(f"SETHOOK receptor_{id_receptor} {url} WITHIN flota FENCE DETECT enter,exit OBJECT {geojson}")
    return len(filas)


def _numero(x, minimo, maximo):
    return (isinstance(x, (int, float)) and not isinstance(x, bool)
            and math.isfinite(x) and minimo <= x <= maximo)


def validar(placa, datos):
    """Lo que llega por MQTT no tiene usuario: se revisa todo antes de guardarlo."""
    if not PLACA.fullmatch(placa) or not isinstance(datos, dict):
        return None
    lat, lon, vel = datos.get("lat"), datos.get("lon"), datos.get("velocidad", 0)
    if not (_numero(lat, -90, 90) and _numero(lon, -180, 180) and _numero(vel, 0, 200)):
        return None
    return float(lat), float(lon), float(vel)


# puente mqtt -> postgis + tile38 (corre en su propio contenedor)
def puente():
    import paho.mqtt.client as mqtt

    conn = psycopg.connect(Config.DATABASE_URL, autocommit=True)
    for _ in range(30):                       # espera a que Tile38 arranque
        try:
            print(f"[puente] geocercas registradas: {registrar_geocercas(conn)}", flush=True)
            break
        except OSError:
            time.sleep(2)

    def al_conectar(cliente, _u, _f, codigo, _p):
        if codigo.is_failure:
            print(f"[puente] MQTT rechazó la conexión: {codigo}", flush=True)
            return
        cliente.subscribe(TOPICO)
        print(f"[puente] escuchando {TOPICO}", flush=True)

    def al_recibir(_cliente, _u, msg):
        placa = msg.topic.split("/")[2]
        try:
            d = validar(placa, json.loads(msg.payload))
        except ValueError:
            d = None
        if d is None:
            print(f"[puente] descartado: {msg.topic}", flush=True)
            return
        lat, lon, vel = d
        fila = conn.execute("""INSERT INTO rcd.posicion_gps (vehiculo_id, registrado_en, geom, velocidad_kmh)
                               SELECT id, now(), ST_SetSRID(ST_MakePoint(%s, %s), 4326), %s
                               FROM rcd.vehiculo WHERE placa = %s RETURNING id""",
                            (lon, lat, vel, placa)).fetchone()
        if fila is None:
            print(f"[puente] placa desconocida: {placa}", flush=True)
            return
        en_vivo(placa, lat, lon, vel)

    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cliente.on_connect, cliente.on_message = al_conectar, al_recibir
    cliente.connect_async(Config.MQTT_HOST, 1883)
    cliente.loop_forever(retry_first_connection=True)


def registrar_comando(app):
    @app.cli.command("puente")
    def comando_puente():
        click.echo("[puente] arrancando")
        puente()


# tile38 llama aqui cuando un camion entra o sale de un receptor
@bp.post("/geocerca")
def evento_geocerca():
    if not hmac.compare_digest(request.args.get("clave", ""), clave_hook()):
        abort(403)
    d = request.get_json(force=True, silent=True) or {}
    tipo = {"enter": "entro", "exit": "salio"}.get(d.get("detect"))
    receptor = str(d.get("hook", "")).removeprefix("receptor_")
    punto = (d.get("object") or {}).get("coordinates")
    if not tipo or not receptor.isdigit() or not punto:
        return "", 200                          # otros avisos no interesan (200 = recibido)
    lon, lat = punto[:2]
    uno("""INSERT INTO evento_geocerca (vehiculo_id, receptor_id, tipo, geom)
           SELECT id, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326)
           FROM vehiculo WHERE placa = %s RETURNING id""",
        (int(receptor), tipo, lon, lat, d.get("id")))
    confirmar()
    return "", 200                              # Tile38 reintenta si no recibe 200


# el navegador queda escuchando aqui (server-sent events)
@bp.get("/eventos")
@requiere()
def eventos():
    u = usuario_actual()
    empresa, es_admin = u["empresa_id"], u["rol"] == "admin"

    def le_toca(d):
        if d["tipo"] == "posicion":                 # posiciones: solo el admin de esa empresa
            return es_admin and d["empresa_id"] == empresa
        return d["empresa_id"] == empresa or d["receptor_empresa_id"] == empresa

    def flujo():
        # una conexion propia por navegador: NOTIFY llega a todos los procesos de gunicorn
        with psycopg.connect(Config.DATABASE_URL, autocommit=True) as conn:
            conn.execute("LISTEN tiempo_real")
            yield ": conectado\n\n"
            while True:
                for aviso in conn.notifies(timeout=15):
                    if le_toca(json.loads(aviso.payload)):
                        yield f"data: {aviso.payload}\n\n"
                yield ": sigo aqui\n\n"           # mantiene viva la conexion

    return Response(flujo(), mimetype="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
