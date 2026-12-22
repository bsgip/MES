"""In this example, we look at a single behind the meter network with the option to attach 4 solar assets."""

from mes.domain.commodity_transformer import Inverter
from mes.domain.electrical import PV, ElectricalBus, ElectricalGrid, ElectricalLoad, PowerTransformer
from mes.network import MESNetworkBuilder
from mes.plotting_config import colorscales
from mes.state_network import (
                                   ConnectionPair,
                                   DependentConcurrentConnections,
                                   HolePunchInputs,
                                   SimpleConnection,
                                   StateNetworkBuilder,
)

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

# Create the network. all_ports_must_have_connections must be set to False
mes_network = builder.build_network(nodes=nodes, connections=connections, all_ports_must_have_connections=False)

# Plot the electrical network
# mes_network.plot_network_topology(layout="default")

# Instantiate the state network building
state_network_builder = StateNetworkBuilder()

# Define connections (attachments) from each node and disallowed concurrent connections
attachments = {}
attachments[house] = [inverter]
attachments[inverter] = [solar_0, solar_1, solar_2, solar_3]

# Define simple connections for checking dependent concurrent connections
house_inverter = SimpleConnection(asset1=house, asset2=inverter)
inverter_solar_0 = SimpleConnection(asset1=inverter, asset2=solar_0)
inverter_solar_1 = SimpleConnection(asset1=inverter, asset2=solar_1)
inverter_solar_2 = SimpleConnection(asset1=inverter, asset2=solar_2)
inverter_solar_3 = SimpleConnection(asset1=inverter, asset2=solar_3)

# Define the dependent concurrent connections. ConnectionPairs in an inner list are related to one other through an
# 'and' relation. The outer list relates the `and` relations using an 'or' relation. Here, all ConnectionPairs are
# related via an 'or' relation only.
dependent_concurrent_connections = DependentConcurrentConnections(
    or_relation=[
        [ConnectionPair(connection1=house_inverter, connection2=inverter_solar_0)],
        [ConnectionPair(connection1=house_inverter, connection2=inverter_solar_1)],
        [ConnectionPair(connection1=house_inverter, connection2=inverter_solar_2)],
        [ConnectionPair(connection1=house_inverter, connection2=inverter_solar_3)],
    ]
)

# Define the inputs
build_inputs = HolePunchInputs(
    mes_network=mes_network,
    attachments=attachments,
    generate_mes_networks_at_nodes=False,
    disallowed_concurrent_connections=None,
    dependent_concurrent_connections=dependent_concurrent_connections,
)

# Build the state network
state_network = state_network_builder.build_state_network(
    build_inputs=build_inputs,
    method="hole_punch",
)

state_graph = state_network.to_graph()

state_network.plot_network_topology(layout="energy", colorscale=colorscales["roygb"], is_3d_plot=True)
