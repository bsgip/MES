
from typing import Callable, Dict, List, Tuple

from mes.domain.base import Asset
from mes.domain.configuration import Commodity, Units, VectorGroup
from mes.domain.custom_types import ComplexTuple
from mes.domain.electrical import ElectricalBus, ElectricalGrid, ElectricalLine, ElectricalLoad, PowerTransformer

ejson_to_mes_object_map: Dict[str, Asset] = {
    "node": ElectricalBus,
    "load": ElectricalLoad,
    "line": ElectricalLine,
    "infeeder": ElectricalGrid,
    "transformer": PowerTransformer,
    # "inverter": ejson_inverter_to_mes_inverter,
    # "solar": ejson_solar_to_mes_PV,
    # "battery": ejson_battery_to_mes_electricbattery,
    # "ev_charger": ejson_ev_charger_to_mes_ev,
    # "smart_hot_water": ejson_smart_hot_water_to_mes_electricbattery,
}


def _get_ejson_obj_connections(name, data: dict) -> List[Tuple[str, str]]:
    """Takes an ejson asset data dictionary and returns the connections as a list of tuples

    Args:
        name: name of the ejson asset
        data: data dictionary of the ejson asset

    Returns:
        List of tuple of the names of the asset and the asset it is connected to.
    """

    asset_connections = list()

    # Check connections exist in data
    if "cons" in data:
        for connection in data["cons"]:
            asset_connections.append((name, connection["node"]))

    return asset_connections


def ejson_node_to_mes_electrical_bus(name: str, data: dict) -> Tuple[Asset, List[Tuple[str, str]]]:
    """Translates an ejson node to a mes ElectricalBus object and its connections

    Args:
        name: name of the node
        data: The dictionary of extra data to be unpacked

    Returns:
        node: Asset

    """
    mes_asset = ElectricalBus(
        name=name,
        commodity=Commodity.AC,
    )

    asset_connections = _get_ejson_obj_connections(name, data)

    return mes_asset, asset_connections


def ejson_load_to_mes_electrical_load(name: str, data: dict) -> Tuple[Asset, List[Tuple[str, str]]]:
    """Translates an ejson load to a mes ElectricalLoad object and its connections

    Args:
        name: name of the node
        data: The dictionary of extra data to be unpacked

    Returns:
        node: Asset

    """
    mes_asset = ElectricalLoad(
        name=name,
        commodity=Commodity.AC,
        s_nominal=(ComplexTuple(data["s_nom"][0][0], data["s_nom"][0][1]), Units.W) if "s_nom" in data else None,
    )

    asset_connections = _get_ejson_obj_connections(name, data)

    return mes_asset, asset_connections


def ejson_line_to_mes_electrical_line(name: str, data: dict) -> Tuple[Asset, List[Tuple[str, str]]]:
    """Translates an ejson line to a mes ElectricalLine object and its connections

    Args:
        name: name of the node
        data: The dictionary of extra data to be unpacked

    Returns:
        node: Asset

    """

    mes_asset = ElectricalLine(
        name=name,
        commodity=Commodity.AC,
        length=(data["length"], Units.M) if "length" in data else None,
        s_nominal=(ComplexTuple(data["s_nom"][0][0], data["s_nom"][0][1]), Units.W) if "s_nom" in data else None,
    )

    asset_connections = _get_ejson_obj_connections(name, data)

    return mes_asset, asset_connections


def ejson_infeeder_to_mes_electrical_grid(name: str, data: dict) -> Tuple[Asset, List[Tuple[str, str]]]:
    """Translates an ejson line to a mes ElectricalLine object and its connections

    Args:
        name: name of the node
        data: The dictionary of extra data to be unpacked

    Returns:
        node: Asset

    """

    mes_asset = ElectricalGrid(
        name=name,
        commodity=Commodity.AC,
        v_setpoint=(data["v_setpoint"], Units.V) if "v_setpoint" in data else None,
    )

    asset_connections = _get_ejson_obj_connections(name, data)

    return mes_asset, asset_connections


def ejson_transformer_to_mes_power_transformer(name: str, data: dict) -> Tuple[Asset, List[Tuple[str, str]]]:
    """Translates an ejson line to a mes ElectricalLine object and its connections

    Args:
        name: name of the node
        data: The dictionary of extra data to be unpacked

    Returns:
        node: Asset

    TODO: Add number of windings and winding ratios to fields.
    """

    mes_asset = PowerTransformer(
        name=name,
        commodity=Commodity.AC,
        s_max=(ComplexTuple(data["s_max"], 0), Units.W),
        v_nom=((data["v_winding_base"][0], data["v_winding_base"][1]), Units.V),
        vector_group=VectorGroup(data["vector_group"]) if "vector_group" in data else None,
    )

    asset_connections = _get_ejson_obj_connections(name, data)

    return mes_asset, asset_connections


ejson_to_mes_object_function_map: Dict[str, Callable] = {
    "node": ejson_node_to_mes_electrical_bus,
    "load": ejson_load_to_mes_electrical_load,
    "line": ejson_line_to_mes_electrical_line,
    "infeeder": ejson_infeeder_to_mes_electrical_grid,
    "transformer": ejson_transformer_to_mes_power_transformer,
    # "inverter": ejson_inverter_to_mes_inverter,
    # "solar": ejson_solar_to_mes_PV,
    # "battery": ejson_battery_to_mes_electricbattery,
    # "ev_charger": ejson_ev_charger_to_mes_ev,
    # "smart_hot_water": ejson_smart_hot_water_to_mes_electricbattery,
}
