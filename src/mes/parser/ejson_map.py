from typing import Callable, Dict, List, Set, Tuple, Union

from mes.domain.base import Asset
from mes.domain.configuration import Commodity, Phase, Units, VectorGroup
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


def _get_phases_from_connections(data: dict) -> Union[List[Phase], None]:
    """Return the intersection of phases from connections from the data dict of an ejson node.

    Return None if there are no phases in common

    Args:
        data: The extra data dictionary in the ejson objects.

    Returns:
        phases: A list of Phase enums
    """

    # Find all the phases
    connection_phases: Dict["str", Set] = dict()
    for connection in data["cons"]:
        if ("node" in connection) and ("phs" in connection):
            connection_phases[connection["node"]] = set(Phase(phase) for phase in connection["phs"])

    # Compare phases
    phases = list(set.intersection(*connection_phases.values()))

    return phases


def _assign_phases_from_connections_phases(mes_asset: Asset, data: dict) -> Asset:
    """If there is no phase information for an ejson node, check its connection information for viable phases.

    Assign None if there is no phase information in the connections.

    Args:
        mes_asset: The MES Asset to assign the phases to
        data: The ejson node to check connections for phase information

    Returns:
        mes_asset: The MES Asset to assign phases to
    """

    # If phases is None, check connections to see if there is usable phase information in there
    if mes_asset.phases == {Phase.UNKNOWN}:
        phases = _get_phases_from_connections(data)

        if len(phases) > 0:
            mes_asset.phases = phases

    return mes_asset


def ejson_node_to_mes_electrical_bus(name: str, data: dict) -> Tuple[Asset, List[Tuple[str, str]]]:
    """Translates an ejson node to a mes ElectricalBus object and its connections

    Args:
        name: name of the node
        data: The dictionary of extra data to be unpacked

    Returns:
        node: Asset

    """
    # Instantiate a MES Asset object
    mes_asset = ElectricalBus(
        name=name,
        commodity=Commodity.AC,
        phases={Phase(phase) for phase in data["phs"]} if "phs" in data else {Phase.UNKNOWN},
        tags=data["user_data"] if "user_data" in data else None,
    )

    # If mes_asset.phases is None, check connections to see if there is usable phase information in there
    mes_asset = _assign_phases_from_connections_phases(mes_asset, data)

    # Get connection objects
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
    # Instantiate a MES Asset object
    mes_asset = ElectricalLoad(
        name=name,
        commodity=Commodity.AC,
        phases={Phase(phase) for phase in data["phs"]} if "phs" in data else {Phase.UNKNOWN},
        s_nominal=(ComplexTuple(data["s_nom"][0][0], data["s_nom"][0][1]), Units.W) if "s_nom" in data else None,
        tags=data["user_data"] if "user_data" in data else None,
    )

    # If mes_asset.phases is None, check connections to see if there is usable phase information in there
    mes_asset = _assign_phases_from_connections_phases(mes_asset, data)

    # Get connection objects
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

    # Instantiate a MES Asset object
    mes_asset = ElectricalLine(
        name=name,
        commodity=Commodity.AC,
        phases={Phase(phase) for phase in data["phs"]} if "phs" in data else {Phase.UNKNOWN},
        length=(data["length"], Units.M) if "length" in data else None,
        s_nominal=(ComplexTuple(data["s_nom"][0][0], data["s_nom"][0][1]), Units.W) if "s_nom" in data else None,
        tags=data["user_data"] if "user_data" in data else None,
    )

    # If mes_asset.phases is None, check connections to see if there is usable phase information in there
    mes_asset = _assign_phases_from_connections_phases(mes_asset, data)

    # Get connection objects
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
    # Instantiate a MES Asset object
    mes_asset = ElectricalGrid(
        name=name,
        commodity=Commodity.AC,
        phases={Phase(phase) for phase in data["phs"]} if "phs" in data else {Phase.UNKNOWN},
        v_setpoint=(data["v_setpoint"], Units.V) if "v_setpoint" in data else None,
        tags=data["user_data"] if "user_data" in data else None,
    )

    # If mes_asset.phases is None, check connections to see if there is usable phase information in there
    mes_asset = _assign_phases_from_connections_phases(mes_asset, data)

    # Get connection objects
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
    # Instantiate a MES Asset object
    mes_asset = PowerTransformer(
        name=name,
        commodity=Commodity.AC,
        phases={Phase(phase) for phase in data["phs"]} if "phs" in data else {Phase.UNKNOWN},
        s_max=(ComplexTuple(data["s_max"], 0), Units.W),
        v_nom=((data["v_winding_base"][0], data["v_winding_base"][1]), Units.V),
        vector_group=VectorGroup(data["vector_group"]) if "vector_group" in data else None,
        tags=data["user_data"] if "user_data" in data else None,
    )

    # If mes_asset.phases is None, check connections to see if there is usable phase information in there
    mes_asset = _assign_phases_from_connections_phases(mes_asset, data)

    # Get connection objects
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
