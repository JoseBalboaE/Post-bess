try:
    import pyodbc as od
except ImportError as exc:  # pragma: no cover - diagnostic path
    import sys

    hint = ""
    if sys.executable.startswith("\\\\?\\UNC\\"):
        hint = (
            "\nConsejo: pyodbc puede fallar al cargarse desde rutas UNC. "
            "Ejecuta el proyecto desde una unidad mapeada (por ejemplo E:\\) "
            "o invoca la herramienta con `python -m post_bess` para evitar la resolución UNC."
        )

    raise ImportError(f"No se pudo cargar pyodbc ({exc}).{hint}") from exc
from dataclasses import dataclass
from pathlib import Path
from typing import Self, NamedTuple


class TDataParams(NamedTuple):
    values: float
    key_id: int
    period_id: int


class AuxParams(NamedTuple):
    id: int
    name: str
    property: str
    period_id: int
    value: float


@dataclass
class ApiAccdb:
    con_str: str
    conn: od.Connection

    @classmethod
    def from_path(cls, path: Path) -> Self:
        connection_string: str = (
            r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
            rf"DBQ={path.absolute()};"
            r"ExtendedAnsiSQL=1;"
        )

        conn = od.connect(connection_string)
        return cls(con_str=connection_string, conn=conn)

    def close(self) -> None:
        self.conn.close()

    def check_tables(self) -> None:
        crsr = self.conn.cursor()
        for table_info in crsr.tables(tableType="TABLE"):
            print(table_info.table_name)

    def head_t_data_0(self) -> None:
        crsr = self.conn.cursor()
        rows = crsr.execute("SELECT TOP 10 * FROM t_data_0;").fetchall()
        print(rows)

    def table_exists(self, table: str) -> bool:
        """
        Comprueba existencia intentando leer 1 fila.
        Evita depender de MSysObjects (a veces requiere permisos/flags).
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute(f"SELECT TOP 1 * FROM [{table}]")
            cursor.fetchone()  # no importa si no hay filas
            return True
        except od.Error:
            return False

    def create_aux_battery_table(self) -> None:
        sql_drop: str = "DROP TABLE [aux_batteries]"
        sql_create: str = """
        CREATE TABLE aux_batteries (
            [object_id] INTEGER NOT NULL,
            [bat_name] TEXT(100) NOT NULL,
            [property] TEXT(50) NOT NULL,
            [period_id] INTEGER NOT NULL,
            [value] DOUBLE NOT NULL
        )
        """

        crsr = self.conn.cursor()
        try:
            self.conn.autocommit = False
            if self.table_exists("aux_batteries"):
                crsr.execute(sql_drop)
            crsr.execute(sql_create)
            self.conn.commit()

        except od.Error as e:
            self.conn.rollback()
            raise RuntimeError(
                f"Error creando la tabla [aux_batteries]. Posible DDL no soportado o archivo bloqueado.\nDetalle: {e}"
            ) from e
        finally:
            self.conn.autocommit = True

    def insert_aux_batteries(self, aux_params) -> None:
        crsr = self.conn.cursor()

        try:
            self.conn.autocommit = False
            crsr.executemany(
                """
                INSERT INTO aux_batteries
                ([object_id], [bat_name], [property], [period_id], [value])
                VALUES (?, ?, ?, ?, ?)
                """,
                aux_params,
            )
        except od.DatabaseError as err:
            self.conn.rollback()
            print(f"ERROR: {err}")
        else:
            self.conn.commit()
        finally:
            self.conn.autocommit = True

    def insert_data(self, params: list[TDataParams]) -> None:
        crsr = self.conn.cursor()

        try:
            self.conn.autocommit = False
            crsr.executemany(
                "UPDATE t_data_0 SET t_data_0.value = ? WHERE t_data_0.key_id = ? AND t_data_0.period_id = ?;", params
            )
        except od.DatabaseError as err:
            self.conn.rollback()
            print(f"ERROR: {err}")
        else:
            self.conn.commit()
        finally:
            self.conn.autocommit = True
