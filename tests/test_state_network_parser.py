import networkx as nx
import numpy as np
import pytest

from mes.domain.base import Asset
from mes.domain.commodity_transformer import Inverter
from mes.domain.configuration import Units
from mes.domain.electrical import (
    PV,
    ElectricalBus,
    ElectricalGrid,
    ElectricalLoad,
    ElectricBattery,
)
from mes.network import MESNetwork
from mes.parser.state import StateNetworkParser
from mes.state_network import StateNetwork

from tests.networks.state_network_mes import (
    build_example_state_network_1_btm_2_solar_ors,
)

from tests.networks.state_network_nx import (
    build_example_5_node_state_network_nx_digraph,
    build_example_5_node_state_network_nx_graph,
)


def test_nx_graph_to_state_network():
    state_network_parser = StateNetworkParser()
    state_network: StateNetwork = state_network_parser.from_nx(
        graph=build_example_5_node_state_network_nx_digraph(),
        nodes_include_mes_objects=False,
        edges_include_mes_objects=False,
    )

    assert isinstance(state_network, StateNetwork)
    assert len(state_network.nodes) == 5
    assert len(state_network.connections) == 5


def test_state_network_to_nx_graph_to_state_network():
    state_network: StateNetwork = build_example_state_network_1_btm_2_solar_ors()

    graph = state_network.to_graph(
        nodes_include_mes_objects=True,
        attrs_to_keep=None,
        edges_include_mes_objects=True,
        edges_include_identifier=False,
    )

    state_network_parser = StateNetworkParser()
    state_network_output: StateNetwork = state_network_parser.from_nx(
        graph=graph,
        nodes_include_mes_objects=True,
        edges_include_mes_objects=True,
    )

    # Check that nodes in state_network and state_network_output are equivalent
    assert state_network.nodes == state_network_output.nodes

    # Check that connection port uids and assets in state_network and state_network_output are equivalent
    state_network_output_connection_ports: list[tuple[str, str]] = [
        (connection.p1.uid, connection.p2.uid) for connection in state_network_output.connections
    ]
    state_network_output_connection_nodes: list[tuple[str, str]] = [
        (connection.asset1.uid, connection.asset2.uid) for connection in state_network_output.connections
    ]
    for connection in state_network.connections:
        assert (
            connection.p1.uid,
            connection.p2.uid,
        ) in state_network_output_connection_ports

        assert (
            connection.asset1.uid,
            connection.asset2.uid,
        ) in state_network_output_connection_nodes


def test_undirected_nx_graph_to_state_network_raises_type_error():
    with pytest.raises(expected_exception=TypeError):
        state_network_parser = StateNetworkParser()
        state_network_parser.from_nx(build_example_5_node_state_network_nx_graph())


def test_nx_graph_to_state_network_to_mes_network():
    """Going to test a simple btm network with four states:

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
        5: ElectricBattery(
            name="battery",
            p_charge_max=(5, Units.W),
            capacity=(7, Units.Ah),
            dod_limit=0,
        ),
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
        "solar_battery": {
            "interventions": 2,
            "connectivity": solar_battery_connectivity,
        },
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
    state_network_parser = StateNetworkParser()
    state_network: StateNetwork = state_network_parser.from_nx(graph=test_digraph)

    # Check the state network is valid
    assert isinstance(state_network, StateNetwork)
    assert len(state_network.nodes) == 4
    assert len(state_network.connections) == 5

    # Define a dictionary to put all the MESNetworks
    mes_networks: dict[str, MESNetwork] = {}

    for state_node in state_network.nodes:
        mes_networks[state_node.name] = state_network_parser.state_node_to_mes_network(
            state_node=state_node,
            index_to_asset_map=index_to_asset_map,
        )

    def assert_mes_network_valid(
        mes_network: MESNetwork,
        n_nodes: int,
        n_connections: int,
        check_asset_types_in_nodes: list[type[Asset]] | None = None,
    ) -> None:
        # Check the mes_network is a MESNetwork
        assert isinstance(mes_network, MESNetwork)

        # Check the mes_network has the correct number of nodes and connections
        assert len(mes_network.nodes) == n_nodes
        assert len(mes_network.connections) == n_connections

        # Check a particular asset is present in the network
        if check_asset_types_in_nodes is not None:
            mes_network_from_state_node_types = [type(node) for node in mes_network.nodes]
            for asset_type in check_asset_types_in_nodes:
                assert asset_type in mes_network_from_state_node_types

    for name, mes_network in mes_networks.items():
        # Check name is in the list of valid mes_network names
        assert name in ["origin", "solar", "battery", "solar_battery"]

        match name:
            case "origin":
                assert_mes_network_valid(
                    mes_network=mes_network,
                    n_nodes=3,
                    n_connections=2,
                    check_asset_types_in_nodes=[
                        ElectricalGrid,
                        ElectricalBus,
                        ElectricalLoad,
                    ],
                )
            case "solar":
                assert_mes_network_valid(
                    mes_network=mes_network,
                    n_nodes=5,
                    n_connections=4,
                    check_asset_types_in_nodes=[
                        ElectricalGrid,
                        ElectricalBus,
                        ElectricalLoad,
                        PV,
                        Inverter,
                    ],
                )
            case "origin":
                assert_mes_network_valid(
                    mes_network=mes_network,
                    n_nodes=5,
                    n_connections=4,
                    check_asset_types_in_nodes=[
                        ElectricalGrid,
                        ElectricalBus,
                        ElectricalLoad,
                        ElectricBattery,
                        Inverter,
                    ],
                )
            case "origin":
                assert_mes_network_valid(
                    mes_network=mes_network,
                    n_nodes=6,
                    n_connections=5,
                    check_asset_types_in_nodes=[
                        ElectricalGrid,
                        ElectricalBus,
                        ElectricalLoad,
                        PV,
                        ElectricBattery,
                        Inverter,
                    ],
                )


def test_get_index_tuples_from_connectivity():
    index_tuples = StateNetworkParser._get_index_tuples_from_connectivity(connectivity=np.array([[0, 1], [1, 0]]))
    assert index_tuples == ((0, 1),)

    index_tuples = StateNetworkParser._get_index_tuples_from_connectivity(
        connectivity=np.array([[0, 1, 1], [1, 0, 0], [1, 0, 0]])
    )
    assert index_tuples == ((0, 1), (0, 2))


def test_get_index_tuples_from_connectivity_empty_array():

    # Check an empty 2-dimensional np.array returns an empty tuple of tuple
    index_tuples = StateNetworkParser._get_index_tuples_from_connectivity(connectivity=np.array([[]]))
    assert index_tuples == (())


def test_get_index_tuples_from_connectivity_not_2_dim_raises_error():

    # Check an 1-dimensional np.array raises an error
    with pytest.raises(Exception):
        StateNetworkParser._get_index_tuples_from_connectivity(connectivity=np.array([]))

    # Check an 3-dimensional np.array raises an error
    with pytest.raises(Exception):
        StateNetworkParser._get_index_tuples_from_connectivity(connectivity=np.array([[[]]]))
