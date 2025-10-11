"""In this example, we look at two connected behind the meter networks with the option for each to attach two solar
assets.
"""

from mes.domain.commodity_transformer import Inverter
from mes.domain.electrical import PV, ElectricalBus, ElectricalGrid, ElectricalLoad, PowerTransformer
from mes.graph_utils import graph
from mes.network import MESNetworkBuilder
from mes.plotting_config import colorscales
from mes.state_network import (
    ConnectionPair,
    DependentConcurrentConnections,
    SimpleConnection,
    StateNetworkBuilder,
)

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
    load_0,
    inverter_0,
    solar_0,
    solar_1,
    house_1,
    load_1,
    inverter_1,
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

# Create the network. all_ports_must_have_connections must be set to False
mes_network = builder.build_network(nodes=nodes, connections=connections, all_ports_must_have_connections=False)

# # Plot the electrical network
mes_network.plot_network_topology()

# Instantiate the state network building
state_network_builder = StateNetworkBuilder()

# Define connections (attachments) from each node and disallowed concurrent connections
attachments = {}
attachments[house_0] = [inverter_0]
attachments[inverter_0] = [solar_0, solar_1]
attachments[house_1] = [inverter_1]
attachments[inverter_1] = [solar_2, solar_3]

# Define simple connections for checking dependent concurrent connections
house_0_inverter_0 = SimpleConnection(asset1=house_0, asset2=inverter_0)
inverter_0_solar_0 = SimpleConnection(asset1=inverter_0, asset2=solar_0)
inverter_0_solar_1 = SimpleConnection(asset1=inverter_0, asset2=solar_1)
house_1_inverter_1 = SimpleConnection(asset1=house_1, asset2=inverter_1)
inverter_1_solar_2 = SimpleConnection(asset1=inverter_1, asset2=solar_2)
inverter_1_solar_3 = SimpleConnection(asset1=inverter_1, asset2=solar_3)

# Define the dependent concurrent connections
dependent_concurrent_connections = DependentConcurrentConnections(
    or_relation=[
        [
            ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_0),
            ConnectionPair(connection1=house_0_inverter_0, connection2=inverter_0_solar_1),
        ],
        [
            ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_2),
            ConnectionPair(connection1=house_1_inverter_1, connection2=inverter_1_solar_3),
        ],
    ]
)

# Build the state network
state_network = state_network_builder.build_network(
    mes_network=mes_network,
    attachments=attachments,
    disallowed_concurrent_connections=None,
    dependent_concurrent_connections=dependent_concurrent_connections,
    generate_mes_networks_at_nodes=False,
)

# Plot the network topology
state_network.plot_network_topology(layout="tree", colorscale=colorscales["roygb"])
