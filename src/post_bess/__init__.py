import argparse
import logging
from pathlib import Path
from dataclasses import dataclass
from typing import Self
import time

from post_bess.accdb import ApiAccdb
from post_bess.api_plexos import ApiPlexos, TObject
from post_bess.bess_logic import BessProcess


def config_logger(path: Path) -> logging.Logger:
    log_dir = path / "Antecedentes" / "PostBESS"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "post_bess.log"
    log_path.unlink(missing_ok=True)

    # crear logger y formatter
    logger = logging.getLogger("Post-Proceso BESS")
    logger.setLevel(logging.DEBUG)

    # crear file handler y set log-level
    fh = logging.FileHandler(log_path)
    fh.setLevel(logging.DEBUG)

    # crear console handler y set log-level
    ch = logging.StreamHandler()
    # ch.setLevel(logging.DEBUG)
    ch.setLevel(logging.INFO)

    # crear formatter y añadir a los handlers
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y/%m/%d %H:%M:%S")
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)

    # añadir handler al logger
    logger.addHandler(fh)
    logger.addHandler(ch)

    return logger


@dataclass
class DirConfig:
    base_folder: Path
    zip_path: Path
    accdb_path: Path

    @classmethod
    def from_dir(cls, dir_str: str) -> Self:
        path: Path = Path(dir_str)
        assert path.exists(), f"ERROR: directory does not exists: {dir_str}"
        zip_path = path / path.name
        zip_path = zip_path.with_suffix(".zip")
        assert zip_path.is_file(), f"ERROR: path is not file: {zip_path}"
        base_dir = path.parent.parent
        accdb_path = base_dir / "Antecedentes" / path.name
        accdb_path = accdb_path.with_suffix(".accdb")
        assert accdb_path.is_file(), f"ERROR: path is not file: {accdb_path}"
        return cls(base_folder=base_dir, zip_path=zip_path, accdb_path=accdb_path)


# @dataclass
# class ProcessResult:
#     new_gen_values: TDataParams
#     new_load_values: TDataParams
#     aux_gen_data: AuxParams
#     aux_load_data: AuxParams


# @dataclass
# class BessProcess:
#     plx: ApiPlexos
#     battery_collection: TCollection
#     gen_property: TProperty
#     load_property: TProperty
#     batteries: dict[str, TObject]

#     @classmethod
#     def from_plexos(cls, plx: ApiPlexos) -> Self:
#         c_systembatteries = plx.get_collection("System", "Battery")
#         # logger.debug(f"collection: {c_systembatteries}")

#         p_gen = plx.get_property(c_systembatteries, "Generation")
#         # logger.debug(f"property_gen: {p_gen}")

#         p_load = plx.get_property(c_systembatteries, "Load")
#         # logger.debug(f"property_load: {p_load}")

#         batteries = plx.get_objects_by_class("Battery")
#         return cls(
#             plx=plx,
#             battery_collection=c_systembatteries,
#             gen_property=p_gen,
#             load_property=p_load,
#             batteries=batteries,
#         )

#     def iter_aux_batteries(self) -> Iterator[TObject]:
#         for bat_name, bat_obj in self.batteries.items():
#             if bat_name.endswith("_AUX"):
#                 yield bat_obj

#     def get_primary_battery(self, aux_bat: TObject) -> TObject:
#         prim_bat_name = aux_bat.name[:-4]
#         return self.batteries[prim_bat_name]

#     def get_gen_key(self, bat: TObject) -> TKey:
#         # logger.debug(f"get_gen_key(object_id: {bat})")

#         membership = self.plx.get_object_membership(bat, self.battery_collection)
#         # logger.debug(f"membership: {membership}")

#         gen_key = self.plx.get_key(self.gen_property, membership)
#         # logger.debug(f"return key: {gen_key}")
#         return gen_key

#     def get_load_key(self, bat: TObject) -> TKey:
#         # logger.debug(f"get_load_key(object_id: {bat})")

#         membership = self.plx.get_object_membership(bat, self.battery_collection)
#         # logger.debug(f"membership: {membership}")

#         load_key = self.plx.get_key(self.load_property, membership)
#         # logger.debug(f"return key: {load_key}")
#         return load_key

#     def process_new_values(self, primary_bat: TObject, auxiliary_bat: TObject) -> ProcessResult:
#         # logger.debug(f"process_new_values(primary_bat: {primary_bat}, auxiliary_bat: {auxiliary_bat})")
#         # GET key from objects
#         aux_gen_key = self.get_gen_key(auxiliary_bat)
#         aux_load_key = self.get_load_key(auxiliary_bat)
#         prim_gen_key = self.get_gen_key(primary_bat)
#         prim_load_key = self.get_load_key(primary_bat)

#         # GET data from keys
#         prim_gen_data: list[float] = self.plx.get_key_data(prim_gen_key)
#         aux_gen_data: list[float] = self.plx.get_key_data(aux_gen_key)
#         prim_load_data: list[float] = self.plx.get_key_data(prim_load_key)
#         aux_load_data: list[float] = self.plx.get_key_data(aux_load_key)

#         assert len(prim_gen_data) == len(aux_gen_data), "ERROR: primary data and auxiliary data with different length"
#         assert len(prim_load_data) == len(aux_load_data), "ERROR: primary data and auxiliary data with different length"
#         assert len(prim_gen_data) == len(aux_load_data), "ERROR: len data does not match"

#         # new empty list to capture data
#         new_gen_values: list[TDataParams] = list()
#         new_load_values: list[TDataParams] = list()
#         aux_gen_params: list[AuxParams] = list()
#         aux_load_params: list[AuxParams] = list()

#         # para cada set de datos de generación y carga de baterías principales y auxiliares
#         # se calcula el nuevo valor restando la carga auxiliar a la generación principal y
#         # generación auxiliar de la carga principal
#         # usar neto de Gx-Lx y si es positivo usarlo en Gx y si es negativo en Lx
#         for index, (prim_gen, aux_gen, prim_load, aux_load) in enumerate(
#             zip(prim_gen_data, aux_gen_data, prim_load_data, aux_load_data)
#         ):
#             net_value = (prim_gen + aux_gen) - (prim_load + aux_load)
#             new_gen_val = net_value if net_value > 0 else 0
#             new_load_val = net_value if net_value < 0 else 0
#             period_id = index + 1
#             new_gen_values.append(TDataParams(new_gen_val, prim_gen_key.key_id, period_id))
#             new_load_values.append(TDataParams(new_load_val, prim_load_key.key_id, period_id))

#             aux_gen_params.append(
#                 AuxParams(auxiliary_bat.object_id, auxiliary_bat.name, "Generation", period_id, aux_gen)
#             )
#             aux_load_params.append(AuxParams(auxiliary_bat.object_id, auxiliary_bat.name, "Load", period_id, aux_load))
#             # logger.debug(
#             #     f"new_gen_data: ({prim_gen_key.key_id}, {period_id}, {new_gen_val}) -- prim: {prim_gen}, aux: {aux_load}"
#             # )

#         return ProcessResult(new_gen_values, new_load_values, aux_gen_params, aux_load_params)


def main() -> None:
    print("-------------------")
    print(" Post-Proceso BESS ")
    print("-------------------")

    start_time = time.perf_counter()
    parser = argparse.ArgumentParser()
    parser.add_argument("dir", help="Ruta a la carpeta de salida plexos, usar SOLUTION_0 generado por plexos", type=str)
    args = parser.parse_args()

    pcp_dir = DirConfig.from_dir(args.dir)
    logger = config_logger(pcp_dir.base_folder)
    logger.info(f"working on dir:  {pcp_dir.base_folder.name}")
    logger.info(f"working on file: {pcp_dir.zip_path.name}")
    logger.info(f"working on db:   {pcp_dir.accdb_path.name}")

    plx = ApiPlexos.from_zip(pcp_dir.zip_path)
    accdb = ApiAccdb.from_path(pcp_dir.accdb_path)
    bess_processor = BessProcess.from_plexos(plx)

    len_aux_bat = len([bat for bat in bess_processor.batteries.values() if bat.name.endswith("_AUX")])
    logger.info(f"total set of batteries: {len(bess_processor.batteries)}")
    logger.info(f"total set of aux batteries: {len_aux_bat}")

    accdb.create_aux_battery_table()

    for index, aux_bat in enumerate(bess_processor.iter_aux_batteries(), start=1):
        loop_start = time.perf_counter()
        prim_bat: TObject = bess_processor.get_primary_battery(aux_bat)
        logger.info(f"WORKING ON {index}/{len_aux_bat}: {prim_bat.name}(_AUX)")

        process_results = bess_processor.process_bess(prim_bat, aux_bat)
        # total_gen_values = len(process_results.new_gen_values)
        # logger.info(f"new_gen: process {total_gen_values} total values")
        # logger.info(f"new_load: process {len(process_results.new_load_values)} total values")
        accdb.insert_data(process_results.new_gen_values)
        accdb.insert_data(process_results.new_load_values)
        accdb.insert_data(process_results.aux_gen_new)
        accdb.insert_data(process_results.aux_load_new)
        accdb.insert_aux_batteries(process_results.aux_gen_data)
        accdb.insert_aux_batteries(process_results.aux_load_data)
        loop_elapsed = time.perf_counter() - loop_start
        logger.debug(f"loop time: {loop_elapsed:.1f} seconds")

    accdb.close()
    elapsed_time = time.perf_counter() - start_time
    logger.info(f"Proceso terminado en: {elapsed_time:.1f} seconds")
