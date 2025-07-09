import pandas as pd

from mes.domain.commodity_transformer import Inverter
from mes.domain.configuration import Identifier, Mobility, PortFlow
from mes.domain.electrical import (
    EV,
    PV,
    ElectricalBus,
    ElectricalGrid,
    ElectricalLoad,
    ElectricBattery,
    PowerTransformer,
)
from mes.domain.state import StateConnection, StateNode, StatePort
from mes.network import MESNetwork, MESNetworkBuilder
from mes.state_network import (
    ConnectionPair,
    DependentConcurrentConnections,
    OrConcurrentConnection,
    SimpleConnection,
    StateNetwork,
    StateNetworkBuilder,
)


# flake8: noqa: C901
def _check_state_network_properties(
    state_network: StateNetwork,
    n_nodes: int,
    n_connections: int,
    n_mobile_assets: int,
    min_port_number: int,
    all_nodes_have_networks: bool = False,
    ignore_connectivity_checks: bool = False,
) -> None:
    """Convenience function to run a set of standard checks on a StateNetwork.

    Args:
        state_network: The StateNetwork to be checked
        n_nodes: The number of nodes that the StateNetwork should have
        n_connections: The number of connections that the StateNetwork should have
        n_mobile_assets: The number of mobiles assets that the StateNetwork should have
        min_port_number: Each StateNode should have at least this number of StatePorts
        all_nodes_have_networks: Does each StateNode already have a StateNetwork generated for it.
        ignore_connectivity_checks: If True, a check will not be performed on each StateNode to determine if a
            connectivity matrix has been generated. Set to True if manually building a StateNetwork. It should
            probably be set to False if the StateNetwork has been constructed using a StateNetworkBuilder.

    Returns:
        None
    """

    # Define a bool to say whether mobile assets are expected or not
    has_mobile_assets: bool = False if n_mobile_assets == 0 else True

    # --- State ports
    # Each port should have a transform associated with it, if built using a StateNetworkBuilder
    for node in state_network.nodes:
        for port in node.ports:
            # Check that ports have a transform or not. If they have one, make sure it's not an empty dataframe
            if has_mobile_assets:
                # Check port transform is a pandas dataframe
                assert isinstance(port.transform, pd.DataFrame)

                # Check the dataframe isn't empty
                assert not port.transform.empty

                # Each port should have a flow direction = PortFlow.Both
                assert isinstance(port.flow_direction, PortFlow)
                assert port.flow_direction == PortFlow.Both
            else:
                # Check port transform is a pandas dataframe or is set to None
                assert isinstance(port.transform, pd.DataFrame | None)

                # If it is a dataframe, check it's not empty
                if isinstance(port.transform, pd.DataFrame):
                    assert not port.transform.empty

                # Each port should have a flow direction, and should not be both
                assert isinstance(port.flow_direction, PortFlow)
                assert port.flow_direction != PortFlow.Both

    # --- State nodes
    # There should be three state nodes in the state network
    assert len(state_network.nodes) == n_nodes

    # Check the type of each state connection and its associated state nodes and state ports.
    origin_nodes = 0
    at_least_one_node_has_min_port_number = False

    for node in state_network.nodes:
        # Each node must be a StateNode
        assert isinstance(node, StateNode)

        # Check the number of ports on each node
        if has_mobile_assets:
            assert len(node.ports) == n_nodes - 1
        else:
            assert len(node.ports) >= min_port_number

        if len(node.ports) <= min_port_number:
            at_least_one_node_has_min_port_number = True

        # If ports are all StatePorts
        for port in node.ports:
            assert isinstance(port, StatePort)

        # Check the network attribute in each node
        if all_nodes_have_networks:
            # Each node should have a MESNetwork associated with it
            assert isinstance(node.network, MESNetwork)
        else:
            # Each node should not have a MESNetwork associated with it, except the origin node
            if node.is_origin:
                assert isinstance(node.network, MESNetwork)
            else:
                assert node.network is None

        # connectivity should be a non-empty pandas DataFrame for all nodes by default if builder is used
        if not ignore_connectivity_checks:
            assert isinstance(node.connectivity, pd.DataFrame)
            assert not node.connectivity.empty

        # is_origin for all nodes should be False by default if builder is not used
        if node.is_origin:
            origin_nodes += 1

    assert origin_nodes == 1
    assert at_least_one_node_has_min_port_number

    # --- State connections
    # There should be two state connections in the state network
    assert len(state_network.connections) == n_connections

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
    if not ignore_connectivity_checks:
        assert isinstance(state_network.origin_state, pd.DataFrame)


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
    ev = EV(name="ev", mobility=Mobility.Mobile)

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
    state_port_m0_to_m1 = StatePort(name="m0_to_m1", flow_direction=PortFlow.Export)
    state_port_m0_to_m2 = StatePort(name="m0_to_m2", flow_direction=PortFlow.Export)
    state_port_m1_to_m0 = StatePort(name="m1_to_m0", flow_direction=PortFlow.Import)
    state_port_m2_to_m0 = StatePort(name="m1_to_m2", flow_direction=PortFlow.Import)

    # Define the state nodes
    state_node_0 = StateNode(name="m0", network=m0, ports=[state_port_m0_to_m1, state_port_m0_to_m2], is_origin=True)
    state_node_1 = StateNode(name="m1", network=m1, ports=[state_port_m1_to_m0])
    state_node_2 = StateNode(name="m2", network=m2, ports=[state_port_m2_to_m0])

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

    # Place all the state connections in a list for convenience
    state_connections = [state_connection_0_to_1, state_connection_0_to_2]

    # Define the state network using the state nodes and the state connections
    state_network = StateNetwork(
        nodes=state_nodes,
        connections=state_connections,
        ports_one_to_one=True,
    )

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=3,
        n_connections=2,
        n_mobile_assets=0,
        min_port_number=1,
        all_nodes_have_networks=True,
        ignore_connectivity_checks=True,
    )


def build_state_network_with_1_ev_2_cp(mobility: Mobility, identifier: Identifier) -> StateNetwork:
    """Build a state network with 2 connection points where a static or mobile EV can attach to either, but not both
    concurrently.

          load1
           |
    grid--cp1~~ev1
      |
     cp2~~ev1
      |
    load2

    Returns:
        state_network: The StateNetwork of this base MESNetwork with a given EV mobility and specific identifier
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
        mobility=mobility,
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
        identifier=identifier,
        generate_mes_networks_at_nodes=False,
    )

    return state_network


def test_state_network_builder_1_static_ev_2_cp_name_identifier():
    """Build a state network with 2 connection points where a static EV can attach to either, but not both concurrently.

    This test is designed to validate the StateNetworkBuilder.build_network functionality.

    Returns:
        None
    """

    # Build the state network
    state_network = build_state_network_with_1_ev_2_cp(mobility=Mobility.Static, identifier=Identifier.Name)

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=3,
        n_connections=2,
        n_mobile_assets=0,
        min_port_number=1,
    )


def test_state_network_builder_1_static_ev_2_cp_uid_identifier():
    """Build a state network with 2 connection points where a static EV can attach to either, but not both concurrently.

    This test is designed to validate the StateNetworkBuilder.build_network functionality.

    Returns:
        None
    """

    # Build the state network
    state_network = build_state_network_with_1_ev_2_cp(mobility=Mobility.Static, identifier=Identifier.UID)

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=3,
        n_connections=2,
        n_mobile_assets=0,
        min_port_number=1,
    )


def test_state_network_builder_1_mobile_ev_2_cp_name_identifier():
    """Build a state network with 2 connection points where a mobile EV can attach to either, but not both concurrently.

    This test is designed to validate the StateNetworkBuilder.build_network functionality. It's also testing that
    mobile assets are handled correctly when determining transition matrices.

    Returns:
        None
    """

    # Build the state network
    state_network = build_state_network_with_1_ev_2_cp(mobility=Mobility.Mobile, identifier=Identifier.Name)

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=3,
        n_connections=3,
        n_mobile_assets=1,
        min_port_number=2,
    )


def test_state_network_builder_1_mobile_ev_2_cp_uid_identifier():
    """Build a state network with 2 connection points where a mobile EV can attach to either, but not both concurrently.

    This test is designed to validate the StateNetworkBuilder.build_network functionality. It's also testing that
    mobile assets are handled correctly when determining transition matrices.

    Returns:
        None
    """

    # Build the state network
    state_network = build_state_network_with_1_ev_2_cp(mobility=Mobility.Mobile, identifier=Identifier.UID)

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=3,
        n_connections=3,
        n_mobile_assets=1,
        min_port_number=2,
    )


def build_state_network_builder_2_ev_2_cp(mobility: Mobility, identifier: Identifier) -> StateNetwork:
    """Build a state network with 2 connection points where 2 static EVs can attach to.

    No more than 1 EV per connection point. No more than 1 connection point per EV.

          load1
           |
    grid--cp1~~ev1/2
      |
     cp2~~ev1/2
      |
    load2

    Returns:
        state_network: The StateNetwork of this base MESNetwork with a given EV mobility and specific identifier.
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
        mobility=mobility,
    )
    ev2 = EV(
        name="ev2",
        max_number_of_ports=1,
        mobility=mobility,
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
        identifier=identifier,
        generate_mes_networks_at_nodes=False,
    )

    return state_network


def test_state_network_builder_2_static_ev_2_cp_name_identifier():
    """Build a state network with 2 connection points where 2 static EVs can attach to.

    No more than 1 EV per connection point. No more than 1 connection point per EV.

    This test is designed to validate the StateNetworkBuilder.build_network functionality.

    There should be 7 states in this network.
    Connected to (cp1, cp2):
    - (None, None)
    - (ev1, None)
    - (None, ev1)
    - (ev2, None)
    - (None, ev2)
    - (ev1, ev2)
    - (ev2, ev1)

    Returns:
        None
    """

    # Build the state network
    state_network = build_state_network_builder_2_ev_2_cp(mobility=Mobility.Static, identifier=Identifier.Name)

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=7,
        n_connections=10,
        n_mobile_assets=0,
        min_port_number=2,
    )


def test_state_network_builder_2_mobile_ev_2_cp_name_identifier():
    """Build a state network with 2 connection points where 2 static EVs can attach to.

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

    Returns:
        None
    """

    # Build the state network
    state_network = build_state_network_builder_2_ev_2_cp(mobility=Mobility.Mobile, identifier=Identifier.Name)

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=7,
        n_connections=21,
        n_mobile_assets=2,
        min_port_number=6,
    )


def test_state_network_builder_2_static_ev_2_cp_uid_identifier():
    """Build a state network with 2 connection points where 2 static EVs can attach to.

    No more than 1 EV per connection point. No more than 1 connection point per EV.

    This test is designed to validate the StateNetworkBuilder.build_network functionality.

    There should be 7 states in this network.
    Connected to (cp1, cp2):
    - (None, None)
    - (ev1, None)
    - (None, ev1)
    - (ev2, None)
    - (None, ev2)
    - (ev1, ev2)
    - (ev2, ev1)

    Returns:
        None
    """

    # Build the state network
    state_network = build_state_network_builder_2_ev_2_cp(mobility=Mobility.Static, identifier=Identifier.UID)

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=7,
        n_connections=10,
        n_mobile_assets=0,
        min_port_number=2,
    )


def test_state_network_builder_2_mobile_ev_2_cp_uid_identifier():
    """Build a state network with 2 connection points where 2 static EVs can attach to.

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

    Returns:
        None
    """

    # Build the state network
    state_network = build_state_network_builder_2_ev_2_cp(mobility=Mobility.Mobile, identifier=Identifier.UID)

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=7,
        n_connections=21,
        n_mobile_assets=2,
        min_port_number=6,
    )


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

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=25,
        n_connections=96,
        n_mobile_assets=0,
        min_port_number=3,
    )


def build_btm_network_for_dependent_concurrent_connections_tests(
    has_solar: bool = False, has_battery: bool = False, has_ev: bool = False
) -> MESNetwork:
    """Generate a behind the meter network with optional unconnected inverter, solar and battery.

    This is specifically for testing dependent concurrent connections tests.

    Args:
        has_solar: Is a solar asset present?
        has_battery: Is a battery asset present?
        has_ev: Is an ev asset present?

    Returns:
        A MESNetwork with optional unconnected inverter, solar and battery.
    """

    # Define each asset
    grid = ElectricalGrid(name="grid")
    transformer = PowerTransformer(name="transformer")
    house = ElectricalBus(name="house", max_number_of_ports=3)
    load = ElectricalLoad(name="load")

    nodes = [grid, transformer, house, load]

    # Define connected assets
    connections = [
        (grid, transformer),
        (transformer, house),
        (house, load),
    ]

    if has_solar or has_battery:
        inverter = Inverter(name="inverter", max_number_of_ports=3)
        nodes.append(inverter)

    if has_solar:
        solar = PV(name="solar", max_number_of_ports=1)
        nodes.append(solar)

    if has_battery:
        battery = ElectricBattery(name="battery", max_number_of_ports=1)
        nodes.append(battery)

    if has_ev:
        ev = EV(name="ev", max_number_of_ports=1)
        nodes.append(ev)

    # Instantiate a MESNetworkBuilder
    builder = MESNetworkBuilder()

    # Create the network
    mes_network = builder.build_network(nodes=nodes, connections=connections, all_ports_must_have_connections=False)

    return mes_network


def test_dependent_concurrent_connections_ev():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid
     |
    Transformer
     |
    House(CP)--Load
     |
    EV

    Returns:
        None
    """

    # Create the network
    mes_network = build_btm_network_for_dependent_concurrent_connections_tests(has_ev=True)

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}

    # Get the house and ev objects
    house = mes_network.get_node_name_to_node_mapping()["house"]
    ev = mes_network.get_node_name_to_node_mapping()["ev"]

    attachments[house] = [ev]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=None,
        generate_mes_networks_at_nodes=False,
    )

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=2,
        n_connections=1,
        n_mobile_assets=0,
        min_port_number=1,
    )


def test_dependent_concurrent_connections_solar():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid
     |
    Transformer
     |
    House(CP)--Load
     |
    Inverter
     |
    Solar

    Returns:
        None
    """

    # Create the network
    mes_network = build_btm_network_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=False)

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}

    house = mes_network.get_node_name_to_node_mapping()["house"]
    inverter = mes_network.get_node_name_to_node_mapping()["inverter"]
    solar = mes_network.get_node_name_to_node_mapping()["solar"]

    attachments[house] = [inverter]
    attachments[inverter] = [solar]

    # Define SimpleConnections for checking dependent concurrent connections
    house_inverter_connection = SimpleConnection(asset1=house, asset2=inverter)
    inverter_solar_connection = SimpleConnection(asset1=inverter, asset2=solar)

    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_connection, connection2=inverter_solar_connection)
                    ]
                )
            ]
        )
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated
    for node in state_network.nodes:
        if node.connectivity.loc["inverter", "solar"] == 1:
            assert node.connectivity.loc["house", "inverter"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=2,
        n_connections=1,
        n_mobile_assets=0,
        min_port_number=1,
    )


def test_dependent_concurrent_connections_or_statements_1_btm():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Create the network
    mes_network = build_btm_network_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=True)

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}

    house = mes_network.get_node_name_to_node_mapping()["house"]
    inverter = mes_network.get_node_name_to_node_mapping()["inverter"]
    solar = mes_network.get_node_name_to_node_mapping()["solar"]
    battery = mes_network.get_node_name_to_node_mapping()["battery"]

    attachments[house] = [inverter]
    attachments[inverter] = [solar, battery]

    # Define SimpleConnections for checking dependent concurrent connections
    house_inverter_connection = SimpleConnection(asset1=house, asset2=inverter)
    inverter_solar_connection = SimpleConnection(asset1=inverter, asset2=solar)
    inverter_battery_connection = SimpleConnection(asset1=inverter, asset2=battery)

    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_connection, connection2=inverter_solar_connection),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_connection, connection2=inverter_battery_connection),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated
    for node in state_network.nodes:
        if (node.connectivity.loc["inverter", "solar"] == 1) or (node.connectivity.loc["inverter", "battery"] == 1):
            assert node.connectivity.loc["house", "inverter"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=4,
        n_connections=5,
        n_mobile_assets=0,
        min_port_number=2,
    )


def test_dependent_concurrent_connections_and_statements_1_btm():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid
     |
    Transformer
     |
    House(CP)--Load
     |
    Inverter--Battery
     |
    Solar

    Returns:
        None
    """

    # Create the network
    mes_network = build_btm_network_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=True)

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}

    house = mes_network.get_node_name_to_node_mapping()["house"]
    inverter = mes_network.get_node_name_to_node_mapping()["inverter"]
    solar = mes_network.get_node_name_to_node_mapping()["solar"]
    battery = mes_network.get_node_name_to_node_mapping()["battery"]

    attachments[house] = [inverter]
    attachments[inverter] = [solar, battery]

    # Define SimpleConnections for checking dependent concurrent connections
    house_inverter_connection = SimpleConnection(asset1=house, asset2=inverter)
    inverter_solar_connection = SimpleConnection(asset1=inverter, asset2=solar)
    inverter_battery_connection = SimpleConnection(asset1=inverter, asset2=battery)

    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_connection, connection2=inverter_solar_connection),
                        ConnectionPair(connection1=house_inverter_connection, connection2=inverter_battery_connection),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated
    for node in state_network.nodes:
        if (node.connectivity.loc["inverter", "solar"] == 1) or (node.connectivity.loc["inverter", "battery"] == 1):
            assert node.connectivity.loc["house", "inverter"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=2,
        n_connections=1,
        n_mobile_assets=0,
        min_port_number=1,
    )


def build_two_btm_networks_for_dependent_concurrent_connections_tests(
    has_solar: bool = False,
    has_battery: bool = False,
) -> MESNetwork:

    # Define each asset
    grid = ElectricalGrid(name="grid")
    transformer = PowerTransformer(name="transformer")

    house_0 = ElectricalBus(name="house_0", max_number_of_ports=3)
    load_0 = ElectricalLoad(name="load_0")
    house_1 = ElectricalBus(name="house_1", max_number_of_ports=3)
    load_1 = ElectricalLoad(name="load_1")

    nodes = [grid, transformer, house_0, load_0, house_1, load_1]

    if has_solar or has_battery:
        inverter_0 = Inverter(name="inverter_0", max_number_of_ports=3)
        inverter_1 = Inverter(name="inverter_1", max_number_of_ports=3)
        nodes.extend([inverter_0, inverter_1])

    if has_solar:
        solar_0 = PV(name="solar_0", max_number_of_ports=1)
        solar_1 = PV(name="solar_1", max_number_of_ports=1)
        nodes.extend([solar_0, solar_1])

    if has_battery:
        battery_0 = ElectricBattery(name="battery_0", max_number_of_ports=1)
        battery_1 = ElectricBattery(name="battery_1", max_number_of_ports=1)
        nodes.extend([battery_0, battery_1])

    # Define connected assets
    connections = [
        (grid, transformer),
        (transformer, house_0),
        (house_0, load_0),
        (transformer, house_1),
        (house_1, load_1),
    ]

    # Instantiate a MESNetworkBuilder
    builder = MESNetworkBuilder()

    # Create the network
    mes_network = builder.build_network(nodes=nodes, connections=connections, all_ports_must_have_connections=False)

    return mes_network


def test_dependent_concurrent_connections_and_2_btm_solar():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Build the MESNetwork
    mes_network = build_two_btm_networks_for_dependent_concurrent_connections_tests(has_solar=True)

    # Get some of the relevant MESNetwork objects
    house_0 = mes_network.get_node_name_to_node_mapping()["house_0"]
    inverter_0 = mes_network.get_node_name_to_node_mapping()["inverter_0"]
    solar_0 = mes_network.get_node_name_to_node_mapping()["solar_0"]

    house_1 = mes_network.get_node_name_to_node_mapping()["house_1"]
    inverter_1 = mes_network.get_node_name_to_node_mapping()["inverter_1"]
    solar_1 = mes_network.get_node_name_to_node_mapping()["solar_1"]

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house_0] = [inverter_0]
    attachments[inverter_0] = [solar_0]
    attachments[house_1] = [inverter_1]
    attachments[inverter_1] = [solar_1]

    # Define SimpleConnections
    house_0_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
    inverter_0_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
    house_1_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
    inverter_1_solar_1 = SimpleConnection(asset1=inverter_1, asset2=solar_1)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_0),
                        ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_1),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if node.connectivity.loc["inverter_0", "solar_0"] == 1:
            assert node.connectivity.loc["house_0", "inverter_0"] == 1

        # For the first house
        if node.connectivity.loc["inverter_1", "solar_1"] == 1:
            assert node.connectivity.loc["house_1", "inverter_1"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=2,
        n_connections=1,
        n_mobile_assets=0,
        min_port_number=1,
    )


def test_dependent_concurrent_connections_or_2_btm_solar():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Build the MESNetwork
    mes_network = build_two_btm_networks_for_dependent_concurrent_connections_tests(has_solar=True)

    # Get some of the relevant MESNetwork objects
    house_0 = mes_network.get_node_name_to_node_mapping()["house_0"]
    inverter_0 = mes_network.get_node_name_to_node_mapping()["inverter_0"]
    solar_0 = mes_network.get_node_name_to_node_mapping()["solar_0"]

    house_1 = mes_network.get_node_name_to_node_mapping()["house_1"]
    inverter_1 = mes_network.get_node_name_to_node_mapping()["inverter_1"]
    solar_1 = mes_network.get_node_name_to_node_mapping()["solar_1"]

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house_0] = [inverter_0]
    attachments[inverter_0] = [solar_0]
    attachments[house_1] = [inverter_1]
    attachments[inverter_1] = [solar_1]

    # Define SimpleConnections
    house_0_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
    inverter_0_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
    house_1_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
    inverter_1_solar_1 = SimpleConnection(asset1=inverter_1, asset2=solar_1)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_0),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_1),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if node.connectivity.loc["inverter_0", "solar_0"] == 1:
            assert node.connectivity.loc["house_0", "inverter_0"] == 1

        # For the first house
        if node.connectivity.loc["inverter_1", "solar_1"] == 1:
            assert node.connectivity.loc["house_1", "inverter_1"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=4,
        n_connections=5,
        n_mobile_assets=0,
        min_port_number=2,
    )


def test_dependent_concurrent_connections_and_2_btm():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Build the MESNetwork
    mes_network = build_two_btm_networks_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=True)

    # Get some of the relevant MESNetwork objects
    house_0 = mes_network.get_node_name_to_node_mapping()["house_0"]
    inverter_0 = mes_network.get_node_name_to_node_mapping()["inverter_0"]
    solar_0 = mes_network.get_node_name_to_node_mapping()["solar_0"]
    battery_0 = mes_network.get_node_name_to_node_mapping()["battery_0"]

    house_1 = mes_network.get_node_name_to_node_mapping()["house_1"]
    inverter_1 = mes_network.get_node_name_to_node_mapping()["inverter_1"]
    solar_1 = mes_network.get_node_name_to_node_mapping()["solar_1"]
    battery_1 = mes_network.get_node_name_to_node_mapping()["battery_1"]

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house_0] = [inverter_0]
    attachments[inverter_0] = [solar_0, battery_0]
    attachments[house_1] = [inverter_1]
    attachments[inverter_1] = [solar_1, battery_1]

    house_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
    inverter_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
    inverter_battery_0 = SimpleConnection(asset1=inverter_0, asset2=battery_0)
    house_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
    inverter_solar_1 = SimpleConnection(asset1=inverter_1, asset2=solar_1)
    inverter_battery_1 = SimpleConnection(asset1=inverter_1, asset2=battery_1)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_0, connection2=inverter_solar_0),
                        ConnectionPair(connection1=house_inverter_0, connection2=inverter_battery_0),
                        ConnectionPair(connection1=house_inverter_1, connection2=inverter_solar_1),
                        ConnectionPair(connection1=house_inverter_1, connection2=inverter_battery_1),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if (node.connectivity.loc["inverter_0", "solar_0"] == 1) or (
            node.connectivity.loc["inverter_0", "battery_0"] == 1
        ):
            assert node.connectivity.loc["house_0", "inverter_0"] == 1
        # For the first house
        if (node.connectivity.loc["inverter_1", "solar_1"] == 1) or (
            node.connectivity.loc["inverter_1", "battery_1"] == 1
        ):
            assert node.connectivity.loc["house_1", "inverter_1"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=2,
        n_connections=1,
        n_mobile_assets=0,
        min_port_number=1,
    )


def test_dependent_concurrent_connections_all_ors_1_btm():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Build the MESNetwork
    mes_network = build_btm_network_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=True)

    # Get some of the relevant MESNetwork objects
    house = mes_network.get_node_name_to_node_mapping()["house"]
    inverter = mes_network.get_node_name_to_node_mapping()["inverter"]
    solar = mes_network.get_node_name_to_node_mapping()["solar"]
    battery = mes_network.get_node_name_to_node_mapping()["battery"]

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house] = [inverter]
    attachments[inverter] = [solar, battery]

    # Define the connections
    house_inverter = SimpleConnection(asset1=house, asset2=inverter)
    inverter_solar = SimpleConnection(asset1=inverter, asset2=solar)
    inverter_battery = SimpleConnection(asset1=inverter, asset2=battery)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter, connection2=inverter_solar),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter, connection2=inverter_battery),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if (node.connectivity.loc["inverter", "solar"] == 1) or (node.connectivity.loc["inverter", "battery"] == 1):
            assert node.connectivity.loc["house", "inverter"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=4,
        n_connections=5,
        n_mobile_assets=0,
        min_port_number=2,
    )


def test_dependent_concurrent_connections_all_ors_1_btm_4_solar():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    grid
     |
    transformer
     |
    house(CP)--load
     |
    inverter
     |
     ----------------------------
     |        |        |        |
    solar_0  solar_1  solar_2  solar_3

    Returns:
        None
    """

    # Define each asset
    grid = ElectricalGrid(name="grid")
    transformer = PowerTransformer(name="transformer")
    house = ElectricalBus(name="house", max_number_of_ports=3)
    load = ElectricalLoad(name="load")
    inverter = Inverter(name="inverter", max_number_of_ports=5)
    solar_0 = PV(name="solar_0", max_number_of_ports=1)
    solar_1 = PV(name="solar_1", max_number_of_ports=1)
    solar_2 = PV(name="solar_2", max_number_of_ports=1)
    solar_3 = PV(name="solar_3", max_number_of_ports=1)
    nodes = [grid, transformer, house, load, inverter, solar_0, solar_1, solar_2, solar_3]

    # Define connected assets
    connections = [
        (grid, transformer),
        (transformer, house),
        (house, load),
    ]
    # Instantiate a MESNetworkBuilder
    builder = MESNetworkBuilder()

    # Create the network
    mes_network = builder.build_network(nodes=nodes, connections=connections, all_ports_must_have_connections=False)

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house] = [inverter]
    attachments[inverter] = [solar_0, solar_1, solar_2, solar_3]

    # Define the connections
    house_inverter = SimpleConnection(asset1=house, asset2=inverter)
    inverter_solar_0 = SimpleConnection(asset1=inverter, asset2=solar_0)
    inverter_solar_1 = SimpleConnection(asset1=inverter, asset2=solar_1)
    inverter_solar_2 = SimpleConnection(asset1=inverter, asset2=solar_2)
    inverter_solar_3 = SimpleConnection(asset1=inverter, asset2=solar_3)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter, connection2=inverter_solar_0),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter, connection2=inverter_solar_1),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter, connection2=inverter_solar_2),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter, connection2=inverter_solar_3),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if (
            (node.connectivity.loc["inverter", "solar_0"] == 1)
            or (node.connectivity.loc["inverter", "solar_1"] == 1)
            or (node.connectivity.loc["inverter", "solar_2"] == 1)
            or (node.connectivity.loc["inverter", "solar_3"] == 1)
        ):
            assert node.connectivity.loc["house", "inverter"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=16,
        n_connections=65,
        n_mobile_assets=0,
        min_port_number=6,
    )


def test_dependent_concurrent_connections_all_ors_2_btm_4_solar():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    grid
     |
    transformer-----------------
     |                         |
    house_0(CP)--load_0       house_1(CP)--load_1
     |                         |
    inverter_1                inverter_1
     |                         |
     ----------               ----------
     |        |               |        |
    solar_0  solar_1          solar_2  solar_3

    Returns:
        None
    """

    # Define each asset
    grid = ElectricalGrid(name="grid")
    transformer = PowerTransformer(name="transformer")
    house_0 = ElectricalBus(name="house_0", max_number_of_ports=3)
    load_0 = ElectricalLoad(name="load_0")
    inverter_0 = Inverter(name="inverter_0", max_number_of_ports=3)
    solar_0 = PV(name="solar_0", max_number_of_ports=1)
    solar_1 = PV(name="solar_1", max_number_of_ports=1)
    house_1 = ElectricalBus(name="house_1", max_number_of_ports=3)
    load_1 = ElectricalLoad(name="load_1")
    inverter_1 = Inverter(name="inverter_1", max_number_of_ports=3)
    solar_2 = PV(name="solar_2", max_number_of_ports=1)
    solar_3 = PV(name="solar_3", max_number_of_ports=1)
    nodes = [
        grid,
        transformer,
        house_0,
        house_1,
        load_0,
        load_1,
        inverter_0,
        inverter_1,
        solar_0,
        solar_1,
        solar_2,
        solar_3,
    ]

    # Define connected assets
    connections = [
        (grid, transformer),
        (transformer, house_0),
        (house_0, load_0),
        (transformer, house_1),
        (house_1, load_1),
    ]

    # Instantiate a MESNetworkBuilder
    builder = MESNetworkBuilder()

    # Create the network
    mes_network = builder.build_network(nodes=nodes, connections=connections, all_ports_must_have_connections=False)

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house_0] = [inverter_0]
    attachments[inverter_0] = [solar_0, solar_1]
    attachments[house_1] = [inverter_1]
    attachments[inverter_1] = [solar_2, solar_3]

    # Define the connections
    house_0_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
    inverter_0_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
    inverter_0_solar_1 = SimpleConnection(asset1=inverter_0, asset2=solar_1)
    house_1_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
    inverter_1_solar_2 = SimpleConnection(asset1=inverter_1, asset2=solar_2)
    inverter_1_solar_3 = SimpleConnection(asset1=inverter_1, asset2=solar_3)

    # Define the dependent concurrent connections
    dependent_concurrent_connections: list[DependentConcurrentConnections] = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_0),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_1),
                    ]
                ),
            ]
        ),
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_2),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_3),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if (node.connectivity.loc["inverter_0", "solar_0"] == 1) or (
            node.connectivity.loc["inverter_0", "solar_1"] == 1
        ):
            assert node.connectivity.loc["house_0", "inverter_0"] == 1

        # For the first house
        if (node.connectivity.loc["inverter_1", "solar_2"] == 1) or (
            node.connectivity.loc["inverter_1", "solar_3"] == 1
        ):
            assert node.connectivity.loc["house_1", "inverter_1"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=16,
        n_connections=65,
        n_mobile_assets=0,
        min_port_number=6,
    )


def test_dependent_concurrent_connections_ands_ors_2_btm():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Build the MESNetwork
    mes_network = build_two_btm_networks_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=True)

    # Get some of the relevant MESNetwork objects
    house_0 = mes_network.get_node_name_to_node_mapping()["house_0"]
    inverter_0 = mes_network.get_node_name_to_node_mapping()["inverter_0"]
    solar_0 = mes_network.get_node_name_to_node_mapping()["solar_0"]
    battery_0 = mes_network.get_node_name_to_node_mapping()["battery_0"]

    house_1 = mes_network.get_node_name_to_node_mapping()["house_1"]
    inverter_1 = mes_network.get_node_name_to_node_mapping()["inverter_1"]
    solar_1 = mes_network.get_node_name_to_node_mapping()["solar_1"]
    battery_1 = mes_network.get_node_name_to_node_mapping()["battery_1"]

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house_0] = [inverter_0]
    attachments[inverter_0] = [solar_0, battery_0]
    attachments[house_1] = [inverter_1]
    attachments[inverter_1] = [solar_1, battery_1]

    # Define the connections
    house_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
    inverter_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
    inverter_battery_0 = SimpleConnection(asset1=inverter_0, asset2=battery_0)
    house_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
    inverter_solar_1 = SimpleConnection(asset1=inverter_1, asset2=solar_1)
    inverter_battery_1 = SimpleConnection(asset1=inverter_1, asset2=battery_1)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_0, connection2=inverter_solar_0),
                        ConnectionPair(connection1=house_inverter_0, connection2=inverter_battery_0),
                    ]
                ),
            ]
        ),
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_1, connection2=inverter_solar_1),
                        ConnectionPair(connection1=house_inverter_1, connection2=inverter_battery_1),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if (node.connectivity.loc["inverter_0", "solar_0"] == 1) or (
            node.connectivity.loc["inverter_0", "battery_0"] == 1
        ):
            assert node.connectivity.loc["house_0", "inverter_0"] == 1
        # For the first house
        if (node.connectivity.loc["inverter_1", "solar_1"] == 1) or (
            node.connectivity.loc["inverter_1", "battery_1"] == 1
        ):
            assert node.connectivity.loc["house_1", "inverter_1"] == 1

    # assert 1==2

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=4,
        n_connections=5,
        n_mobile_assets=0,
        min_port_number=2,
    )


def test_dependent_concurrent_connections_ands_ors_2_btm_overloading():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Build the MESNetwork
    mes_network = build_two_btm_networks_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=True)

    # Get some of the relevant MESNetwork objects
    house_0 = mes_network.get_node_name_to_node_mapping()["house_0"]
    inverter_0 = mes_network.get_node_name_to_node_mapping()["inverter_0"]
    solar_0 = mes_network.get_node_name_to_node_mapping()["solar_0"]
    battery_0 = mes_network.get_node_name_to_node_mapping()["battery_0"]

    house_1 = mes_network.get_node_name_to_node_mapping()["house_1"]
    inverter_1 = mes_network.get_node_name_to_node_mapping()["inverter_1"]
    solar_1 = mes_network.get_node_name_to_node_mapping()["solar_1"]
    battery_1 = mes_network.get_node_name_to_node_mapping()["battery_1"]

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house_0] = [inverter_0]
    attachments[inverter_0] = [solar_0, battery_0]
    attachments[house_1] = [inverter_1]
    attachments[inverter_1] = [solar_1, battery_1]

    # Define the connections
    house_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
    inverter_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
    inverter_battery_0 = SimpleConnection(asset1=inverter_0, asset2=battery_0)
    house_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
    inverter_solar_1 = SimpleConnection(asset1=inverter_1, asset2=solar_1)
    inverter_battery_1 = SimpleConnection(asset1=inverter_1, asset2=battery_1)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_0, connection2=inverter_solar_0),
                        ConnectionPair(connection1=house_inverter_0, connection2=inverter_battery_0),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_1, connection2=inverter_solar_1),
                        ConnectionPair(connection1=house_inverter_1, connection2=inverter_battery_1),
                    ]
                ),
            ]
        )
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if (node.connectivity.loc["inverter_0", "solar_0"] == 1) or (
            node.connectivity.loc["inverter_0", "battery_0"] == 1
        ):
            assert node.connectivity.loc["house_0", "inverter_0"] == 1
        # For the first house
        if (node.connectivity.loc["inverter_1", "solar_1"] == 1) or (
            node.connectivity.loc["inverter_1", "battery_1"] == 1
        ):
            assert node.connectivity.loc["house_1", "inverter_1"] == 1

    # assert 1==2

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=4,
        n_connections=5,
        n_mobile_assets=0,
        min_port_number=2,
    )


def test_dependent_concurrent_connections_and_and_2_btm():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Build the MESNetwork
    mes_network = build_two_btm_networks_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=True)

    # Get some of the relevant MESNetwork objects
    house_0 = mes_network.get_node_name_to_node_mapping()["house_0"]
    inverter_0 = mes_network.get_node_name_to_node_mapping()["inverter_0"]
    solar_0 = mes_network.get_node_name_to_node_mapping()["solar_0"]
    battery_0 = mes_network.get_node_name_to_node_mapping()["battery_0"]

    house_1 = mes_network.get_node_name_to_node_mapping()["house_1"]
    inverter_1 = mes_network.get_node_name_to_node_mapping()["inverter_1"]
    solar_1 = mes_network.get_node_name_to_node_mapping()["solar_1"]
    battery_1 = mes_network.get_node_name_to_node_mapping()["battery_1"]

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house_0] = [inverter_0]
    attachments[inverter_0] = [solar_0, battery_0]
    attachments[house_1] = [inverter_1]
    attachments[inverter_1] = [solar_1, battery_1]

    # Define the connections
    house_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
    inverter_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
    inverter_battery_0 = SimpleConnection(asset1=inverter_0, asset2=battery_0)
    house_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
    inverter_solar_1 = SimpleConnection(asset1=inverter_1, asset2=solar_1)
    inverter_battery_1 = SimpleConnection(asset1=inverter_1, asset2=battery_1)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_0, connection2=inverter_solar_0),
                        ConnectionPair(connection1=house_inverter_0, connection2=inverter_battery_0),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_inverter_1, connection2=inverter_solar_1),
                        ConnectionPair(connection1=house_inverter_1, connection2=inverter_battery_1),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if (node.connectivity.loc["inverter_0", "solar_0"] == 1) or (
            node.connectivity.loc["inverter_0", "battery_0"] == 1
        ):
            assert node.connectivity.loc["house_0", "inverter_0"] == 1
        # For the first house
        if (node.connectivity.loc["inverter_1", "solar_1"] == 1) or (
            node.connectivity.loc["inverter_1", "battery_1"] == 1
        ):
            assert node.connectivity.loc["house_1", "inverter_1"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=4,
        n_connections=5,
        n_mobile_assets=0,
        min_port_number=2,
    )


def test_dependent_concurrent_connections_and_or_2_btm():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Build the MESNetwork
    mes_network = build_two_btm_networks_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=True)

    # Get some of the relevant MESNetwork objects
    house_0 = mes_network.get_node_name_to_node_mapping()["house_0"]
    inverter_0 = mes_network.get_node_name_to_node_mapping()["inverter_0"]
    solar_0 = mes_network.get_node_name_to_node_mapping()["solar_0"]
    battery_0 = mes_network.get_node_name_to_node_mapping()["battery_0"]

    house_1 = mes_network.get_node_name_to_node_mapping()["house_1"]
    inverter_1 = mes_network.get_node_name_to_node_mapping()["inverter_1"]
    solar_1 = mes_network.get_node_name_to_node_mapping()["solar_1"]
    battery_1 = mes_network.get_node_name_to_node_mapping()["battery_1"]

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house_0] = [inverter_0]
    attachments[inverter_0] = [solar_0, battery_0]
    attachments[house_1] = [inverter_1]
    attachments[inverter_1] = [solar_1, battery_1]

    # Define the connections
    house_0_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
    inverter_0_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
    inverter_0_battery_0 = SimpleConnection(asset1=inverter_0, asset2=battery_0)
    house_1_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
    inverter_1_solar_1 = SimpleConnection(asset1=inverter_1, asset2=solar_1)
    inverter_1_battery_1 = SimpleConnection(asset1=inverter_1, asset2=battery_1)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_0),
                        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_battery_0),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_1),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_battery_1),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if (node.connectivity.loc["inverter_0", "solar_0"] == 1) or (
            node.connectivity.loc["inverter_0", "battery_0"] == 1
        ):
            assert node.connectivity.loc["house_0", "inverter_0"] == 1
        # For the first house
        if (node.connectivity.loc["inverter_1", "solar_1"] == 1) or (
            node.connectivity.loc["inverter_1", "battery_1"] == 1
        ):
            assert node.connectivity.loc["house_1", "inverter_1"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=8,
        n_connections=19,
        n_mobile_assets=0,
        min_port_number=4,
    )


def test_dependent_concurrent_connections_all_ors_2_btm():
    """Check that pairs of assets whose presence are dependent on one other can be added appropriately.

    Some assets only make sense to be added to a base network if another asset is added at the same time. An example
    is the need for an inverter when a battery or solar PV asset is added. A battery/PV asset cannot be added without an
    inverter.

    Base:

    Grid
     |
    Transformer
     |
    House(CP)--Load


    Others:

    Grid                   Grid                Grid
     |                      |                   |
    Transformer            Transformer         Transformer
     |                      |                   |
    House(CP)--Load        House(CP)--Load     House(CP)--Load
     |                      |                   |
    Inverter--Battery      Inverter            Inverter--Battery
     |                      |
    Solar                  Solar

    Returns:
        None
    """

    # Build the MESNetwork
    mes_network = build_two_btm_networks_for_dependent_concurrent_connections_tests(has_solar=True, has_battery=True)

    # Get some of the relevant MESNetwork objects
    house_0 = mes_network.get_node_name_to_node_mapping()["house_0"]
    inverter_0 = mes_network.get_node_name_to_node_mapping()["inverter_0"]
    solar_0 = mes_network.get_node_name_to_node_mapping()["solar_0"]
    battery_0 = mes_network.get_node_name_to_node_mapping()["battery_0"]

    house_1 = mes_network.get_node_name_to_node_mapping()["house_1"]
    inverter_1 = mes_network.get_node_name_to_node_mapping()["inverter_1"]
    solar_1 = mes_network.get_node_name_to_node_mapping()["solar_1"]
    battery_1 = mes_network.get_node_name_to_node_mapping()["battery_1"]

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house_0] = [inverter_0]
    attachments[inverter_0] = [solar_0, battery_0]
    attachments[house_1] = [inverter_1]
    attachments[inverter_1] = [solar_1, battery_1]

    # Define the connections
    house_0_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
    inverter_0_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
    inverter_0_battery_0 = SimpleConnection(asset1=inverter_0, asset2=battery_0)
    house_1_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
    inverter_1_solar_1 = SimpleConnection(asset1=inverter_1, asset2=solar_1)
    inverter_1_battery_1 = SimpleConnection(asset1=inverter_1, asset2=battery_1)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = [
        DependentConcurrentConnections(
            or_connections=[
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_0),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_battery_0),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_1),
                    ]
                ),
                OrConcurrentConnection(
                    and_connections=[
                        ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_battery_1),
                    ]
                ),
            ]
        ),
    ]

    # Build the state network
    state_network = state_network_builder.build_network(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Assert that dependent concurrent connections aren't violated. If solar or battery is connected to the inverter,
    # make sure the inverter is connected to the house.
    for node in state_network.nodes:
        # For the zeroth house
        if (node.connectivity.loc["inverter_0", "solar_0"] == 1) or (
            node.connectivity.loc["inverter_0", "battery_0"] == 1
        ):
            assert node.connectivity.loc["house_0", "inverter_0"] == 1
        # For the first house
        if (node.connectivity.loc["inverter_1", "solar_1"] == 1) or (
            node.connectivity.loc["inverter_1", "battery_1"] == 1
        ):
            assert node.connectivity.loc["house_1", "inverter_1"] == 1

    # Run the checks
    _check_state_network_properties(
        state_network=state_network,
        n_nodes=16,
        n_connections=65,
        n_mobile_assets=0,
        min_port_number=6,
    )
