-- tiempo real: eventos de geocerca que detecta Tile38 y avisos en vivo con NOTIFY
SET search_path = rcd, public;

CREATE TABLE IF NOT EXISTS evento_geocerca (
    id           bigserial PRIMARY KEY,
    vehiculo_id  integer NOT NULL REFERENCES vehiculo(id),
    receptor_id  integer NOT NULL REFERENCES receptor(id),
    tipo         text NOT NULL CHECK (tipo IN ('entro', 'salio')),
    ocurrido_en  timestamptz NOT NULL DEFAULT now(),
    geom         geometry(Point, 4326) NOT NULL
);

-- cada posicion nueva sale por el canal 'tiempo_real'
CREATE OR REPLACE FUNCTION fn_avisar_posicion() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  PERFORM pg_notify('tiempo_real', json_build_object(
            'tipo', 'posicion', 'placa', v.placa, 'empresa_id', v.empresa_id,
            'lat', ST_Y(NEW.geom), 'lon', ST_X(NEW.geom),
            'velocidad', NEW.velocidad_kmh, 'hora', NEW.registrado_en)::text)
  FROM rcd.vehiculo v WHERE v.id = NEW.vehiculo_id;
  RETURN NULL;
END $$;

-- cada entrada o salida de una geocerca sale por el mismo canal
CREATE OR REPLACE FUNCTION fn_avisar_geocerca() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  PERFORM pg_notify('tiempo_real', json_build_object(
            'tipo', NEW.tipo, 'placa', v.placa, 'empresa_id', v.empresa_id,
            'receptor_id', r.id, 'receptor', r.nombre, 'receptor_empresa_id', r.empresa_id,
            'lat', ST_Y(NEW.geom), 'lon', ST_X(NEW.geom), 'hora', NEW.ocurrido_en)::text)
  FROM rcd.vehiculo v, rcd.receptor r
  WHERE v.id = NEW.vehiculo_id AND r.id = NEW.receptor_id;
  RETURN NULL;
END $$;

DROP TRIGGER IF EXISTS posicion_en_vivo ON posicion_gps;
CREATE TRIGGER posicion_en_vivo AFTER INSERT ON posicion_gps
FOR EACH ROW EXECUTE FUNCTION fn_avisar_posicion();

DROP TRIGGER IF EXISTS geocerca_en_vivo ON evento_geocerca;
CREATE TRIGGER geocerca_en_vivo AFTER INSERT ON evento_geocerca
FOR EACH ROW EXECUTE FUNCTION fn_avisar_geocerca();
