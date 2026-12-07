# configuracion de la aplicacion
import os

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "solo-para-desarrollo-cambiar")
    DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres@localhost:5432/rcd")
    CARPETA_FOTOS = os.environ.get("CARPETA_FOTOS", os.path.join(RAIZ, "fotos"))
    CARPETA_WEB = os.path.join(RAIZ, "web")
    URL_PUBLICA = os.environ.get("URL_PUBLICA", "http://localhost:5000")
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024
    TAREAS_CADA_MIN = int(os.environ.get("TAREAS_CADA_MIN", "5"))
    GEOCODIFICADOR_URL = os.environ.get("GEOCODIFICADOR_URL", "")
    GEOCODIFICADOR_MODULO = os.environ.get("GEOCODIFICADOR_MODULO", "")
    GEOCODIFICADOR_TIMEOUT_S = float(os.environ.get("GEOCODIFICADOR_TIMEOUT_S", "8"))
    GEOCODIFICADOR_CONFIANZA_MIN = int(os.environ.get("GEOCODIFICADOR_CONFIANZA_MIN", "60"))
    GEOSERVER_URL = os.environ.get("GEOSERVER_URL", "")
    TILE38_URL = os.environ.get("TILE38_URL", "http://localhost:9851")
    MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
    URL_HOOK = os.environ.get("URL_HOOK", "http://api:8000/api/tiempo-real/geocerca")
    MODO_DEMO = os.environ.get("MODO_DEMO", "0").lower() in ("1", "true", "si", "sí")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
