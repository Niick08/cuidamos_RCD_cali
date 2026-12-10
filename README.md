# Proyecto final Geoinformacion en la web - Santiago de Cali sin escombros

Está dirigida principalmente a las empresas gestoras de RCD (públicas o privadas) para controlar su operación y cumplir la normativa, así como a pequeños generadores que necesitan verificar y certificar el destino legal de sus escombros. Resuelve la falta de trazabilidad geográfica y el control tardío en papel de los residuos de construcción y demolición (RCD) en Cali, validando automáticamente mediante geocercas que cada carga llegue a un sitio autorizado en lugar de terminar arrojada en canales o espacios públicos.

Proyecto final · Geoinformación en la Web (2026-II) · Especialización en Geomática, Universidad del Valle.

## Integrantes
- Nicolás Mera
- Bryan Córdoba

## Cómo ejecutar la plataforma

La plataforma corre con Docker Compose en Windows, macOS o Linux. La primera ejecución necesita conexión a internet, porque descarga las imágenes de los servicios (cerca de 2,5 GB) y las capas oficiales de la IDESC; las siguientes arrancan con lo que ya quedó descargado.

**Requisitos:** Docker Desktop (o Docker Engine con Compose v2) con al menos 4 GB de memoria asignada, y Git.

### 1. Clonar y configurar

```powershell
git clone https://github.com/Niick08/cuidamos_RCD_cali.git
cd cuidamos_RCD_cali
copy docker.env.ejemplo docker.env
```

En macOS o Linux, el último comando es `cp docker.env.ejemplo docker.env`.

El archivo `docker.env` guarda las claves y no se sube al repositorio. Para una prueba local sirven los valores del ejemplo, y si algún puerto ya está ocupado en el computador se cambia allí mismo (`APP_PORT`, `GEOSERVER_PORT` o `DB_PORT`).

### 2. Levantar los servicios

```powershell
docker compose --env-file docker.env up -d --build
```

La primera vez tarda varios minutos, ya que además de descargar las imágenes crea la base de datos con los datos de demostración, carga desde la IDESC las comunas, los barrios y las zonas prohibidas, y configura GeoServer. El avance se puede seguir con el siguiente comando, y la carga termina cuando aparece `Carga terminada`:

```powershell
docker compose --env-file docker.env logs -f api
```

Si la IDESC no responde, la plataforma continúa con los datos de demostración.

### 3. Entrar a la plataforma

| Dirección | Contenido |
|---|---|
| http://localhost:8085 | Plataforma |
| http://localhost:8086/geoserver | GeoServer (usuario `admin` y la clave `GEOSERVER_PASSWORD` de `docker.env`) |

Todos los usuarios de demostración tienen la clave `demo1234`:

| Usuario | Rol | Qué se puede probar |
|---|---|---|
| `admin@transportes.demo` | Administrador | Tablero con la meta de aprovechamiento, seguimiento en vivo, panel de control con capas WMS, geocercas, corrección y anulación de movimientos |
| `conductor@transportes.demo` | Usuario (conductor) | Abrir un movimiento con GPS o clic en el mapa; mapa, viajes y datos de su jornada |
| `inspector@transportes.demo` | Usuario (inspector) | Reportar un arrojo en la vía |
| `porteria@plantasur.demo` | Usuario (portero) | Buscar la placa `XYZ123`, recibir o rechazar la carga |
| `admin@plantasur.demo` | Administrador (empresa receptora) | Tablero y movimientos de su empresa |

El pequeño generador no necesita cuenta: desde la página de inicio registra sus escombros y consulta el estado y el certificado del movimiento. La búsqueda por dirección usa un geocodificador propio que corre en otro servidor, por lo que en una instalación local queda desactivada mientras `GEOCODIFICADOR_URL` esté vacío. Como cada navegador guarda una sola sesión, para ver dos usuarios al tiempo se usa una ventana privada o un segundo navegador.

### 4. Seguimiento en tiempo real

Un simulador envía cada 2 segundos la posición de dos volquetas. Con `admin@transportes.demo` en **Seguimiento** y `porteria@plantasur.demo` abierta en otra ventana, se inicia con:

```powershell
docker compose --env-file docker.env --profile demo up -d simulador
```

En pocos segundos las volquetas aparecen en el mapa del administrador, y cuando una entra a Planta Sur llega el aviso a las dos pantallas. El simulador se detiene con:

```powershell
docker compose --env-file docker.env --profile demo stop simulador
```

### 5. Pruebas de las reglas

Las 25 pruebas SQL de las reglas R1 a R8 corren dentro de una transacción que se revierte al final, por lo que no modifican los datos:

```powershell
docker compose --env-file docker.env exec db psql -U bcnm -d rcd -q -f /docker-entrypoint-initdb.d/tests/pruebas_reglas.sql
```

El resultado esperado son 25 líneas `OK:` y ninguna `FALLA`. Las pruebas validan los datos de demostración recién cargados, así que deben correrse en las primeras 24 horas, antes de que la regla R4 marque «sin cierre» los movimientos abiertos de la demo.

### 6. Detener o reiniciar

```powershell
docker compose --env-file docker.env down
```

Este comando detiene los servicios y conserva los datos. Para borrar todo y volver a crear la base desde cero, se agrega `-v` (`down -v`) y luego se levanta de nuevo con el paso 2.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `db/` | Esquema, reglas R1–R8 (funciones y triggers en PL/pgSQL), datos de demostración, tiempo real y pruebas SQL |
| `api/` | API REST en Flask y el puente MQTT → PostGIS + Tile38 |
| `web/` | Pantallas para celular y computador (Leaflet, Bootstrap) |
| `scripts/` | Carga de datos de la IDESC y simulador GPS |
| `docker/` | Dockerfile de la API, configuración de Mosquitto y de GeoServer (estilos SLD) |
| `tests/` | Pruebas de la API (requieren una base de datos de pruebas aparte) |
