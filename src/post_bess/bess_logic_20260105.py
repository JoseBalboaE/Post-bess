from dataclasses import dataclass
from typing import Self
from collections.abc import Iterator
import logging
import time

from post_bess.accdb import TDataParams, AuxParams
from post_bess.api_plexos import ApiPlexos, TCollection, TProperty, TObject, TKey

logger = logging.getLogger("Post-Proceso BESS")


@dataclass
class ProcessResult:
    """
    Estructura de salida de datos del proceso
    """

    new_gen_values: TDataParams
    new_load_values: TDataParams
    aux_gen_new: TDataParams
    aux_load_new: TDataParams
    aux_gen_data: AuxParams
    aux_load_data: AuxParams


@dataclass
class BessProcess:
    """
    Clase que agrupa la lógica de negocio del proceso
    """

    plx: ApiPlexos
    battery_collection: TCollection
    gen_property: TProperty
    load_property: TProperty
    batteries: dict[str, TObject]

    @classmethod
    def from_plexos(cls, plx: ApiPlexos) -> Self:
        start = time.perf_counter()
        logger.debug("------------------------------------")
        logger.debug("BESS LOGIC -- INIT BessProcess class")
        c_systembatteries = plx.get_collection("System", "Battery")
        logger.debug(f"BESS LOGIC -- collection:    {c_systembatteries}")

        p_gen = plx.get_property(c_systembatteries, "Generation")
        logger.debug(f"BESS LOGIC -- property_gen:  {p_gen}")

        p_load = plx.get_property(c_systembatteries, "Load")
        logger.debug(f"BESS LOGIC -- property_load: {p_load}")

        batteries = plx.get_objects_by_class("Battery")
        end = time.perf_counter() - start
        logger.debug(f"BESS LOGIC -- batteries: {[bat for bat in batteries.keys()]}")
        logger.debug(f"BESS LOGIC -- elaspsed time: {end:.1f} seconds")
        logger.debug("BESS LOGIC -- END BessProcess class")
        logger.debug("------------------------------------")
        return cls(
            plx=plx,
            battery_collection=c_systembatteries,
            gen_property=p_gen,
            load_property=p_load,
            batteries=batteries,
        )

    def iter_aux_batteries(self) -> Iterator[TObject]:
        for bat_name, bat_obj in self.batteries.items():
            if bat_name.endswith("_AUX"):
                yield bat_obj

    def get_primary_battery(self, aux_bat: TObject) -> TObject:
        prim_bat_name = aux_bat.name[:-4]
        return self.batteries[prim_bat_name]

    def get_gen_key(self, bat: TObject) -> TKey:
        membership = self.plx.get_object_membership(bat, self.battery_collection)
        logger.debug(f"BESS LOGIC -- generation membership for {bat.name}: {membership}")

        gen_key = self.plx.get_key(self.gen_property, membership)
        logger.debug(f"BESS LOGIC -- generation key for {bat.name}: {gen_key}")
        return gen_key

    def get_load_key(self, bat: TObject) -> TKey:
        membership = self.plx.get_object_membership(bat, self.battery_collection)
        logger.debug(f"BESS LOGIC -- load membership for {bat.name}: {membership}")

        load_key = self.plx.get_key(self.load_property, membership)
        logger.debug(f"BESS LOGIC -- load key for {bat.name}: {load_key}")
        return load_key

    def process_bess(self, primary_bat: TObject, auxiliary_bat: TObject) -> ProcessResult:
        """
        Función con la lógica de cálculo.
        1. Para cada objecto batería se extrae si llave de generación y carga
        2. para cada llave de generación y carga se extraen sus datos (vector)
        3. Para cada set de datos gen-load-prim-aux se realiza el siguiente calculo:
        3.1 neto = (gen_prim + gen_aux) - (load_prim + load_aux)
        3.2 si neto > 0 => gen = neto y load = 0
        3.3 si neto < 0 => gen = 0 y load = -neto
        3.4 si neto = 0 => gen = 0 y load = 0
        4. Actualizan datos de bateria primario con gen y load nuevos
        5. Actualizan datos de bateria auxiliar con gen y load en 0
        6. Guardan datos de batería auxiliar gen y load originales en nueva tabla "aux_batteries"
        7. Returno estructura con los puntos 4 a 6
        """
        start = time.perf_counter()
        logger.debug("------------------------------------")
        logger.debug("BESS LOGIC -- INIT process_bess function")
        logger.debug(f"BESS LOGIC -- primary bat:   {primary_bat}")
        logger.debug(f"BESS LOGIC -- auxiliary bat: {auxiliary_bat}")

        # GET key from objects
        aux_gen_key = self.get_gen_key(auxiliary_bat)
        aux_load_key = self.get_load_key(auxiliary_bat)
        prim_gen_key = self.get_gen_key(primary_bat)
        prim_load_key = self.get_load_key(primary_bat)
        end_keys = time.perf_counter()
        logger.debug(f"BESS LOGIC -- elapsed time for getting keys: {end_keys - start:.1f} seconds")

        # GET data from keys
        prim_gen_data, prim_gen_first = self.plx.get_key_data(prim_gen_key)
        aux_gen_data, aux_gen_first = self.plx.get_key_data(aux_gen_key)
        prim_load_data, prim_load_first = self.plx.get_key_data(prim_load_key)
        aux_load_data, aux_load_first = self.plx.get_key_data(aux_load_key)
        end_data = time.perf_counter()
        logger.debug(f"BESS LOGIC -- elapsed time for getting data: {end_data - end_keys:.1f} seconds")

        def build_period_map(data: list[float], first: int) -> dict[int, float]:
            return {first + idx: val for idx, val in enumerate(data)}

        prim_gen_map = build_period_map(prim_gen_data, prim_gen_first)
        aux_gen_map = build_period_map(aux_gen_data, aux_gen_first)
        prim_load_map = build_period_map(prim_load_data, prim_load_first)
        aux_load_map = build_period_map(aux_load_data, aux_load_first)

        period_ids = sorted(prim_gen_map.keys())

        # Si los periodos no calzan entre claves, se sigue usando los de gen primaria,
        # pero se deja registro para diagnóstico.
        expected_set = set(period_ids)
        for name, pset in {
            "aux_gen": set(aux_gen_map.keys()),
            "prim_load": set(prim_load_map.keys()),
            "aux_load": set(aux_load_map.keys()),
        }.items():
            if pset != expected_set:
                logger.warning(
                    "BESS LOGIC -- period_id mismatch for %s (prim_gen range: %s-%s, %s range: %s-%s)",
                    name,
                    min(period_ids),
                    max(period_ids),
                    name,
                    min(pset) if pset else None,
                    max(pset) if pset else None,
                )

        # new empty list to capture data
        new_gen_values: list[TDataParams] = list()
        new_load_values: list[TDataParams] = list()
        aux_gen_new: list[TDataParams] = list()
        aux_load_new: list[TDataParams] = list()
        aux_gen_params: list[AuxParams] = list()
        aux_load_params: list[AuxParams] = list()

        # para cada set de datos de generación y carga de baterías principales y auxiliares
        # se calcula el nuevo valor restando la carga auxiliar a la generación principal y
        # generación auxiliar de la carga principal
        # usar neto de Gx-Lx y si es positivo usarlo en Gx y si es negativo en Lx
        logger.debug("BESS LOGIC -- loop start")
        start_loop = time.perf_counter()
        for period_id in period_ids:
            prim_gen = prim_gen_map.get(period_id, 0.0)
            aux_gen = aux_gen_map.get(period_id, 0.0)
            prim_load = prim_load_map.get(period_id, 0.0)
            aux_load = aux_load_map.get(period_id, 0.0)

            net_value = (prim_gen + aux_gen) - (prim_load + aux_load)
            new_gen_val = net_value if net_value > 0 else 0
            new_load_val = -net_value if net_value < 0 else 0
            new_gen_values.append(TDataParams(new_gen_val, prim_gen_key.key_id, period_id))
            new_load_values.append(TDataParams(new_load_val, prim_load_key.key_id, period_id))
            aux_gen_new.append(TDataParams(0.0, aux_gen_key.key_id, period_id))
            aux_load_new.append(TDataParams(0.0, aux_load_key.key_id, period_id))

            aux_gen_params.append(
                AuxParams(auxiliary_bat.object_id, auxiliary_bat.name, "Generation", period_id, aux_gen)
            )
            aux_load_params.append(AuxParams(auxiliary_bat.object_id, auxiliary_bat.name, "Load", period_id, aux_load))

        end_loop = time.perf_counter()
        logger.debug(f"BESS LOGIC -- loop end: {end_loop - start_loop:.1f} seconds")
        logger.debug("------------------------------------")
        return ProcessResult(
            new_gen_values, new_load_values, aux_gen_new, aux_load_new, aux_gen_params, aux_load_params
        )
