import pandas as pd


from typing import Callable, Dict, List, Tuple

from mes.custom_types import NetworkBuilderConnection, FirmInputFiles
from mes.domain.base import Asset
from mes.domain.configuration import Commodity, Phase, Units, VectorGroup
from mes.domain.custom_types import ComplexTuple
from mes.domain.electrical import ElectricalBus, ElectricalGrid, ElectricalLine, ElectricalLoad, PowerTransformer


firm_to_mes_object_map: Dict[str, Asset] = {
    "node": ElectricalBus,
    # "load": ElectricalLoad,
    "line": ElectricalLine,
    # "infeeder": ElectricalGrid,
    # "transformer": PowerTransformer,
    # "inverter": ejson_inverter_to_mes_inverter,
    # "solar": ejson_solar_to_mes_PV,
    # "battery": ejson_battery_to_mes_electricbattery,
    # "ev_charger": ejson_ev_charger_to_mes_ev,
    # "smart_hot_water": ejson_smart_hot_water_to_mes_electricbattery,
}

def _get_firm_connections(name: str, data: dict) -> list[tuple[str, str]]:
    """

    Args:
        name:
        data:

    Returns:

    """

    # Check connections exist in data
    if "connections" not in data:
        return []

    return [(name, connection) for connection in data["connections"]]


def get_firm_node_data(df: pd.DataFrame) -> dict[str, dict]:
    # Drop rows if node_start or node_end are nan
    df = df[~(df["node_start"].isna() | df["node_end"].isna())]

    # Make sure data is unique on name, node_start and node_end
    df = df.drop_duplicates(subset=["name", "node_start", "node_end"])

    # Get electrical bus names
    electrical_bus_names = list(set(df["node_start"].to_list() + df["node_end"].to_list()))

    # There is no data for the nodes so return an empty data dictionary
    return {name: {} for name in electrical_bus_names}


def get_firm_line_data(df: pd.DataFrame) -> dict[str, dict]:
    # Drop rows if node_start or node_end are nan
    df = df[~(df["node_start"].isna() | df["node_end"].isna())]

    # Make sure data is unique on name, node_start and node_end
    df = df.drop_duplicates(subset=["name", "node_start", "node_end"])

    # Get electrical line names
    electrical_line_names = list(set(df["name"].to_list()))

    firm_asset_data = {}

    for name in electrical_line_names:
        data = dict()
        data["connections"] = []

        # Get the electrical buses that the electrical lines are connected to
        node_start = df.loc[df["name"] == name, "node_start"].values
        node_end = df.loc[df["name"] == name, "node_end"].values

        # Check there's only one values in node_start and node_end
        if (len(node_start) != 1) or (len(node_end) != 1):
            raise ValueError(f"Electrical line name: {name} has ambiguous connections.")

        # Create the connections from the electrical line to the respective electrical buses
        data["connections"].append(node_start[0])
        data["connections"].append(node_end[0])

        # Get the maximum power allowed through this line
        p_max = df.loc[df["name"] == name, "initial_capacity"].values

        if len(p_max) != 1:
            raise ValueError(f"Electrical line initial_capacity/p_max: {p_max} is ambiguous.")

        data["p_max"] = p_max[0]

        firm_asset_data[name] = data

    return firm_asset_data


def firm_node_to_mes_electrical_bus(name: str, data: dict | None) -> Tuple[Asset, List[Tuple[str, str]]]:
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
     )

    # Get connection objects - everything is connected to the electrical bus, so specify all connections in other
    # object parsing
    asset_connections = []

    return mes_asset, asset_connections


def firm_line_to_mes_electrical_line(name: str, data: dict) -> Tuple[Asset, List[Tuple[str, str]]]:
    """Translates an ejson line to a mes ElectricalLine object and its connections

    Args:
        name: name of the node
        data: The dictionary of extra data to be unpacked

    Returns:
        node: Asset

    """

    # Instantiate a MES Asset object
    print(data)
    mes_asset = ElectricalLine(
        name=name,
        commodity=Commodity.AC,
        length=(data["length"], Units.M) if "length" in data else None,
        p_max=(data["p_max"], Units.W) if "p_max" in data else None,
    )

    # Get connection objects
    asset_connections = _get_firm_connections(name, data)

    return mes_asset, asset_connections


def get_firm_data(firm_input_files: FirmInputFiles) -> dict[str, dict]:

    nodes_and_lines_df = pd.read_csv(firm_input_files.lines)

    firm_data_by_type = dict()
    firm_data_by_type["node"] = get_firm_node_data(df=nodes_and_lines_df)
    firm_data_by_type["line"] = get_firm_line_data(df=nodes_and_lines_df)

    return firm_data_by_type


def firm_node_to_mes_node(
        firm_data_by_type: dict[str, dict[str, dict]]
) -> tuple[list[Asset], List[Tuple[str, str]]]:

    mes_assets = []
    connections = []

    for type_name, type_data in firm_data_by_type.items():
        for name, data in type_data.items():
            mes_asset, asset_connections = firm_to_mes_object_function_map[type_name](name=name, data=data)
            mes_assets.append(mes_asset)
            connections.extend(asset_connections)

    return mes_assets, connections


def firm_connection_to_mes_connection(
        mes_assets: list[Asset],
        connections: list[Tuple[str, str]]
) -> list[NetworkBuilderConnection]:

    # First make a dictionary for the mes_assets by name
    asset_name_to_asset = dict()
    for asset in mes_assets:
        asset_name_to_asset[asset.name] = asset

    network_builder_connections = []

    for connection in connections:
        network_builder_connections.append((asset_name_to_asset[connection[0]], asset_name_to_asset[connection[1]]))

    return network_builder_connections


firm_to_mes_object_function_map: Dict[str, Callable] = {
    "node": firm_node_to_mes_electrical_bus,
    # "load": ejson_load_to_mes_electrical_load,
    "line": firm_line_to_mes_electrical_line,
    # "infeeder": ejson_infeeder_to_mes_electrical_grid,
    # "transformer": ejson_transformer_to_mes_power_transformer,
    # "inverter": ejson_inverter_to_mes_inverter,
    # "solar": ejson_solar_to_mes_PV,
    # "battery": ejson_battery_to_mes_electricbattery,
    # "ev_charger": ejson_ev_charger_to_mes_ev,
    # "smart_hot_water": ejson_smart_hot_water_to_mes_electricbattery,
}
