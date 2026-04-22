from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple, Self
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import logging

logger = logging.getLogger("Post-Proceso BESS")

# XML_NAME: str = r"Model PRGdia_Full_Definitivo Solution.xml"
XML_NAME: str = r"Model PRGdia_Full_Definitivo_BAT_AUX_otraPROP Solution.xml"
BIN_NAME: str = r"t_data_0.BIN"
NAMESPACE: str = "{http://tempuri.org/SolutionDataSet.xsd}"


class MetadaData(NamedTuple):
    parent_name: str
    child_name: str
    collection: str
    property: str


class SolutionData(NamedTuple):
    values: array[float]
    period: array[int]


class QueryResult(NamedTuple):
    key_id: int
    metada: MetadaData
    data: SolutionData


class TObject(NamedTuple):
    object_id: int
    class_id: int
    name: str
    category_id: int
    description: str
    guid: str

    @classmethod
    def from_element(cls, element: ET.Element) -> Self:
        return cls(
            object_id=int(element.findtext("{*}object_id")),
            class_id=int(element.findtext("{*}class_id")),
            name=element.findtext("{*}name"),
            category_id=int(element.findtext("{*}category_id")),
            description=element.findtext("{*}description"),
            guid=element.findtext("{*}guid"),
        )


class TMembership(NamedTuple):
    membership_id: int
    parent_class_id: int
    parent_object_id: int
    collection_id: int
    child_class_id: int
    child_object_id: int

    @classmethod
    def from_element(cls, element: ET.Element) -> Self:
        return cls(
            membership_id=int(element.findtext("{*}membership_id")),
            parent_class_id=int(element.findtext("{*}parent_class_id")),
            parent_object_id=int(element.findtext("{*}parent_object_id")),
            collection_id=int(element.findtext("{*}collection_id")),
            child_class_id=int(element.findtext("{*}child_class_id")),
            child_object_id=int(element.findtext("{*}child_object_id")),
        )


class TProperty(NamedTuple):
    property_id: int
    collection_id: int
    name: str

    @classmethod
    def from_element(cls, element: ET.Element) -> Self:
        return cls(
            property_id=int(element.findtext("{*}property_id")),
            collection_id=int(element.findtext("{*}collection_id")),
            name=element.findtext("{*}name"),
        )


class TCollection(NamedTuple):
    collection_id: int
    parent_class_id: int
    child_class_id: int
    name: str
    # No se necesitan estos campos, por lo que quedan fuera
    # min_count: int | None
    # max_count: int | None
    # is_enabled: bool | None
    # is_one_to_many: bool | None
    # lang_id: int
    # description: str | None

    @classmethod
    def from_element(cls, element: ET.Element) -> Self:
        return cls(
            collection_id=int(element.findtext("{*}collection_id")),
            parent_class_id=int(element.findtext("{*}parent_class_id")),
            child_class_id=int(element.findtext("{*}child_class_id")),
            name=element.findtext("{*}name"),
            # min_count=element.findtext("{*}min_count"),
            # max_count=element.findtext("{*}max_count"),
            # is_enabled=element.findtext("{*}is_enabled"),
            # is_one_to_many=element.findtext("{*}is_one_to_many"),
            # lang_id=int(element.findtext("{*}lang_id")),
            # description=element.findtext("{*}description"),
        )


class TKey(NamedTuple):
    key_id: int
    membership_id: int
    phase_id: int
    property_id: int
    period_type_id: int

    @classmethod
    def from_element(cls, element: ET.Element) -> Self:
        return cls(
            key_id=int(element.findtext("{*}key_id")),
            membership_id=int(element.findtext("{*}membership_id")),
            phase_id=int(element.findtext("{*}phase_id")),
            property_id=int(element.findtext("{*}property_id")),
            period_type_id=int(element.findtext("{*}period_type_id")),
        )


class TKeyIndex(NamedTuple):
    key_id: int
    period_type_id: int
    position: int
    length: int
    period_offset: int

    @classmethod
    def from_element(cls, element: ET.Element) -> Self:
        return cls(
            key_id=int(element.findtext("{*}key_id")),
            period_type_id=int(element.findtext("{*}period_type_id")),
            position=int(element.findtext("{*}position")),
            length=int(element.findtext("{*}length")),
            period_offset=int(element.findtext("{*}period_offset")),
        )


class TPhase(NamedTuple):
    interval_id: int
    period_id: int

    @classmethod
    def from_element(cls, element: ET.Element) -> Self:
        return cls(interval_id=int(element.findtext("{*}interval_id")), period_id=int(element.findtext("{*}period_id")))


@dataclass
class ApiPlexos:
    xml: ET.Element
    bin: array[float]

    @classmethod
    def from_zip(cls, zip_path: Path) -> Self:
        assert zip_path.exists(), f"ERROR: file does not exists: {zip_path}"
        assert zip_path.suffix == ".zip", f"ERROR: file is not zipfile: {zip_path}"

        with ZipFile(zip_path) as zip_file:
            # procesando XML
            xml_name: str = zip_path.with_suffix(".xml").name
            with zip_file.open(xml_name, "r") as zip_xml:
                tree_xml: ET.ElementTree = ET.parse(zip_xml)
                xml_root: ET.Element = tree_xml.getroot()

            # procesando BIN
            # Se hace check % 8 dado que deberia ser un vector de doubles.
            zip_bin: bytes = zip_file.read(BIN_NAME, "rb")
            if len(zip_bin) % 8 != 0:
                raise ValueError(f"ERROR: bin file with wrong size: {len(zip_bin)}")

            arr: array[float] = array("d")
            arr.frombytes(zip_bin)

        return cls(xml=xml_root, bin=arr)

    def get_objects_by_class(self, class_name: str) -> dict[str, TObject]:
        element_class = self.xml.find(f".//{{*}}t_class[{{*}}name='{class_name}']")
        assert element_class is not None, f"ERROR: not valid class_name: {class_name}"

        class_id = element_class.findtext("{*}class_id")
        assert class_id is not None, "ERROR: cant find field class_id"

        element_list = self.xml.findall(f".//{{*}}t_object[{{*}}class_id='{class_id}']")
        assert len(element_list) > 0, f"ERROR: no object for class: {class_name}"
        return {row.findtext("{*}name"): TObject.from_element(row) for row in element_list}

    def get_collection(self, parent_class: str, child_class: str) -> TCollection:
        # GET Parent
        # Se debe rescatar el elemento parent en base a su clase
        # y con eso, se extrae su id
        parent_class_element = self.xml.find(f".//{{*}}t_class[{{*}}name='{parent_class}']")
        assert parent_class_element is not None, f"ERROR: not valid class_name: {parent_class}"
        parent_class_id = parent_class_element.findtext("{*}class_id")
        assert parent_class_id is not None, "ERROR: cant find field class_id"

        # GET Child
        # Se debe rescatar el elemento child en base a su clase
        # y con eso, se extrae el id
        child_class_element = self.xml.find(f".//{{*}}t_class[{{*}}name='{child_class}']")
        assert child_class_element is not None, f"ERROR: not valid class_name: {child_class}"
        child_class_id = child_class_element.findtext("{*}class_id")
        assert child_class_id is not None, "ERROR: cant find field class_id"

        search_xpath = (
            ".//{*}t_collection"
            # filtrar tabla t_collection en base al class_id de
            # los objetos padre e hijo
            f"[{{*}}parent_class_id='{parent_class_id}']"
            f"[{{*}}child_class_id='{child_class_id}']"
        )
        element_collection = self.xml.find(search_xpath)
        assert element_collection is not None, f"ERROR: no collection for parent {parent_class} and child {child_class}"

        return TCollection.from_element(element_collection)

    def get_object_membership(self, obj: TObject, coll: TCollection) -> TMembership:
        match obj.class_id:
            case coll.parent_class_id:
                search_xpath = (
                    ".//{*}t_membership"
                    # filtrar tabla t_membership en base al class_id de
                    # el objeto padre y una colección fija
                    f"[{{*}}collection_id='{coll.collection_id}']"
                    f"[{{*}}parent_object_id='{obj.object_id}']"
                )
            case coll.child_class_id:
                search_xpath = (
                    ".//{*}t_membership"
                    # filtrar tabla t_membership en base al class_id de
                    # el objeto hijo y una colección dija
                    f"[{{*}}collection_id='{coll.collection_id}']"
                    f"[{{*}}child_object_id='{obj.object_id}']"
                )
            case _:
                search_xpath = None
        assert search_xpath is not None, f"ERROR: Object: {obj} has not membership forCollection: {coll}"

        membership_elements = self.xml.findall(search_xpath)
        mem = [TMembership.from_element(elem) for elem in membership_elements]
        assert len(mem) == 1, "ERROR: total memberships is more than 1"
        return mem[0]

    def get_property(self, coll: TCollection, prop_name: str) -> TProperty:
        search_xpath = (
            ".//{*}t_property"
            # filtrar tabla t_property en base al collection_id
            # y el nombre de la propiedad
            f"[{{*}}collection_id='{coll.collection_id}']"
            f"[{{*}}name='{prop_name}']"
        )
        prop_element = self.xml.findall(search_xpath)
        assert len(prop_element) == 1, f"ERROR: no property: {prop_name} for collection: {coll.name}"
        return TProperty.from_element(prop_element[0])

    def get_key(self, prop: TProperty, mem: TMembership, period_type_id: int = 0) -> TKey:
        search_xpath = (
            ".//{*}t_key"
            # filtrar tabla t_key en base al membership_id y
            # la property_id
            f"[{{*}}membership_id='{mem.membership_id}']"
            f"[{{*}}property_id='{prop.property_id}']"
            f"[{{*}}period_type_id='{period_type_id}']"
        )
        key_element = self.xml.findall(search_xpath)
        assert len(key_element) == 1, (
            f"ERROR: more than 1 key for property: {prop.property_id} and membership: {mem.membership_id}"
        )
        return TKey.from_element(key_element[0])

    def get_key_data(self, key: TKey) -> list[float]:
        search_xpath = (
            ".//{*}t_key_index"
            # filtrar tabla t_key_index en base a key_id
            f"[{{*}}key_id='{key.key_id}']"
        )
        key_index_element = self.xml.findall(search_xpath)
        assert len(key_index_element) == 1, f"ERROR: more than 1 key_index result for key: {key.key_id}"
        key_index = TKeyIndex.from_element(key_index_element[0])
        start = key_index.position // 8
        end = start + key_index.length
        data = self.bin[start:end]
        return data.tolist()

    def get_offset(self) -> int:
        search_xpath = ".//{*}t_phase_4"
        phase_element = self.xml.findall(search_xpath)
        period_list: list[int] = [int(elem.findtext("{*}period_id")) for elem in phase_element]
        offset: int = min(period_list) - 1
        return offset
