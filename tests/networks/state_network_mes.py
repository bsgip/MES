from mes.domain.commodity_transformer import Inverter
from mes.domain.electrical import (
    PV,
    ElectricalBus,
    ElectricalGrid,
    ElectricalLoad,
    PowerTransformer,
)
from mes.network import MESNetwork, MESNetworkBuilder
from mes.state_network import (
    StateNetwork,
    StateNetworkBuilder,
    SimpleConnection,
    DependentConcurrentConnections,
    ConnectionPair,
    HolePunchInputs,
)


def build_example_state_network_1_btm_2_solar_ors():
    """

    grid
     |
    transformer
     |
    house(CP)--load
     |
    inverter
     |
     ----------
     |        |
    solar_0  solar_1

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
    nodes = [
        grid,
        transformer,
        house,
        load,
        inverter,
        solar_0,
        solar_1,
    ]

    # Define connected assets
    connections = [
        (grid, transformer),
        (transformer, house),
        (house, load),
    ]
    # Instantiate a MESNetworkBuilder
    builder = MESNetworkBuilder()

    # Create the network
    mes_network: MESNetwork = builder.build_network(
        nodes=nodes,
        connections=connections,
        all_ports_must_have_connections=False,
    )

    # Instantiate the state network building
    state_network_builder = StateNetworkBuilder()

    # Define connections (attachments) from each node and disallowed concurrent connections
    attachments = {}
    attachments[house] = [inverter]
    attachments[inverter] = [solar_0, solar_1]

    # Define the connections
    house_inverter = SimpleConnection(asset1=house, asset2=inverter)
    inverter_solar_0 = SimpleConnection(asset1=inverter, asset2=solar_0)
    inverter_solar_1 = SimpleConnection(asset1=inverter, asset2=solar_1)

    # Define the dependent concurrent connections
    dependent_concurrent_connections = DependentConcurrentConnections(
        or_relation=[
            [ConnectionPair(connection1=house_inverter, connection2=inverter_solar_0)],
            [ConnectionPair(connection1=house_inverter, connection2=inverter_solar_1)],
        ]
    )

    # Define the inputs
    build_inputs = HolePunchInputs(
        mes_network=mes_network,
        attachments=attachments,
        disallowed_concurrent_connections=None,
        dependent_concurrent_connections=dependent_concurrent_connections,
        generate_mes_networks_at_nodes=False,
    )

    # Build the state network
    state_network: StateNetwork = state_network_builder.build_state_network(
        build_inputs=build_inputs,
        method="hole_punch",
    )

    return state_network
