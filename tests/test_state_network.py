import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

from mes.domain.configuration import EVChargeMode, PortFlow
from mes.domain.electrical import EV, ElectricalBus, ElectricalGrid, ElectricalLoad
from mes.domain.state import StateConnection, StateNode, StatePort
from mes.graph_utils import graph
from mes.network import MESNetwork, MESNetworkBuilder
from mes.state_network import StateNetwork, StateNetworkBuilder


def test_state_network_with_no_transformations():
    """Build a state network with 2 connection points where an EV can attach to either, but not both concurrently.

    This test is design to validate the construction and instantiation of state network objects, not including
    transformations. It does not use a StateNetworkBuilder.

    Returns:
        None

    """

    # Define electrical network nodes
    grid = ElectricalGrid(name="grid")
    cp1 = ElectricalBus(name="cp1")
    load1 = ElectricalLoad(name="load1")
    cp2 = ElectricalBus(name="cp2")
    load2 = ElectricalLoad(name="load2")
    ev = EV(name="ev")

    # Place all the electrical nodes in a list for convenience
    nodes = [grid, cp1, load1, cp2, load2, ev]

    # Define electrical network connections
    m0_connections = [
        (grid, cp1),
        (cp1, load1),
        (grid, cp2),
        (cp2, load2),
    ]

    # Instantiate a MESNetworkBuilder
    builder = MESNetworkBuilder()

    # Create the 'base' electrical network with no connection to the EV. The prefix 'm' stands for MESNetwork. This
    # will be the basis of state 0.
    m0 = builder.build_network(nodes=nodes, connections=m0_connections, all_ports_must_have_connections=False)

    # Create the electrical network with the EV connected to connection point 1. This will be the basis of state 1.
    m1 = builder.build_network(
        nodes=nodes, connections=m0_connections + [(cp1, ev)], all_ports_must_have_connections=False
    )

    # Create the electrical network with the EV connected to connection point 2. This will be the basis of state 2.
    m2 = builder.build_network(
        nodes=nodes, connections=m0_connections + [(cp2, ev)], all_ports_must_have_connections=False
    )

    # Define the state ports for each state node in the state network. There will be two state ports per state node,
    # one per connection
    state_port_m0_to_m1 = StatePort(name="m0_to_m1")
    state_port_m0_to_m2 = StatePort(name="m0_to_m2")
    state_port_m1_to_m0 = StatePort(name="m1_to_m0")
    state_port_m1_to_m2 = StatePort(name="m1_to_m2")
    state_port_m2_to_m0 = StatePort(name="m2_to_m0")
    state_port_m2_to_m1 = StatePort(name="m2_to_m1")

    # Define the state nodes
    state_node_0 = StateNode(name="m0", network=m0, ports=[state_port_m0_to_m1, state_port_m0_to_m2])
    state_node_1 = StateNode(name="m1", network=m1, ports=[state_port_m1_to_m0, state_port_m1_to_m2])
    state_node_2 = StateNode(name="m2", network=m2, ports=[state_port_m2_to_m0, state_port_m2_to_m1])

    # Place all the state nodes in a list for convenience
    state_nodes = [state_node_0, state_node_1, state_node_2]

    # Define the connection between states 0 and state 1
    state_connection_0_to_1 = StateConnection(
        asset1=state_node_0,
        asset2=state_node_1,
        p1=state_port_m0_to_m1,
        p2=state_port_m1_to_m0,
    )

    # Define the connection between states 0 and state 2
    state_connection_0_to_2 = StateConnection(
        asset1=state_node_0,
        asset2=state_node_2,
        p1=state_port_m0_to_m2,
        p2=state_port_m2_to_m0,
    )

    # Define the connection between states 1 and state 2
    state_connection_1_to_2 = StateConnection(
        asset1=state_node_1,
        asset2=state_node_2,
        p1=state_port_m1_to_m2,
        p2=state_port_m2_to_m1,
    )

    # Place all the state connections in a list for convenience
    state_connections = [state_connection_0_to_1, state_connection_0_to_2, state_connection_1_to_2]

    # Define the state network using the state nodes and the state connections
    state_network = StateNetwork(
        nodes=state_nodes,
        connections=state_connections,
    )

    # --- State ports
    # Each port should have no transform associated with it by default if not built with a builder.
    for node in state_network.nodes:
        for port in node.ports:
            assert port.transform is None

    # --- State nodes
    # There should be three state nodes in the state network
    assert len(state_network.nodes) == 3

    # Check the type of each state connection and its associated state nodes and state ports.
    for node in state_network.nodes:
        assert isinstance(node, StateNode)

        # Each node should have two ports
        assert len(node.ports) == 2
        for port in node.ports:
            assert isinstance(port, StatePort)

        # Each node should have an electrical network associated with it
        assert isinstance(node.network, MESNetwork)

        # connectivity should be None for all nodes by default if builder is not used
        assert node.connectivity is None

        # is_origin for all nodes should be False by default if builder is not used
        assert not node.is_origin

    # --- State connections
    # There should be three state connections in the state network
    assert len(state_network.connections) == 3

    # Check the type of each state connection and its associated state nodes and state ports.
    for connection in state_network.connections:
        assert isinstance(connection, StateConnection)
        assert isinstance(connection.asset1, StateNode)
        assert isinstance(connection.asset2, StateNode)
        assert isinstance(connection.p1, StatePort)
        assert isinstance(connection.p2, StatePort)

    # --- State network
    # All state ports most be connected to a state connections, as this is the default when a builder is not used.
    assert state_network.all_ports_must_have_connections

    # Check state network ports_one_to_one is False, as this is the default when a builder is not used.
    assert not state_network.ports_one_to_one

    # Check origin state is not defined, as this is the default when a builder is not used.
    assert state_network.origin_state is None


def test_state_network_builder_1_ev_2_cp():
    """Build a state network with 2 connection points where an EV can attach to either, but not both concurrently.

    This test is designed to validate the StateNetworkBuilder.build_network functionality.

          load1
           |
    grid--cp1~~ev1
      |
     cp2~~ev1
      |
    load2

    TODO: This is currently treated as an infrastructure planning problem, not a dynamic asset problem. Once the
    TODO: capability is built to handle the latter, this example will need to be updated or replicated to test for this
    TODO: case.

    Returns:
        None

    """

    # Define electrical network nodes
    grid = ElectricalGrid(name="grid")
    cp1 = ElectricalBus(
        name="cp1",
        max_number_of_ports=3,
    )
    load1 = ElectricalLoad(name="load1")
    cp2 = ElectricalBus(name="cp2", max_number_of_ports=3)
    load2 = ElectricalLoad(name="load2")
    ev = EV(
        name="ev",
        max_number_of_ports=1,
    )

    # Place all the electrical nodes in a list for convenience
    nodes = [grid, cp1, load1, cp2, load2, ev]

    # Define electrical network connections
    m0_connections = [
        (grid, cp1),
        (cp1, load1),
        (grid, cp2),
        (cp2, load2),
    ]

    # Instantiate a MESNetworkBuilder
    builder = MESNetworkBuilder()

    # Create the network
    mes_network = builder.build_network(nodes=nodes, connections=m0_connections, all_ports_must_have_connections=False)

    # Instantiate a StateNetworkBuilder
    state_network_builder = StateNetworkBuilder()

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments={ev: [cp1, cp2]},
        generate_mes_networks_at_nodes=False,
    )

    # --- State ports
    # Each port should have a transform associated with it, if built using a StateNetworkBuilder
    for node in state_network.nodes:
        for port in node.ports:
            # TODO: port.transform should always be pd.DataFrame here, but I haven't added the functionality for
            # bidirectional transitions yet. Will need to add this in the future.
            assert isinstance(port.transform, pd.DataFrame | None)
            if isinstance(port.transform, pd.DataFrame):
                assert not port.transform.empty

    # --- State nodes
    # There should be three state nodes in the state network
    assert len(state_network.nodes) == 3

    # Check the type of each state connection and its associated state nodes and state ports.
    origin_nodes = 0

    for node in state_network.nodes:
        assert isinstance(node, StateNode)

        # Each node should have two ports
        assert len(node.ports) >= 1
        for port in node.ports:
            assert isinstance(port, StatePort)

        # Each node not should have an electrical network associated with it, except the origin node
        if node.is_origin:
            assert isinstance(node.network, MESNetwork)
        else:
            assert node.network is None

        # connectivity should be None for all nodes by default if builder is not used
        assert isinstance(node.connectivity, pd.DataFrame)
        assert not node.connectivity.empty

        # is_origin for all nodes should be False by default if builder is not used
        if node.is_origin:
            origin_nodes += 1

    assert origin_nodes == 1

    # --- State connections
    # There should be three state connections in the state network
    assert len(state_network.connections) == 2

    # Check the type of each state connection and its associated state nodes and state ports.
    for connection in state_network.connections:
        assert isinstance(connection, StateConnection)
        assert isinstance(connection.asset1, StateNode)
        assert isinstance(connection.asset2, StateNode)
        assert isinstance(connection.p1, StatePort)
        assert isinstance(connection.p2, StatePort)

    # --- State network
    # All state ports most be connected to a state connections, as this is the default when a builder is not used.
    assert state_network.all_ports_must_have_connections

    # Check state network ports_one_to_one is False, as this is the default when a builder is not used.
    assert state_network.ports_one_to_one

    # Check origin state is a pd.DataFrame, as this is the default when a builder is not used.
    assert isinstance(state_network.origin_state, pd.DataFrame)


def test_state_network_builder_2_ev_2_cp():
    """Build a state network with 2 connection points where 2 EVs can attach to.

    No more than 1 EV per connection point. No more than 1 connection point per EV.

    This test is designed to validate the StateNetworkBuilder.build_network functionality.

          load1
           |
    grid--cp1~~ev1/2
      |
     cp2~~ev1/2
      |
    load2

    There should be 7 states in this network.
    Connected to (cp1, cp2):
    - (None, None)
    - (ev1, None)
    - (None, ev1)
    - (ev2, None)
    - (None, ev2)
    - (ev1, ev2)
    - (ev2, ev1)

    TODO: This is currently treated as an infrastructure planning problem, not a dynamic asset problem. Once the
    TODO: capability is built to handle the latter, this example will need to be updated or replicated to test for this
    TODO: case.

    Returns:
        None

    """

    # Define electrical network nodes
    grid = ElectricalGrid(name="grid")
    cp1 = ElectricalBus(
        name="cp1",
        max_number_of_ports=3,
    )
    load1 = ElectricalLoad(name="load1")
    cp2 = ElectricalBus(name="cp2", max_number_of_ports=3)
    load2 = ElectricalLoad(name="load2")
    ev1 = EV(
        name="ev1",
        max_number_of_ports=1,
    )
    ev2 = EV(
        name="ev2",
        max_number_of_ports=1,
    )

    # Place all the electrical nodes in a list for convenience
    nodes = [grid, cp1, load1, cp2, load2, ev1, ev2]

    # Define electrical network connections
    m0_connections = [
        (grid, cp1),
        (cp1, load1),
        (grid, cp2),
        (cp2, load2),
    ]

    # Instantiate a MESNetworkBuilder
    builder = MESNetworkBuilder()

    # Create the network
    mes_network = builder.build_network(nodes=nodes, connections=m0_connections, all_ports_must_have_connections=False)

    # Instantiate a StateNetworkBuilder
    state_network_builder = StateNetworkBuilder()

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments={ev1: [cp1, cp2], ev2: [cp1, cp2]},
        generate_mes_networks_at_nodes=False,
    )

    # --- State ports
    # Each port should have a transform associated with it, if built using a StateNetworkBuilder
    for node in state_network.nodes:
        for port in node.ports:
            # TODO: port.transform should always be pd.DataFrame here, but I haven't added the functionality for
            # bidirectional transitions yet. Will need to add this in the future.
            assert isinstance(port.transform, pd.DataFrame | None)
            if isinstance(port.transform, pd.DataFrame):
                assert not port.transform.empty

    # --- State nodes
    # There should be three state nodes in the state network
    assert len(state_network.nodes) == 7

    # Check the type of each state connection and its associated state nodes and state ports.
    origin_nodes = 0

    for node in state_network.nodes:
        assert isinstance(node, StateNode)

        # Each node should have two ports
        assert len(node.ports) >= 2
        for port in node.ports:
            assert isinstance(port, StatePort)

        # Each node not should have an electrical network associated with it, except the origin node
        if node.is_origin:
            assert isinstance(node.network, MESNetwork)
        else:
            assert node.network is None

        # connectivity should be specified for each node as a state builder is used
        assert isinstance(node.connectivity, pd.DataFrame)
        assert not node.connectivity.empty

        # is_origin for all nodes should be False by default if builder is not used
        if node.is_origin:
            origin_nodes += 1

    assert origin_nodes == 1

    # --- State connections
    # There should be 21 state connections in the state network
    assert len(state_network.connections) == 10

    # Check the type of each state connection and its associated state nodes and state ports.
    for connection in state_network.connections:
        assert isinstance(connection, StateConnection)
        assert isinstance(connection.asset1, StateNode)
        assert isinstance(connection.asset2, StateNode)
        assert isinstance(connection.p1, StatePort)
        assert isinstance(connection.p2, StatePort)

    # --- State network
    # All state ports most be connected to a state connections, as this is the default when a builder is not used.
    assert state_network.all_ports_must_have_connections

    # Check state network ports_one_to_one is False, as this is the default when a builder is not used.
    assert state_network.ports_one_to_one

    # Check origin state is a pd.DataFrame, as this is the default when a builder is not used.
    assert isinstance(state_network.origin_state, pd.DataFrame)


def test_network_planning_gas_removal_electric_addition():
    """Test building out a StateNetwork with mutually exclusive options.

    In this base network, gas heating will be removed. This heating load now needs to be replaced by electrical
    equipment. There are two options: Individual heating or hub heating. {cp1_1, cp1_2} can be serviced by either, but
    not both. Same for {cp2_1, cp2_2}.   {cp1_1, cp1_2} and {cp2_1, cp2_2} can be serviced by different means.

    Base Network:
                    load1_1   load2_1
                       |          |
                     cp1_1      cp2_1
                       |          |
                      cp1--grid--cp2
                       |          |
                     cp1_2      cp2_2
                      |           |
                    load1_2    load2_2

    Individual Heating Network:
                    load1_1   load2_1
                      |          |
    load1_1_heating~~cp1_1      cp2_1~~load2_1_heating
                      |          |
                     cp1--grid--cp2
                      |          |
    load1_2_heating~~cp1_2      cp2_2~~load2_2_heating
                      |           |
                    load1_2    load2_2

    Heating Hub Network:
                      load1_1   load2_1
                        |          |
                      cp1_1      cp2_1
                        |          |
    load1_heating_hub~~cp1--grid--cp2~~load2_heating_hub
                        |          |
                      cp1_2      cp2_2
                        |           |
                      load1_2    load2_2

    Returns:
        None

    """

    # Define the node and connections
    n_hubs = 2
    grid = ElectricalGrid(name="grid")
    m0_nodes = {"grid": grid}
    m0_connections = []

    for i in range(n_hubs):
        m0_nodes[f"cp{i}"] = ElectricalBus(name=f"cp{i}", max_number_of_ports=4)
        m0_nodes[f"cp{i}_1"] = ElectricalBus(name=f"cp{i}_1", max_number_of_ports=3)
        m0_nodes[f"cp{i}_2"] = ElectricalBus(name=f"cp{i}_2", max_number_of_ports=3)
        m0_nodes[f"load{i}_1"] = ElectricalLoad(name=f"load{i}_1", max_number_of_ports=1)
        m0_nodes[f"load{i}_2"] = ElectricalLoad(name=f"load{i}_2", max_number_of_ports=1)
        m0_nodes[f"load{i}_heating_hub"] = ElectricalLoad(name=f"load{i}_heating_hub", max_number_of_ports=1)
        m0_nodes[f"load{i}_1_heating"] = ElectricalLoad(name=f"load{i}_1_heating", max_number_of_ports=1)
        m0_nodes[f"load{i}_2_heating"] = ElectricalLoad(name=f"load{i}_2_heating", max_number_of_ports=1)
        m0_connections.append((m0_nodes["grid"], m0_nodes[f"cp{i}"]))
        m0_connections.append((m0_nodes[f"cp{i}"], m0_nodes[f"cp{i}_1"]))
        m0_connections.append((m0_nodes[f"cp{i}"], m0_nodes[f"cp{i}_2"]))
        m0_connections.append((m0_nodes[f"cp{i}_1"], m0_nodes[f"load{i}_1"]))
        m0_connections.append((m0_nodes[f"cp{i}_2"], m0_nodes[f"load{i}_2"]))

    # Instantiate a MESNetworkBuilder
    builder = MESNetworkBuilder()

    # Create the electrical network
    mes_network: MESNetwork = builder.build_network(
        nodes=list(m0_nodes.values()), connections=m0_connections, all_ports_must_have_connections=False
    )

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    disallowed_concurrent_connections = []

    for i in range(n_hubs):
        attachments[m0_nodes[f"load{i}_heating_hub"]] = [m0_nodes[f"cp{i}"]]
        attachments[m0_nodes[f"load{i}_1_heating"]] = [m0_nodes[f"cp{i}_1"]]
        attachments[m0_nodes[f"load{i}_2_heating"]] = [m0_nodes[f"cp{i}_2"]]
        disallowed_concurrent_connections.append(
            (
                (m0_nodes[f"cp{i}"], m0_nodes[f"load{i}_heating_hub"]),
                (m0_nodes[f"cp{i}_1"], m0_nodes[f"load{i}_1_heating"]),
            )
        )
        disallowed_concurrent_connections.append(
            (
                (m0_nodes[f"cp{i}"], m0_nodes[f"load{i}_heating_hub"]),
                (m0_nodes[f"cp{i}_2"], m0_nodes[f"load{i}_2_heating"]),
            )
        )

    # Build the state network
    state_network: StateNetwork = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=disallowed_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )
    pd.set_option("display.max_rows", 500)
    pd.set_option("display.max_columns", 500)

    # --- State ports
    # Each port should have a transform associated with it, if built using a StateNetworkBuilder
    for node in state_network.nodes:
        for port in node.ports:
            assert isinstance(port.transform, pd.DataFrame | None)
            if isinstance(port.transform, pd.DataFrame):
                assert not port.transform.empty

            # Each port should have a flow direction, and should not be both
            assert isinstance(port.flow_direction, PortFlow)
            assert port.flow_direction != PortFlow.Both

    # --- State nodes
    # There should be three state nodes in the state network
    assert len(state_network.nodes) == 25

    # Check the type of each state connection and its associated state nodes and state ports.
    origin_nodes = 0

    for node in state_network.nodes:
        assert isinstance(node, StateNode)

        # Each node should at least two ports.
        assert len(node.ports) >= 2
        for port in node.ports:
            assert isinstance(port, StatePort)

        # Each node not should have an electrical network associated with it, except the origin node
        if node.is_origin:
            assert isinstance(node.network, MESNetwork)
        else:
            assert node.network is None

        # connectivity should be specified for each node as a state builder is used
        assert isinstance(node.connectivity, pd.DataFrame)
        assert not node.connectivity.empty

        # is_origin for all nodes should be False by default if builder is not used
        if node.is_origin:
            origin_nodes += 1

    assert origin_nodes == 1

    # --- State connections
    # There should be 96 state connections in the state network
    assert len(state_network.connections) == 96

    # Check the type of each state connection and its associated state nodes and state ports.
    for connection in state_network.connections:
        assert isinstance(connection, StateConnection)
        assert isinstance(connection.asset1, StateNode)
        assert isinstance(connection.asset2, StateNode)
        assert isinstance(connection.p1, StatePort)
        assert isinstance(connection.p2, StatePort)

    # --- State network
    # All state ports most be connected to a state connections, as this is the default when a builder is not used.
    assert state_network.all_ports_must_have_connections

    # Check state network ports_one_to_one is False, as this is the default when a builder is not used.
    assert state_network.ports_one_to_one

    # Check origin state is a pd.DataFrame, as this is the default when a builder is not used.
    assert isinstance(state_network.origin_state, pd.DataFrame)
