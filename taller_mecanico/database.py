import shutil
import sqlite3
import sys
from datetime import date
from pathlib import Path


def obtener_carpeta_base() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


DB_PATH = obtener_carpeta_base() / "taller.db"
BACKUP_DIR = obtener_carpeta_base() / "respaldos"


def conectar() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def inicializar_db() -> None:
    with conectar() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tipo TEXT NOT NULL CHECK (tipo IN ('PERSONA', 'EMPRESA')),
                nombre TEXT NOT NULL,
                rut TEXT DEFAULT '',
                telefono TEXT DEFAULT '',
                contacto_flota TEXT DEFAULT '',
                activo INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS vehiculos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER NOT NULL,
                patente TEXT NOT NULL,
                marca TEXT NOT NULL,
                modelo TEXT NOT NULL,
                anio TEXT DEFAULT '',
                activo INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (cliente_id) REFERENCES clientes(id)
            );

            CREATE TABLE IF NOT EXISTS mantenciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehiculo_id INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                kilometraje INTEGER DEFAULT 0,
                descripcion TEXT NOT NULL,
                costo INTEGER DEFAULT 0,
                activo INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (vehiculo_id) REFERENCES vehiculos(id)
            );

            CREATE INDEX IF NOT EXISTS idx_vehiculos_cliente ON vehiculos(cliente_id);
            CREATE INDEX IF NOT EXISTS idx_vehiculos_patente ON vehiculos(patente);
            CREATE INDEX IF NOT EXISTS idx_mantenciones_vehiculo ON mantenciones(vehiculo_id);
            """
        )


def listar_clientes(filtro_tipo: str = "TODOS", busqueda: str = "") -> list[sqlite3.Row]:
    texto = busqueda.strip().lower()
    patron = f"%{texto}%"
    query = """
        SELECT c.id, c.tipo, c.nombre, c.rut, c.telefono, c.contacto_flota,
               (SELECT COUNT(*) FROM vehiculos v
                WHERE v.cliente_id = c.id AND v.activo = 1) AS total_vehiculos
        FROM clientes c
        WHERE c.activo = 1
          AND (? = 'TODOS' OR c.tipo = ?)
          AND (
              ? = ''
              OR LOWER(c.nombre) LIKE ?
              OR LOWER(COALESCE(c.rut, '')) LIKE ?
              OR EXISTS (
                  SELECT 1 FROM vehiculos v2
                  WHERE v2.cliente_id = c.id AND v2.activo = 1
                    AND LOWER(v2.patente) LIKE ?
              )
          )
        ORDER BY c.nombre ASC
    """
    with conectar() as conn:
        return conn.execute(
            query, (filtro_tipo, filtro_tipo, texto, patron, patron, patron)
        ).fetchall()


def crear_cliente(tipo: str, nombre: str, rut: str, telefono: str, contacto_flota: str) -> int:
    with conectar() as conn:
        cur = conn.execute(
            """
            INSERT INTO clientes (tipo, nombre, rut, telefono, contacto_flota)
            VALUES (?, ?, ?, ?, ?)
            """,
            (tipo, nombre.strip(), rut.strip(), telefono.strip(), contacto_flota.strip()),
        )
        return cur.lastrowid


def listar_vehiculos(cliente_id: int) -> list[sqlite3.Row]:
    with conectar() as conn:
        return conn.execute(
            """
            SELECT id, patente, marca, modelo, anio
            FROM vehiculos
            WHERE cliente_id = ? AND activo = 1
            ORDER BY patente ASC
            """,
            (cliente_id,),
        ).fetchall()


def crear_vehiculo(cliente_id: int, patente: str, marca: str, modelo: str, anio: str) -> int:
    with conectar() as conn:
        cur = conn.execute(
            """
            INSERT INTO vehiculos (cliente_id, patente, marca, modelo, anio)
            VALUES (?, ?, ?, ?, ?)
            """,
            (cliente_id, patente.strip().upper(), marca.strip(), modelo.strip(), anio.strip()),
        )
        return cur.lastrowid


def listar_mantenciones(vehiculo_id: int) -> list[sqlite3.Row]:
    with conectar() as conn:
        return conn.execute(
            """
            SELECT id, fecha, kilometraje, descripcion, costo
            FROM mantenciones
            WHERE vehiculo_id = ? AND activo = 1
            ORDER BY fecha DESC, id DESC
            """,
            (vehiculo_id,),
        ).fetchall()


def crear_mantencion(vehiculo_id: int, fecha_iso: str, kilometraje: int, descripcion: str, costo: int) -> int:
    with conectar() as conn:
        cur = conn.execute(
            """
            INSERT INTO mantenciones (vehiculo_id, fecha, kilometraje, descripcion, costo)
            VALUES (?, ?, ?, ?, ?)
            """,
            (vehiculo_id, fecha_iso, kilometraje, descripcion.strip(), costo),
        )
        return cur.lastrowid


def desactivar_mantencion(mantencion_id: int) -> None:
    with conectar() as conn:
        conn.execute("UPDATE mantenciones SET activo = 0 WHERE id = ?", (mantencion_id,))


def respaldo_automatico(max_copias: int = 30) -> None:
    if not DB_PATH.exists():
        return
    BACKUP_DIR.mkdir(exist_ok=True)
    destino = BACKUP_DIR / f"taller_{date.today().isoformat()}.db"
    with conectar() as origen, sqlite3.connect(destino) as copia:
        origen.backup(copia)

    copias = sorted(BACKUP_DIR.glob("taller_*.db"), reverse=True)
    for antigua in copias[max_copias:]:
        antigua.unlink(missing_ok=True)


def respaldar_en_carpeta(carpeta_destino: str) -> Path:
    destino = Path(carpeta_destino) / f"respaldo_taller_{date.today().isoformat()}.db"
    with conectar() as origen, sqlite3.connect(destino) as copia:
        origen.backup(copia)
    return destino