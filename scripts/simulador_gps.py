import json
import os
import time

import paho.mqtt.client as mqtt

BROKER = os.environ.get("MQTT_HOST", "localhost")


def ida_y_vuelta(a, b, pasos):
    """Posiciones (lat, lon) de a hasta b y de vuelta, sin fin."""
    while True:
        for k in range(2 * pasos):
            t = k / pasos if k <= pasos else (2 * pasos - k) / pasos
            yield a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])


VOLQUETAS = {
    "ABC456": (ida_y_vuelta((3.3700, -76.5300), (3.3450, -76.5350), 25), 35),
    "KLM901": (ida_y_vuelta((3.3450, -76.5350), (3.4050, -76.5450), 40), 40),
}

cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
cliente.connect_async(BROKER, 1883)
cliente.loop_start()

while True:
    for placa, (ruta, velocidad) in VOLQUETAS.items():
        lat, lon = next(ruta)
        msg = json.dumps({"lat": round(lat, 6), "lon": round(lon, 6), "velocidad": velocidad})
        cliente.publish(f"rcd/vehiculos/{placa}/posicion", msg)
        print(f"{time.strftime('%H:%M:%S')} {placa} {msg}", flush=True)
    time.sleep(2)
