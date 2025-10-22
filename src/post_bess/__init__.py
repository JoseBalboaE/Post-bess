import argparse
import logging
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Self
import time

from post_bess.accdb import ApiAccdb
from post_bess.api_plexos import ApiPlexos, TObject
from post_bess.bess_logic import BessProcess


def config_logger(log_path: Path) -> logging.Logger:
    assert not log_path.exists(), f"ERROR: ya existe log: {log_path}"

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


def _resolve_input_dir(dir_str: str) -> Path:
    """
    Work around Windows codepage issues when receiving paths with accented characters
    from batch files saved without a compatible encoding.
    """
    path = Path(dir_str)
    if path.exists():
        return path

    if sys.platform.startswith("win"):
        for encoding in ("cp850", "cp437", "latin-1"):
            try:
                fixed = dir_str.encode(encoding).decode("utf-8")
            except UnicodeDecodeError:
                continue
            if fixed == dir_str:
                continue
            fixed_path = Path(fixed)
            if fixed_path.exists():
                print(f"Ajustando ruta a: {fixed_path}")
                return fixed_path

    return path


@dataclass
class DirConfig:
    base_folder: Path
    zip_path: Path
    accdb_path: Path
    log_path: Path

    @classmethod
    def from_dir(cls, dir_str: str) -> Self:
        """
        Creación de la clase que maneja los paths en base al string de entrada del código.
        Si se necesita mantener una structura distinta hay que modificar este código.
        """
        path: Path = _resolve_input_dir(dir_str)
        assert path.exists(), f"ERROR: directory does not exists: {dir_str}"
        zip_path = (path / path.name).with_suffix(".zip")
        assert zip_path.is_file(), f"ERROR: path is not file: {zip_path}"
        accdb_path = (path / path.name).with_suffix(".accdb")
        assert accdb_path.is_file(), f"ERROR: path is not file: {accdb_path}"

        log_dir = path / "PostBESS"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "post_bess.log"
        log_path.unlink(missing_ok=True)
        return cls(base_folder=path, zip_path=zip_path, accdb_path=accdb_path, log_path=log_path)


def main() -> None:
    print("-------------------")
    print(" Post-Proceso BESS ")
    print("-------------------")

    start_time = time.perf_counter()
    parser = argparse.ArgumentParser()
    parser.add_argument("dir", help="Ruta a la carpeta de salida plexos, usar SOLUTION_0 generado por plexos", type=str)
    args = parser.parse_args()

    pcp_dir = DirConfig.from_dir(args.dir)
    logger = config_logger(pcp_dir.log_path)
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
