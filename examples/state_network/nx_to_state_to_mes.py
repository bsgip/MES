import networkx as nx
import numpy as np

from mes.domain.commodity_transformer import Inverter

# import mes.graph_utils.graph
from mes.domain.configuration import Units
from mes.domain.electrical import PV, ElectricalBus, ElectricalGrid, ElectricalLoad, ElectricBattery
from mes.parser.state import StateNetworkParser
from mes.plotting_config import colorscales

""" Going to test a simple btm network with four states:

Grid  Grid                  Grid           Grid
|     |                     |              |
Bus   Bus--Inverter--Solar  Bus--Inverter  Bus--Inverter--Solar
|     |                     |     |        |     |
Load, Load                , Load Battery , Load Battery
"""

index_to_asset_map = {
    0: ElectricalGrid(name="grid"),
    1: ElectricalBus(name="bus"),
    2: ElectricalLoad(name="load"),
    3: Inverter(name="inverter"),
    4: PV(name="pv", p_max=(5, Units.W)),
    5: ElectricBattery(name="battery", p_charge_max=(5, Units.W), capacity=(7, Units.Ah), dod_limit=0),
}

# The adjacency matrix of the origin (base) configuration state
origin_connectivity = np.array(
    [
        [0, 1, 0, 0, 0, 0],
        [1, 0, 1, 0, 0, 0],
        [0, 1, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0],
    ]
)

# The adjacency matrix of the origin (base) + solar configuration state
solar_connectivity = np.array(
    [
        [0, 1, 0, 0, 0, 0],
        [1, 0, 1, 1, 0, 0],
        [0, 1, 0, 0, 0, 0],
        [0, 1, 0, 0, 1, 0],
        [0, 0, 0, 1, 0, 0],
        [0, 0, 0, 0, 0, 0],
    ]
)

# The adjacency matrix of the origin (base) + battery configuration state
battery_connectivity = np.array(
    [
        [0, 1, 0, 0, 0, 0],
        [1, 0, 1, 1, 0, 0],
        [0, 1, 0, 0, 0, 0],
        [0, 1, 0, 0, 0, 1],
        [0, 0, 0, 0, 0, 0],
        [0, 0, 0, 1, 0, 0],
    ]
)

# The adjacency matrix of the origin (base) + solar + battery configuration state
solar_battery_connectivity = np.array(
    [
        [0, 1, 0, 0, 0, 0],
        [1, 0, 1, 1, 0, 0],
        [0, 1, 0, 0, 0, 0],
        [0, 1, 0, 0, 1, 1],
        [0, 0, 0, 1, 0, 0],
        [0, 0, 0, 1, 0, 0],
    ]
)

nx_nodes = {
    "origin": {"interventions": 0, "connectivity": origin_connectivity},
    "solar": {"interventions": 1, "connectivity": solar_connectivity},
    "battery": {"interventions": 1, "connectivity": battery_connectivity},
    "solar_battery": {"interventions": 2, "connectivity": solar_battery_connectivity},
}

nx_connections = [
    ("origin", "solar"),
    ("origin", "battery"),
    ("origin", "solar_battery"),
    ("solar", "solar_battery"),
    ("battery", "solar_battery"),
]

# build the networkx graph
test_digraph = nx.DiGraph()
test_digraph.add_nodes_from((nx_node_name, nx_node_dict) for nx_node_name, nx_node_dict in nx_nodes.items())
test_digraph.add_edges_from(nx_connections)

# Build the StateNetwork from the networkx graph
state_network = StateNetworkParser.from_nx(test_digraph)

state_network.plot_network_topology(layout="default", colorscale=colorscales["roygb"])
state_network.plot_network_topology(layout="energy", colorscale=colorscales["roygb"], is_3d_plot=True)
for state_node in state_network.nodes:
    StateNetworkParser.state_node_to_mes_network(
        state_node=state_node,
        index_to_asset_map=index_to_asset_map,
    ).plot_network_topology()
